from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from lib.authz import require_role
from lib.db import get_session
from lib.helpers import ensure_crop, not_found, now_utc
from lib.notify import audit
from models.orm import Crop, CropReference, District, Market, User
from models.schemas import (
    CropOut, CropReferenceIn, CropReferenceOut, DistrictOut, MarketOut, ReferenceOut,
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
