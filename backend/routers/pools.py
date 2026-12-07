from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from lib.authz import current_member, require_role, require_verified_trader
from lib.db import get_session
from lib.helpers import crop_name, names_for, not_found, now_utc
from lib.notify import audit, flush_email_queue, notify
from models.orm import BuyerRequirement, CollectivePool, Deal, HarvestListing, PoolContribution, User
from models.schemas import CommitIn, ContributionOut, InterestIn, PoolOut
from routers.requirements import requirement_out

router = APIRouter()
INTEREST = ("interested", "invited")


async def _sums(s: AsyncSession, pool_id: str) -> tuple[float, float, int]:
    committed = interested = 0.0
    count = 0
    for st, qty, n in (await s.execute(select(PoolContribution.status, func.sum(PoolContribution.qty_kg), func.count())
                                       .where(PoolContribution.pool_id == pool_id).group_by(PoolContribution.status))).all():
        if st in ("committed", "confirmed"):
            committed += float(qty)
            count += n
        elif st in INTEREST:
            interested += float(qty)
            count += n
    return committed, interested, count


async def pool_out(s: AsyncSession, pool: CollectivePool, me: User) -> PoolOut:
    req = await s.get(BuyerRequirement, pool.requirement_id)
    out = PoolOut.model_validate(pool)
    out.committed_qty_kg, out.interested_qty_kg, out.contributor_count = await _sums(s, pool.id)
    out.requirement = await requirement_out(s, req, await names_for(s, {req.trader_id}))
    rows = (await s.execute(select(PoolContribution).where(PoolContribution.pool_id == pool.id)
                            .order_by(PoolContribution.interested_at))).scalars().all()
    names = await names_for(s, {c.farmer_id for c in rows})
    full = me.role == "admin" or req.trader_id == me.id
    for c in rows:
        co = ContributionOut.model_validate(c)
        if c.farmer_id in names:
            co.farmer_name, co.farmer_district_id = names[c.farmer_id].full_name, names[c.farmer_id].district_id
        if full:
            out.contributions.append(co)
        if c.farmer_id == me.id:
            out.my_contribution = co
    return out


async def _pool(s: AsyncSession, pool_id: str, lock: bool = False) -> CollectivePool:
    q = select(CollectivePool).where(CollectivePool.id == pool_id)
    p = (await s.execute(q.with_for_update() if lock else q)).scalar_one_or_none()
    if not p:
        raise not_found()
    return p


@router.get("/pools/mine", response_model=list[PoolOut])
async def my_pools(m: User = Depends(require_role("farmer", "trader")), s: AsyncSession = Depends(get_session)):
    """Farmer: pools they joined plus open pools they can join. Trader: pools on their own requirements."""
    q = select(CollectivePool).join(BuyerRequirement, BuyerRequirement.id == CollectivePool.requirement_id)
    if m.role == "trader":
        q = q.where(BuyerRequirement.trader_id == m.id)
    else:
        ids = (await s.execute(select(PoolContribution.pool_id).where(PoolContribution.farmer_id == m.id))).scalars().all()
        q = q.where(BuyerRequirement.is_demo.is_(False),
                    (CollectivePool.id.in_(ids)) | ((CollectivePool.status == "forming") & (BuyerRequirement.status == "open")))
    pools = (await s.execute(q.order_by(CollectivePool.created_at.desc()))).scalars().all()
    return [await pool_out(s, p, m) for p in pools]


@router.get("/pools/{pool_id}", response_model=PoolOut)
async def get_pool(pool_id: str, m: User = Depends(current_member), s: AsyncSession = Depends(get_session)):
    return await pool_out(s, await _pool(s, pool_id), m)


@router.post("/pools/{pool_id}/interest", response_model=PoolOut)
async def express_interest(pool_id: str, body: InterestIn, m: User = Depends(require_role("farmer")),
                           s: AsyncSession = Depends(get_session)):
    """Expression of interest only — it never counts toward the order and never auto-commits."""
    pool = await _pool(s, pool_id)
    req = await s.get(BuyerRequirement, pool.requirement_id)
    if req.is_demo:
        raise HTTPException(404, "Requirement not found")
    if pool.status not in ("forming", "target_reached") or req.status != "open":
        raise HTTPException(409, "This collective order is not accepting interest")
    if pool.min_contribution_kg and body.qty_kg < pool.min_contribution_kg:
        raise HTTPException(422, f"Minimum contribution is {pool.min_contribution_kg:g} kg")
    c = (await s.execute(select(PoolContribution).where(PoolContribution.pool_id == pool.id,
                                                        PoolContribution.farmer_id == m.id))).scalar_one_or_none()
    if c and c.status not in ("withdrawn", "declined"):
        raise HTTPException(409, "You have already joined this collective order")
    if c:
        c.status, c.qty_kg, c.note, c.listing_id, c.committed_at, c.interested_at = "interested", body.qty_kg, body.note, None, None, now_utc()
    else:
        s.add(PoolContribution(pool_id=pool.id, farmer_id=m.id, qty_kg=body.qty_kg, note=body.note))
    await notify(s, req.trader_id, "pool_interest", {"name": m.full_name, "qty": body.qty_kg}, link=f"/app/pools/{pool.id}")
    await s.commit()
    return await pool_out(s, pool, m)


