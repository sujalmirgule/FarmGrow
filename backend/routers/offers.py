from datetime import timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from lib.authz import current_member
from lib.db import get_session
from lib.helpers import crop_name, names_for, not_found, now_utc
from lib.media import media_for
from lib.notify import audit, flush_email_queue, notify
from models.orm import BuyerRequirement, Deal, HarvestListing, Offer, OfferRevision, TraderProfile, User
from models.schemas import CounterIn, DealOut, OfferIn, OfferOut, RevisionOut

router = APIRouter()
OPEN = ("pending", "countered")
OFFER_TTL = timedelta(days=7)


async def _assert_trader_verified(s: AsyncSession, m: User):
    if m.role == "trader":
        p = await s.get(TraderProfile, m.id)
        if not p or p.verification_status != "verified":
            raise HTTPException(403, "Your trader account is awaiting admin verification")


async def offer_out(s: AsyncSession, o: Offer, me: User, full: bool = True) -> OfferOut:
    names = await names_for(s, {o.farmer_id, o.trader_id})
    out = OfferOut.model_validate(o)
    out.farmer_name = names[o.farmer_id].full_name if o.farmer_id in names else None
    out.trader_name = names[o.trader_id].full_name if o.trader_id in names else None
    revs = (await s.execute(select(OfferRevision).where(OfferRevision.offer_id == o.id)
                            .order_by(OfferRevision.revision_no))).scalars().all()
    out.revisions = [RevisionOut.model_validate(r) for r in revs] if full else []
    out.latest = RevisionOut.model_validate(revs[-1]) if revs else None
    out.can_respond = o.status in OPEN and o.last_actor_id != me.id
    out.listing_images = await media_for(s, "listing", o.listing_id)
    return out


async def _get_party_offer(s: AsyncSession, offer_id: str, m: User, lock: bool = False) -> Offer:
    q = select(Offer).where(Offer.id == offer_id, or_(Offer.farmer_id == m.id, Offer.trader_id == m.id))
    o = (await s.execute(q.with_for_update() if lock else q)).scalar_one_or_none()
    if not o:
        raise not_found()
    return o


@router.post("/offers", response_model=OfferOut)
async def create_offer(body: OfferIn, bg: BackgroundTasks, m: User = Depends(current_member),
                       s: AsyncSession = Depends(get_session)):
    if m.role not in ("farmer", "trader") or m.onboarded_at is None:
        raise HTTPException(403, "Not allowed")
    await _assert_trader_verified(s, m)
    x = await s.get(HarvestListing, body.listing_id)
    if not x or x.status != "active":
        raise HTTPException(422, "Listing is not available")
    if x.is_demo:
        raise HTTPException(404, "Listing not found")
    req = None
    if body.requirement_id:
        req = await s.get(BuyerRequirement, body.requirement_id)
        if not req or req.status != "open":
            raise HTTPException(422, "Requirement is not open")
        if req.crop_id != x.crop_id:
            raise HTTPException(422, "Listing crop does not match the requirement")
    if m.role == "trader":
        farmer_id, trader_id = x.farmer_id, m.id
        if req and req.trader_id != m.id:
            raise HTTPException(403, "You can only link your own requirement")
    else:
        if x.farmer_id != m.id:
            raise HTTPException(403, "You can only offer from your own listing")
        if not req:
            raise HTTPException(422, "Choose the buyer requirement you are responding to")
        farmer_id, trader_id = m.id, req.trader_id
    if body.qty_kg > x.total_qty_kg - x.committed_qty_kg:
        raise HTTPException(409, "Quantity exceeds what is still available on this listing")
    dup = (await s.execute(select(Offer.id).where(Offer.listing_id == x.id, Offer.trader_id == trader_id,
                                                  Offer.status.in_(OPEN)))).first()
    if dup:
        raise HTTPException(409, "An open negotiation already exists for this listing")
    o = Offer(listing_id=x.id, requirement_id=req.id if req else None, farmer_id=farmer_id, trader_id=trader_id,
              crop_id=x.crop_id, status="pending", current_revision=1, last_actor_id=m.id,
              expires_at=now_utc() + OFFER_TTL, is_demo=m.is_demo)
    s.add(o)
    await s.flush()
    s.add(OfferRevision(offer_id=o.id, revision_no=1, proposed_by=m.id, qty_kg=body.qty_kg,
                        price_per_qtl=body.price_per_qtl, delivery_date=body.delivery_date, message=body.message))
    other = trader_id if m.id == farmer_id else farmer_id
    other_user = await s.get(User, other)
    await notify(s, other, "offer_received", {"name": m.full_name, "crop": await crop_name(s, x.crop_id, other_user.language if other_user else "en"),
                                              "qty": body.qty_kg, "price": body.price_per_qtl},
                 link=f"/app/offers/{o.id}", email=True)
    await s.commit()
    bg.add_task(flush_email_queue)
    return await offer_out(s, o, m)


