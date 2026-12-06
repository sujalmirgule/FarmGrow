from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from lib.authz import current_member, require_role, require_verified_trader
from lib.db import get_session
from routers.demo import guard_demo, same_world
from lib.helpers import ensure_crop, names_for, not_found
from lib.media import media_map
from models.orm import (
    BuyerRequirement, CollectivePool, Deal, District, HarvestDeclaration, HarvestListing, PoolContribution, User,
)
from models.schemas import MatchOut, RequirementIn, RequirementOut

router = APIRouter()


async def requirement_out(s: AsyncSession, r: BuyerRequirement, names: dict[str, User] | None = None) -> RequirementOut:
    o = RequirementOut.model_validate(r)
    if names and r.trader_id in names:
        o.trader_name = names[r.trader_id].full_name
    o.contracted_qty_kg = float((await s.execute(select(func.coalesce(func.sum(Deal.qty_kg), 0)).where(
        Deal.requirement_id == r.id, Deal.status != "cancelled"))).scalar_one())
    pool = (await s.execute(select(CollectivePool).where(CollectivePool.requirement_id == r.id))).scalar_one_or_none()
    if pool:
        o.pool_id = pool.id
        for st, qty in (await s.execute(select(PoolContribution.status, func.sum(PoolContribution.qty_kg)).where(
                PoolContribution.pool_id == pool.id).group_by(PoolContribution.status))).all():
            if st == "committed":
                o.pool_committed_qty_kg = float(qty)
            elif st in ("interested", "invited"):
                o.pool_interested_qty_kg += float(qty)
    return o


@router.post("/requirements", response_model=RequirementOut)
async def create_requirement(body: RequirementIn, m: User = Depends(require_verified_trader),
                             s: AsyncSession = Depends(get_session)):
    await ensure_crop(s, body.crop_id)
    if not await s.get(District, body.delivery_district_id):
        raise HTTPException(422, "Unknown district")
    if body.delivery_to < date.today():
        raise HTTPException(422, "Delivery window is in the past")
    r = BuyerRequirement(trader_id=m.id, is_demo=m.is_demo, **body.model_dump())
    s.add(r)
    await s.flush()
    if body.allow_collective:
        s.add(CollectivePool(requirement_id=r.id, target_qty_kg=body.required_qty_kg,
                             min_contribution_kg=body.min_contribution_kg,
                             commit_deadline=body.delivery_from - timedelta(days=1)))
    await s.commit()
    return await requirement_out(s, r, {m.id: m})


@router.get("/requirements/mine", response_model=list[RequirementOut])
async def my_requirements(m: User = Depends(require_role("trader")), s: AsyncSession = Depends(get_session)):
    rows = (await s.execute(select(BuyerRequirement).where(BuyerRequirement.trader_id == m.id)
                            .order_by(BuyerRequirement.created_at.desc()))).scalars().all()
    return [await requirement_out(s, r, {m.id: m}) for r in rows]


@router.get("/requirements", response_model=list[RequirementOut])
async def browse_requirements(crop_id: int | None = None, collective: bool | None = None,
                              m: User = Depends(current_member), s: AsyncSession = Depends(get_session)):
    q = select(BuyerRequirement).where(BuyerRequirement.status == "open", BuyerRequirement.delivery_to >= date.today(),
                                       same_world(BuyerRequirement.is_demo, m))
    if crop_id:
        q = q.where(BuyerRequirement.crop_id == crop_id)
    if collective is not None:
        q = q.where(BuyerRequirement.allow_collective.is_(collective))
    rows = (await s.execute(q.order_by(BuyerRequirement.delivery_from).limit(200))).scalars().all()
    names = await names_for(s, {r.trader_id for r in rows})
    return [await requirement_out(s, r, names) for r in rows]


@router.get("/requirements/{req_id}", response_model=RequirementOut)
async def get_requirement(req_id: str, m: User = Depends(current_member), s: AsyncSession = Depends(get_session)):
    r = await s.get(BuyerRequirement, req_id)
    if not r or (r.status != "open" and r.trader_id != m.id and m.role != "admin"):
        raise not_found()
    return await requirement_out(s, r, await names_for(s, {r.trader_id}))


@router.post("/requirements/{req_id}/close", response_model=RequirementOut)
async def close_requirement(req_id: str, m: User = Depends(require_role("trader")), s: AsyncSession = Depends(get_session)):
    r = (await s.execute(select(BuyerRequirement).where(
        BuyerRequirement.id == req_id, BuyerRequirement.trader_id == m.id).with_for_update())).scalar_one_or_none()
    if not r:
        raise not_found()
    if r.status != "open":
        raise HTTPException(409, f"Requirement is {r.status}")
    pool = (await s.execute(select(CollectivePool).where(CollectivePool.requirement_id == r.id))).scalar_one_or_none()
    if pool:
        committed = (await s.execute(select(func.count()).select_from(PoolContribution).where(
            PoolContribution.pool_id == pool.id, PoolContribution.status == "committed"))).scalar_one()
        if committed:
            raise HTTPException(409, "Farmers have committed to this collective order. Confirm or decline them first.")
        pool.status = "cancelled"
    r.status = "closed"
    await s.commit()
    return await requirement_out(s, r, {m.id: m})