async def _trader_contribution(s: AsyncSession, contribution_id: str, m: User) -> tuple[PoolContribution, CollectivePool, BuyerRequirement]:
    c = await s.get(PoolContribution, contribution_id)
    if not c:
        raise not_found()
    pool = await _pool(s, c.pool_id, lock=True)
    req = await s.get(BuyerRequirement, pool.requirement_id)
    if req.trader_id != m.id:
        raise not_found()
    await s.refresh(c, with_for_update=True)
    return c, pool, req


@router.post("/contributions/{cid}/invite", response_model=PoolOut)
async def invite(cid: str, m: User = Depends(require_verified_trader), s: AsyncSession = Depends(get_session)):
    c, pool, _ = await _trader_contribution(s, cid, m)
    if c.status != "interested":
        raise HTTPException(409, f"Contribution is {c.status}")
    c.status = "invited"
    await notify(s, c.farmer_id, "pool_invited", {"qty": c.qty_kg}, link=f"/app/pools/{pool.id}")
    await s.commit()
    return await pool_out(s, pool, m)


@router.post("/contributions/{cid}/decline", response_model=PoolOut)
async def decline(cid: str, m: User = Depends(require_verified_trader), s: AsyncSession = Depends(get_session)):
    c, pool, _ = await _trader_contribution(s, cid, m)
    if c.status not in INTEREST:
        raise HTTPException(409, "Only interest or invitations can be declined; committed farmers must withdraw themselves")
    c.status = "declined"
    await notify(s, c.farmer_id, "pool_declined", {}, link=f"/app/pools/{pool.id}")
    await s.commit()
    return await pool_out(s, pool, m)


@router.post("/contributions/{cid}/commit", response_model=PoolOut)
async def commit(cid: str, body: CommitIn, m: User = Depends(require_role("farmer")), s: AsyncSession = Depends(get_session)):
    """Explicit farmer commitment backed by a real listing. Locks pool and listing rows."""
    c = (await s.execute(select(PoolContribution).where(PoolContribution.id == cid,
                                                        PoolContribution.farmer_id == m.id))).scalar_one_or_none()
    if not c:
        raise not_found()
    pool = await _pool(s, c.pool_id, lock=True)
    await s.refresh(c, with_for_update=True)
    req = await s.get(BuyerRequirement, pool.requirement_id)
    if c.status != "invited":
        raise HTTPException(409, "You can commit only after the buyer invites you" if c.status == "interested" else f"Contribution is {c.status}")
    if pool.status not in ("forming",) or req.status != "open":
        raise HTTPException(409, "This collective order is no longer accepting commitments")
    if pool.min_contribution_kg and body.qty_kg < pool.min_contribution_kg:
        raise HTTPException(422, f"Minimum contribution is {pool.min_contribution_kg:g} kg")
    committed, _, _ = await _sums(s, pool.id)
    remaining = round(pool.target_qty_kg - committed, 2)
    if body.qty_kg > remaining:
        raise HTTPException(409, f"Only {remaining:g} kg is still needed for this order")
    x = (await s.execute(select(HarvestListing).where(HarvestListing.id == body.listing_id,
                                                      HarvestListing.farmer_id == m.id).with_for_update())).scalar_one_or_none()
    if not x or x.status != "active":
        raise HTTPException(422, "Choose one of your active listings")
    if x.crop_id != req.crop_id:
        raise HTTPException(422, "Listing crop does not match this order")
    if body.qty_kg > x.total_qty_kg - x.committed_qty_kg:
        raise HTTPException(409, "Quantity exceeds what is still available on your listing")
    x.committed_qty_kg = round(x.committed_qty_kg + body.qty_kg, 2)
    if x.committed_qty_kg >= x.total_qty_kg:
        x.status = "sold_out"
    c.status, c.qty_kg, c.listing_id, c.committed_at = "committed", body.qty_kg, x.id, now_utc()
    if committed + body.qty_kg >= pool.target_qty_kg:
        pool.status = "target_reached"
    audit(s, m.id, "pool.commit", "pool_contribution", c.id, qty=body.qty_kg, listing_id=x.id)
    await notify(s, req.trader_id, "pool_committed", {"name": m.full_name, "qty": body.qty_kg}, link=f"/app/pools/{pool.id}")
    await s.commit()
    return await pool_out(s, pool, m)