@router.get("/offers", response_model=list[OfferOut])
async def list_offers(m: User = Depends(current_member), s: AsyncSession = Depends(get_session)):
    rows = (await s.execute(select(Offer).where(or_(Offer.farmer_id == m.id, Offer.trader_id == m.id))
                            .order_by(Offer.updated_at.desc()).limit(200))).scalars().all()
    return [await offer_out(s, o, m, full=False) for o in rows]


@router.get("/offers/{offer_id}", response_model=OfferOut)
async def get_offer(offer_id: str, m: User = Depends(current_member), s: AsyncSession = Depends(get_session)):
    return await offer_out(s, await _get_party_offer(s, offer_id, m), m)


async def _respondable(s: AsyncSession, offer_id: str, m: User) -> tuple[Offer, OfferRevision]:
    o = await _get_party_offer(s, offer_id, m, lock=True)
    await _assert_trader_verified(s, m)
    if o.status not in OPEN:
        raise HTTPException(409, f"Offer is {o.status}")
    if o.expires_at and o.expires_at < now_utc():
        o.status = "expired"
        await s.commit()
        raise HTTPException(409, "Offer has expired")
    latest = (await s.execute(select(OfferRevision).where(
        OfferRevision.offer_id == o.id, OfferRevision.revision_no == o.current_revision))).scalar_one()
    return o, latest


@router.post("/offers/{offer_id}/counter", response_model=OfferOut)
async def counter_offer(offer_id: str, body: CounterIn, bg: BackgroundTasks, m: User = Depends(current_member),
                        s: AsyncSession = Depends(get_session)):
    o, _ = await _respondable(s, offer_id, m)
    if o.last_actor_id == m.id:
        raise HTTPException(409, "Wait for the other party to respond")
    x = await s.get(HarvestListing, o.listing_id)
    if body.qty_kg > x.total_qty_kg - x.committed_qty_kg:
        raise HTTPException(409, "Quantity exceeds what is still available on this listing")
    o.current_revision += 1
    s.add(OfferRevision(offer_id=o.id, revision_no=o.current_revision, proposed_by=m.id, qty_kg=body.qty_kg,
                        price_per_qtl=body.price_per_qtl, delivery_date=body.delivery_date, message=body.message))
    o.status, o.last_actor_id, o.expires_at = "countered", m.id, now_utc() + OFFER_TTL
    other = o.trader_id if m.id == o.farmer_id else o.farmer_id
    await notify(s, other, "offer_countered", {"name": m.full_name, "qty": body.qty_kg, "price": body.price_per_qtl},
                 link=f"/app/offers/{o.id}")
    await s.commit()
    return await offer_out(s, o, m)