# ---------------------------------------------------------------- matching (deterministic, explainable)
def score_match(req: BuyerRequirement, *, qty: float, price: float | None, d_from: date, d_to: date | None,
                grade: str | None, variety: str | None, district_id: int) -> tuple[int, dict[str, int]]:
    d_to = d_to or d_from + timedelta(days=30)
    b: dict[str, int] = {}
    if d_from <= req.delivery_to and d_to >= req.delivery_from:
        b["dates"] = 25
    else:
        gap = min(abs((d_from - req.delivery_to).days), abs((req.delivery_from - d_to).days))
        b["dates"] = 10 if gap <= 7 else 0
    b["location"] = 20 if district_id == req.delivery_district_id else 5
    b["quantity"] = 20 if qty >= req.required_qty_kg else max(1, round(20 * qty / req.required_qty_kg))
    if req.target_price_per_qtl is None or price is None:
        b["price"] = 8
    elif price <= req.target_price_per_qtl:
        b["price"] = 15
    elif price <= req.target_price_per_qtl * 1.1:
        b["price"] = 8
    else:
        b["price"] = 0
    b["grade"] = 10 if not req.grade or req.grade == grade else 0
    b["variety"] = 10 if not req.variety or (variety or "").strip().lower() == req.variety.strip().lower() else 3
    return sum(b.values()), b


@router.get("/requirements/{req_id}/matches", response_model=list[MatchOut])
async def requirement_matches(req_id: str, m: User = Depends(require_role("trader")), s: AsyncSession = Depends(get_session)):
    req = (await s.execute(select(BuyerRequirement).where(
        BuyerRequirement.id == req_id, BuyerRequirement.trader_id == m.id))).scalar_one_or_none()
    if not req:
        raise not_found()
    minq = req.min_contribution_kg or 0
    listings = (await s.execute(select(HarvestListing).where(
        HarvestListing.crop_id == req.crop_id, HarvestListing.status == "active", same_world(HarvestListing.is_demo, m)))).scalars().all()
    decls = (await s.execute(select(HarvestDeclaration).where(
        HarvestDeclaration.crop_id == req.crop_id, HarvestDeclaration.status == "declared",
        HarvestDeclaration.visible_to_buyers.is_(True), HarvestDeclaration.expected_to >= date.today(),
        same_world(HarvestDeclaration.is_demo, m)))).scalars().all()
    names = await names_for(s, {x.farmer_id for x in listings} | {d.farmer_id for d in decls})
    listing_media = await media_map(s, "listing", [x.id for x in listings])
    declaration_media = await media_map(s, "declaration", [d.id for d in decls])
    out: list[MatchOut] = []
    for x in listings:
        avail = x.total_qty_kg - x.committed_qty_kg
        if avail <= 0 or avail < minq:
            continue
        sc, br = score_match(req, qty=avail, price=x.asking_price_per_qtl, d_from=x.available_from,
                             d_to=x.available_to, grade=x.grade, variety=x.variety, district_id=x.district_id)
        out.append(MatchOut(kind="listing", id=x.id, crop_id=x.crop_id, counterparty_name=names.get(x.farmer_id).full_name if x.farmer_id in names else None,
                            district_id=x.district_id, qty_kg=avail, price_per_qtl=x.asking_price_per_qtl,
                            date_from=x.available_from, date_to=x.available_to, grade=x.grade, variety=x.variety,
                            score=sc, breakdown=br, is_demo=x.is_demo, images=listing_media.get(x.id, [])))
    for d in decls:
        if d.expected_qty_kg < minq:
            continue
        sc, br = score_match(req, qty=d.expected_qty_kg, price=None, d_from=d.expected_from, d_to=d.expected_to,
                             grade=d.expected_grade, variety=d.variety, district_id=d.district_id)
        out.append(MatchOut(kind="declaration", id=d.id, crop_id=d.crop_id, counterparty_name=names.get(d.farmer_id).full_name if d.farmer_id in names else None,
                            district_id=d.district_id, qty_kg=d.expected_qty_kg, price_per_qtl=None,
                            date_from=d.expected_from, date_to=d.expected_to, grade=d.expected_grade, variety=d.variety,
                            score=sc, breakdown=br, is_demo=d.is_demo, images=declaration_media.get(d.id, [])))
    return sorted([o for o in out if o.score >= 30], key=lambda o: -o.score)[:50]


@router.get("/listings/{listing_id}/matches", response_model=list[MatchOut])
async def listing_matches(listing_id: str, m: User = Depends(require_role("farmer")), s: AsyncSession = Depends(get_session)):
    x = (await s.execute(select(HarvestListing).where(
        HarvestListing.id == listing_id, HarvestListing.farmer_id == m.id))).scalar_one_or_none()
    if not x:
        raise not_found()
    avail = x.total_qty_kg - x.committed_qty_kg
    reqs = (await s.execute(select(BuyerRequirement).where(
        BuyerRequirement.crop_id == x.crop_id, BuyerRequirement.status == "open",
        BuyerRequirement.delivery_to >= date.today(), same_world(BuyerRequirement.is_demo, m)))).scalars().all()
    names = await names_for(s, {r.trader_id for r in reqs})
    out = []
    for r in reqs:
        if r.min_contribution_kg and avail < r.min_contribution_kg:
            continue
        sc, br = score_match(r, qty=avail, price=x.asking_price_per_qtl, d_from=x.available_from, d_to=x.available_to,
                             grade=x.grade, variety=x.variety, district_id=x.district_id)
        out.append(MatchOut(kind="requirement", id=r.id, crop_id=r.crop_id,
                            counterparty_name=names[r.trader_id].full_name if r.trader_id in names else None,
                            district_id=r.delivery_district_id, qty_kg=r.required_qty_kg, price_per_qtl=r.target_price_per_qtl,
                            date_from=r.delivery_from, date_to=r.delivery_to, grade=r.grade, variety=r.variety,
                            score=sc, breakdown=br, is_demo=r.is_demo))
    return sorted([o for o in out if o.score >= 30], key=lambda o: -o.score)[:50]
