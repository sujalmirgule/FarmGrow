from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from lib.authz import require_role
from lib.db import get_session
from lib.helpers import ensure_crop, not_found, now_utc
from lib.notify import audit
from models.orm import Crop, CropReference, District, Market, MarketPrice, User
from models.schemas import (
    CropOut, CropReferenceIn, CropReferenceOut, DistrictOut, MarketOut, PriceIn, PriceOut, ReferenceOut,
)

router = APIRouter()


@router.get("/reference", response_model=ReferenceOut)
async def reference(s: AsyncSession = Depends(get_session)):
    """Public: Maharashtra districts, APMC markets and crops (en/mr)."""
    return ReferenceOut(
        districts=[DistrictOut.model_validate(d) for d in (await s.execute(select(District).order_by(District.name_en))).scalars()],
        markets=[MarketOut.model_validate(x) for x in (await s.execute(select(Market).order_by(Market.name_en))).scalars()],
        crops=[CropOut.model_validate(c) for c in (await s.execute(select(Crop).order_by(Crop.name_en))).scalars()],
    )


@router.get("/crops/{crop_id}/guidance", response_model=CropReferenceOut | None)
async def crop_guidance(crop_id: int, s: AsyncSession = Depends(get_session)):
    """Verified, cited reference data only. Returns null when nothing verified exists."""
    row = (await s.execute(
        select(CropReference).where(CropReference.crop_id == crop_id, CropReference.status == "verified")
        .order_by(CropReference.version.desc()).limit(1)
    )).scalar_one_or_none()
    return CropReferenceOut.model_validate(row) if row else None


# ---------------------------------------------------------------- prices (public read, admin write)
@router.get("/prices", response_model=list[PriceOut])
async def prices(crop_id: int | None = None, market_id: int | None = None, s: AsyncSession = Depends(get_session)):
    q = select(MarketPrice).order_by(MarketPrice.price_date.desc(), MarketPrice.last_updated_at.desc()).limit(200)
    if crop_id:
        q = q.where(MarketPrice.crop_id == crop_id)
    if market_id:
        q = q.where(MarketPrice.market_id == market_id)
    return [PriceOut.model_validate(p) for p in (await s.execute(q)).scalars()]


@router.post("/admin/prices", response_model=PriceOut)
async def add_price(body: PriceIn, a: User = Depends(require_role("admin")), s: AsyncSession = Depends(get_session)):
    await ensure_crop(s, body.crop_id)
    if not await s.get(Market, body.market_id):
        raise HTTPException(422, "Unknown market")
    existing = (await s.execute(select(MarketPrice).where(
        MarketPrice.crop_id == body.crop_id, MarketPrice.market_id == body.market_id,
        MarketPrice.variety == body.variety, MarketPrice.price_date == body.price_date,
        MarketPrice.source == "admin_entered"))).scalar_one_or_none()
    p = existing or MarketPrice(source="admin_entered", **body.model_dump(exclude={"min_price", "max_price", "modal_price", "source_ref"}))
    p.min_price, p.max_price, p.modal_price = body.min_price, body.max_price, body.modal_price
    p.source_ref, p.entered_by, p.last_updated_at = body.source_ref, a.id, now_utc()
    s.add(p)
    audit(s, a.id, "price.upsert", "market_price", p.id or "new", crop_id=body.crop_id, market_id=body.market_id)
    await s.commit()
    return PriceOut.model_validate(p)


# ---------------------------------------------------------------- crop reference (admin)
@router.get("/admin/crop-reference", response_model=list[CropReferenceOut])
async def list_refs(_: User = Depends(require_role("admin")), s: AsyncSession = Depends(get_session)):
    rows = (await s.execute(select(CropReference).where(CropReference.status != "retired")
                            .order_by(CropReference.crop_id, CropReference.version.desc()))).scalars()
    return [CropReferenceOut.model_validate(r) for r in rows]


@router.post("/admin/crop-reference", response_model=CropReferenceOut)
async def create_ref(body: CropReferenceIn, a: User = Depends(require_role("admin")), s: AsyncSession = Depends(get_session)):
    await ensure_crop(s, body.crop_id)
    for lo, hi in (("crop_duration_days_min", "crop_duration_days_max"), ("storage_temp_c_min", "storage_temp_c_max"),
                   ("storage_rh_min", "storage_rh_max"), ("storage_life_days_min", "storage_life_days_max")):
        a_, b_ = getattr(body, lo), getattr(body, hi)
        if a_ is not None and b_ is not None and a_ > b_:
            raise HTTPException(422, f"{lo} must be <= {hi}")
    last = (await s.execute(select(CropReference.version).where(CropReference.crop_id == body.crop_id)
                            .order_by(CropReference.version.desc()).limit(1))).scalar_one_or_none()
    r = CropReference(**body.model_dump(), status="draft", version=(last or 0) + 1)
    s.add(r)
    await s.flush()
    audit(s, a.id, "crop_reference.create", "crop_reference", r.id)
    await s.commit()
    return CropReferenceOut.model_validate(r)


@router.post("/admin/crop-reference/{ref_id}/verify", response_model=CropReferenceOut)
async def verify_ref(ref_id: str, a: User = Depends(require_role("admin")), s: AsyncSession = Depends(get_session)):
    r = await s.get(CropReference, ref_id)
    if not r:
        raise not_found()
    # Retire the previously verified version for this crop so only one is active.
    for old in (await s.execute(select(CropReference).where(
            CropReference.crop_id == r.crop_id, CropReference.status == "verified", CropReference.id != r.id))).scalars():
        old.status = "retired"
    r.status, r.verified_by, r.verified_at = "verified", a.id, now_utc()
    audit(s, a.id, "crop_reference.verify", "crop_reference", r.id)
    await s.commit()
    return CropReferenceOut.model_validate(r)