@router.post("/offers/{offer_id}/accept", response_model=OfferOut)
async def accept_offer(offer_id: str, bg: BackgroundTasks, m: User = Depends(current_member),
                       s: AsyncSession = Depends(get_session)):
    o, latest = await _respondable(s, offer_id, m)
    if o.last_actor_id == m.id:
        raise HTTPException(409, "You cannot accept your own proposal")
    x = (await s.execute(select(HarvestListing).where(HarvestListing.id == o.listing_id).with_for_update())).scalar_one()
    if x.status != "active" or latest.qty_kg > x.total_qty_kg - x.committed_qty_kg:
        raise HTTPException(409, "Not enough quantity left on the listing to accept this offer")
    x.committed_qty_kg = round(x.committed_qty_kg + latest.qty_kg, 2)
    if x.committed_qty_kg >= x.total_qty_kg:
        x.status = "sold_out"
    o.status, o.last_actor_id = "accepted", m.id
    deal = Deal(source_type="offer", offer_id=o.id, requirement_id=o.requirement_id, listing_id=x.id,
                farmer_id=o.farmer_id, trader_id=o.trader_id, crop_id=o.crop_id, qty_kg=latest.qty_kg,
                price_per_qtl=latest.price_per_qtl, delivery_date=latest.delivery_date)
    s.add(deal)
    await s.flush()
    if o.requirement_id:
        req = (await s.execute(select(BuyerRequirement).where(BuyerRequirement.id == o.requirement_id).with_for_update())).scalar_one()
        contracted = (await s.execute(select(func.coalesce(func.sum(Deal.qty_kg), 0)).where(
            Deal.requirement_id == req.id, Deal.status != "cancelled"))).scalar_one()
        if contracted >= req.required_qty_kg and req.status == "open":
            req.status = "fulfilled"
    audit(s, m.id, "offer.accept", "offer", o.id, deal_id=deal.id, qty=latest.qty_kg, price=latest.price_per_qtl)
    for uid in (o.farmer_id, o.trader_id):
        u = await s.get(User, uid)
        await notify(s, uid, "offer_accepted", {"crop": await crop_name(s, o.crop_id, u.language if u else "en"),
                                                "qty": latest.qty_kg, "price": latest.price_per_qtl},
                     link="/app/deals", email=True)
    await s.commit()
    bg.add_task(flush_email_queue)
    return await offer_out(s, o, m)


@router.post("/offers/{offer_id}/reject", response_model=OfferOut)
async def reject_offer(offer_id: str, m: User = Depends(current_member), s: AsyncSession = Depends(get_session)):
    o, _ = await _respondable(s, offer_id, m)
    if o.last_actor_id == m.id:
        raise HTTPException(409, "Use withdraw for your own proposal")
    o.status, o.last_actor_id = "rejected", m.id
    other = o.trader_id if m.id == o.farmer_id else o.farmer_id
    await notify(s, other, "offer_rejected", {"name": m.full_name}, link=f"/app/offers/{o.id}")
    await s.commit()
    return await offer_out(s, o, m)


@router.post("/offers/{offer_id}/withdraw", response_model=OfferOut)
async def withdraw_offer(offer_id: str, m: User = Depends(current_member), s: AsyncSession = Depends(get_session)):
    o = await _get_party_offer(s, offer_id, m, lock=True)
    if o.status not in OPEN:
        raise HTTPException(409, f"Offer is {o.status}")
    if o.last_actor_id != m.id:
        raise HTTPException(409, "Only the party who made the latest proposal can withdraw it")
    o.status = "withdrawn"
    await s.commit()
    return await offer_out(s, o, m)


@router.get("/deals", response_model=list[DealOut])
async def list_deals(m: User = Depends(current_member), s: AsyncSession = Depends(get_session)):
    rows = (await s.execute(select(Deal).where(or_(Deal.farmer_id == m.id, Deal.trader_id == m.id))
                            .order_by(Deal.created_at.desc()))).scalars().all()
    names = await names_for(s, {d.farmer_id for d in rows} | {d.trader_id for d in rows})
    out = []
    for d in rows:
        o = DealOut.model_validate(d)
        f, t = names.get(d.farmer_id), names.get(d.trader_id)
        # Contact details are shared only between the two parties of a recorded deal.
        o.farmer_name, o.farmer_phone = (f.full_name, f.phone) if f else (None, None)
        o.trader_name, o.trader_phone = (t.full_name, t.phone) if t else (None, None)
        out.append(o)
    return out
