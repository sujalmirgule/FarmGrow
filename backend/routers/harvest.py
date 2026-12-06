from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from lib.authz import current_member, require_role
from lib.db import get_session
from routers.demo import guard_demo, same_world
from lib.helpers import ensure_crop, names_for, not_found
from lib.media import media_for, media_map
from models.orm import CropReference, District, HarvestDeclaration, HarvestListing, User
from models.schemas import DeclarationIn, DeclarationOut, DeclarationStatusIn, ListingIn, ListingOut, MaturityEstimateOut

router = APIRouter()


@router.get("/harvest/maturity-estimate", response_model=MaturityEstimateOut)
async def maturity_estimate(crop_id: int, sowing_date: date, variety: str | None = None,
                            _: User = Depends(require_role("farmer")), s: AsyncSession = Depends(get_session)):
    """Only cited, verified Indian-extension references can produce an estimate."""
    query = select(CropReference).where(CropReference.crop_id == crop_id, CropReference.status == "verified",
                                        CropReference.crop_duration_days_min.is_not(None), CropReference.crop_duration_days_max.is_not(None))
    if variety:
        query = query.where(CropReference.variety.ilike(variety.strip()))
    else:
        query = query.where(CropReference.variety.is_(None))
    ref = (await s.execute(query.order_by(CropReference.verified_at.desc()).limit(1))).scalar_one_or_none()
    if not ref:
        return MaturityEstimateOut(available=False, explanation="No verified Indian extension maturity reference is available for this crop and variety. Add a cited reference before relying on a planning estimate.")
    return MaturityEstimateOut(
        available=True, estimated_from=sowing_date.fromordinal(sowing_date.toordinal() + ref.crop_duration_days_min),
        estimated_to=sowing_date.fromordinal(sowing_date.toordinal() + ref.crop_duration_days_max),
        explanation="Planning estimate from the cited crop-duration range. Weather, field conditions and local agronomy can shift the actual harvest window.",
        source_name=ref.source_name, source_url=ref.source_url, source_citation=ref.source_citation,
        reliability=ref.reliability, last_reviewed_at=ref.last_reviewed_at,
    )


async def listing_out(s: AsyncSession, x: HarvestListing, names: dict[str, User] | None = None) -> ListingOut:
    o = ListingOut.model_validate(x)
    o.available_qty_kg = round(x.total_qty_kg - x.committed_qty_kg, 2)
    if names and x.farmer_id in names:
        o.farmer_name = names[x.farmer_id].full_name
    o.images = await media_for(s, "listing", x.id)
    return o


async def _check_district(s: AsyncSession, district_id: int):
    if not await s.get(District, district_id):
        raise HTTPException(422, "Unknown district")


# ---------------------------------------------------------------- declarations
@router.get("/declarations/mine", response_model=list[DeclarationOut])
async def my_declarations(m: User = Depends(require_role("farmer")), s: AsyncSession = Depends(get_session)):
    rows = list((await s.execute(select(HarvestDeclaration).where(HarvestDeclaration.farmer_id == m.id)
                                 .order_by(HarvestDeclaration.expected_from))).scalars())
    assets = await media_map(s, "declaration", [r.id for r in rows])
    out = [DeclarationOut.model_validate(r) for r in rows]
    for item in out:
        item.images = assets.get(item.id, [])
    return out


@router.post("/declarations", response_model=DeclarationOut)
async def create_declaration(body: DeclarationIn, m: User = Depends(require_role("farmer")),
                             s: AsyncSession = Depends(get_session)):
    await ensure_crop(s, body.crop_id)
    await _check_district(s, body.district_id)
    d = HarvestDeclaration(farmer_id=m.id, is_demo=m.is_demo, **body.model_dump())
    s.add(d)
    await s.commit()
    return DeclarationOut.model_validate(d)


@router.patch("/declarations/{decl_id}/status", response_model=DeclarationOut)
async def declaration_status(decl_id: str, body: DeclarationStatusIn, m: User = Depends(require_role("farmer")),
                             s: AsyncSession = Depends(get_session)):
    d = (await s.execute(select(HarvestDeclaration).where(
        HarvestDeclaration.id == decl_id, HarvestDeclaration.farmer_id == m.id))).scalar_one_or_none()
    if not d:
        raise not_found()
    if d.status in ("cancelled", "listed"):
        raise HTTPException(409, f"Declaration is already {d.status}")
    d.status = body.status
    await s.commit()
    return DeclarationOut.model_validate(d)