@router.post("/contributions/{cid}/withdraw", response_model=PoolOut)
async def withdraw(cid: str, m: User = Depends(require_role("farmer")), s: AsyncSession = Depends(get_session)):
    c = (await s.execute(select(PoolContribution).where(PoolContribution.id == cid,
                                                        PoolContribution.farmer_id == m.id))).scalar_one_or_none()
    if not c:
        raise not_found()
    pool = await _pool(s, c.pool_id, lock=True)
    await s.refresh(c, with_for_update=True)
    if c.status not in ("interested", "invited", "committed"):
        raise HTTPException(409, f"Contribution is {c.status}")
    if c.status == "committed" and c.listing_id:
        x = (await s.execute(select(HarvestListing).where(HarvestListing.id == c.listing_id).with_for_update())).scalar_one()
        x.committed_qty_kg = round(max(0.0, x.committed_qty_kg - c.qty_kg), 2)
        if x.status == "sold_out":
            x.status = "active"
        if pool.status == "target_reached":
            pool.status = "forming"
        req = await s.get(BuyerRequirement, pool.requirement_id)
        await notify(s, req.trader_id, "pool_withdrawn", {"name": m.full_name, "qty": c.qty_kg}, link=f"/app/pools/{pool.id}")
    c.status = "withdrawn"
    audit(s, m.id, "pool.withdraw", "pool_contribution", c.id)
    await s.commit()
    return await pool_out(s, pool, m)


@router.post("/pools/{pool_id}/confirm", response_model=PoolOut)
async def confirm_pool(pool_id: str, bg: BackgroundTasks, m: User = Depends(require_verified_trader),
                       s: AsyncSession = Depends(get_session)):
    """Buyer confirms all committed contributions: one recorded deal per farmer."""
    pool = await _pool(s, pool_id, lock=True)
    req = (await s.execute(select(BuyerRequirement).where(BuyerRequirement.id == pool.requirement_id).with_for_update())).scalar_one()
    if req.trader_id != m.id:
        raise not_found()
    if pool.status not in ("forming", "target_reached"):
        raise HTTPException(409, f"Collective order is {pool.status}")
    rows = (await s.execute(select(PoolContribution).where(PoolContribution.pool_id == pool.id).with_for_update())).scalars().all()
    committed = [c for c in rows if c.status == "committed"]
    if not committed:
        raise HTTPException(409, "No farmer has committed yet")
    for c in committed:
        s.add(Deal(source_type="pool", contribution_id=c.id, requirement_id=req.id, listing_id=c.listing_id,
                   farmer_id=c.farmer_id, trader_id=req.trader_id, crop_id=req.crop_id, qty_kg=c.qty_kg,
                   price_per_qtl=req.target_price_per_qtl, delivery_date=req.delivery_from))
        c.status = "confirmed"
        u = await s.get(User, c.farmer_id)
        await notify(s, c.farmer_id, "pool_confirmed", {"crop": await crop_name(s, req.crop_id, u.language if u else "en"),
                                                        "qty": c.qty_kg, "price": req.target_price_per_qtl},
                     link="/app/deals", email=True)
    for c in rows:
        if c.status in INTEREST:
            c.status = "declined"
            await notify(s, c.farmer_id, "pool_declined", {}, link=f"/app/pools/{pool.id}")
    pool.status = "buyer_confirmed"
    total = sum(c.qty_kg for c in committed)
    await s.flush()
    contracted = (await s.execute(select(func.coalesce(func.sum(Deal.qty_kg), 0)).where(
        Deal.requirement_id == req.id, Deal.status != "cancelled"))).scalar_one()
    req.status = "fulfilled" if contracted >= req.required_qty_kg else "closed"
    audit(s, m.id, "pool.confirm", "collective_pool", pool.id, farmers=len(committed), qty=total)
    await s.commit()
    bg.add_task(flush_email_queue)
    return await pool_out(s, pool, m)