@router.get("/declarations/upcoming", response_model=list[DeclarationOut])
async def upcoming_declarations(crop_id: int | None = None, district_id: int | None = None,
                                m: User = Depends(require_role("trader", "admin")),
                                s: AsyncSession = Depends(get_session)):
    q = select(HarvestDeclaration).where(
        same_world(HarvestDeclaration.is_demo, m),
        HarvestDeclaration.status == "declared", HarvestDeclaration.visible_to_buyers.is_(True),
        HarvestDeclaration.expected_to >= date.today()).order_by(HarvestDeclaration.expected_from).limit(200)
    if crop_id:
        q = q.where(HarvestDeclaration.crop_id == crop_id)
    if district_id:
        q = q.where(HarvestDeclaration.district_id == district_id)
    rows = list((await s.execute(q)).scalars())
    names = await names_for(s, {r.farmer_id for r in rows})
    out = []
    for r in rows:
        o = DeclarationOut.model_validate(r)
        o.farmer_name = names[r.farmer_id].full_name if r.farmer_id in names else None
        out.append(o)
    return out


# ---------------------------------------------------------------- listings
@router.get("/listings/mine", response_model=list[ListingOut])
async def my_listings(m: User = Depends(require_role("farmer")), s: AsyncSession = Depends(get_session)):
    rows = (await s.execute(select(HarvestListing).where(HarvestListing.farmer_id == m.id)
                            .order_by(HarvestListing.created_at.desc()))).scalars()
    return [await listing_out(s, r) for r in rows]


@router.post("/listings", response_model=ListingOut)
async def create_listing(body: ListingIn, m: User = Depends(require_role("farmer")), s: AsyncSession = Depends(get_session)):
    await ensure_crop(s, body.crop_id)
    await _check_district(s, body.district_id)
    if body.declaration_id:
        d = (await s.execute(select(HarvestDeclaration).where(
            HarvestDeclaration.id == body.declaration_id, HarvestDeclaration.farmer_id == m.id)
            .with_for_update())).scalar_one_or_none()
        if not d:
            raise HTTPException(422, "Declaration not found")
        if d.crop_id != body.crop_id:
            raise HTTPException(422, "Listing crop must match the declaration")
        if d.status in ("cancelled", "listed"):
            raise HTTPException(409, f"Declaration is already {d.status}")
        d.status = "listed"
    x = HarvestListing(farmer_id=m.id, is_demo=m.is_demo, **body.model_dump())
    s.add(x)
    await s.commit()
    return await listing_out(s, x)


@router.post("/listings/{listing_id}/withdraw", response_model=ListingOut)
async def withdraw_listing(listing_id: str, m: User = Depends(require_role("farmer")), s: AsyncSession = Depends(get_session)):
    x = (await s.execute(select(HarvestListing).where(
        HarvestListing.id == listing_id, HarvestListing.farmer_id == m.id).with_for_update())).scalar_one_or_none()
    if not x:
        raise not_found()
    if x.status != "active":
        raise HTTPException(409, f"Listing is {x.status}")
    if x.committed_qty_kg > 0:
        raise HTTPException(409, "Listing has committed quantity (deals or collective commitments) and cannot be withdrawn")
    x.status = "withdrawn"
    await s.commit()
    return await listing_out(s, x)


@router.get("/listings", response_model=list[ListingOut])
async def browse_listings(crop_id: int | None = None, district_id: int | None = None,
                          m: User = Depends(current_member), s: AsyncSession = Depends(get_session)):
    q = select(HarvestListing).where(HarvestListing.status == "active", same_world(HarvestListing.is_demo, m)).order_by(HarvestListing.available_from).limit(200)
    if crop_id:
        q = q.where(HarvestListing.crop_id == crop_id)
    if district_id:
        q = q.where(HarvestListing.district_id == district_id)
    rows = list((await s.execute(q)).scalars())
    names = await names_for(s, {r.farmer_id for r in rows})
    return [await listing_out(s, r, names) for r in rows]


@router.get("/listings/{listing_id}", response_model=ListingOut)
async def get_listing(listing_id: str, m: User = Depends(current_member), s: AsyncSession = Depends(get_session)):
    x = await s.get(HarvestListing, listing_id)
    if not x or (x.status != "active" and x.farmer_id != m.id and m.role != "admin"):
        raise not_found()
    return await listing_out(s, x, await names_for(s, {x.farmer_id}))
