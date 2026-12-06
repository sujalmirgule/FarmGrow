from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from lib.authz import SELF_SERVE_ROLES, current_member
from lib.db import get_session
from lib.helpers import now_utc
from lib.gstin import is_valid_gstin, normalize_gstin
from lib.notify import notify
from models.orm import (
    BuyerRequirement, Deal, District, FarmerProfile, HarvestDeclaration, HarvestListing, Offer,
    PoolContribution, StorageAlert, StorageBooking, StorageFacility, StorageLot, TraderProfile, User,
)
from models.schemas import DashboardOut, MeOut, MePatch, OnboardingIn, TraderGstinIn

router = APIRouter()


async def _me_out(s: AsyncSession, m: User) -> MeOut:
    out = MeOut(
        id=m.id, email=m.email, full_name=m.full_name, phone=m.phone, role=m.role, language=m.language,
        status=m.status, district_id=m.district_id, onboarded=m.onboarded_at is not None,
        is_demo=bool(m.is_demo), details=m.details or {},
    )
    if m.role == "trader":
        p = await s.get(TraderProfile, m.id)
        if p:
            out.trader_verification = p.verification_status
            out.trader_verification_note = p.verification_note
            out.trader_gstin_format_valid = p.gstin_format_valid
            out.trader_verification_provider = p.verification_provider
            out.trader_verification_checked_at = p.verification_checked_at
            out.trader_gstin = p.gstin
    return out


@router.get("/me", response_model=MeOut)
async def get_me(m: User = Depends(current_member), s: AsyncSession = Depends(get_session)):
    return await _me_out(s, m)


@router.post("/me/onboarding", response_model=MeOut)
async def onboarding(body: OnboardingIn, m: User = Depends(current_member), s: AsyncSession = Depends(get_session)):
    if m.onboarded_at is not None:
        raise HTTPException(409, "Onboarding already completed")
    if body.role not in SELF_SERVE_ROLES:
        raise HTTPException(403, "Not allowed")
    if not await s.get(District, body.district_id):
        raise HTTPException(422, "Unknown district")
    m.role, m.full_name, m.phone = body.role, body.full_name.strip(), body.phone
    m.district_id, m.language, m.onboarded_at = body.district_id, body.language, now_utc()
    m.details = body.details
    if body.role == "farmer":
        s.add(FarmerProfile(user_id=m.id, village=body.village, taluka=body.taluka,
                            land_acres=body.land_acres, fpo_name=body.fpo_name))
    elif body.role == "trader":
        gstin = normalize_gstin(body.gstin or "")
        valid = is_valid_gstin(gstin)
        status = "pending" if valid else "invalid"
        note = None if valid else "GSTIN structure or checksum is invalid. Correct it before verification can continue."
        s.add(TraderProfile(user_id=m.id, business_name=body.business_name.strip(), gstin=gstin,
                            apmc_license_no=body.apmc_license_no, verification_status=status, gstin_format_valid=valid,
                            verification_note=note, verification_provider="format_checksum", verification_checked_at=now_utc(),
                            verification_response={"mode": "no_provider_configured", "format_valid": valid}))
        if not valid:
            for (aid,) in (await s.execute(select(User.id).where(User.role == "admin"))).all():
                await notify(s, aid, "trader_gstin_exception", {"name": m.full_name, "business": body.business_name},
                             link="/app/admin/verifications")
    await s.commit()
    return await _me_out(s, m)


@router.put("/me/trader/gstin", response_model=MeOut)
async def update_trader_gstin(body: TraderGstinIn, m: User = Depends(current_member), s: AsyncSession = Depends(get_session)):
    if m.role != "trader":
        raise HTTPException(403, "Only traders can update GSTIN")
    profile = await s.get(TraderProfile, m.id)
    if not profile:
        raise HTTPException(404, "Trader profile not found")
    gstin = normalize_gstin(body.gstin)
    valid = is_valid_gstin(gstin)
    profile.gstin, profile.gstin_format_valid = gstin, valid
    profile.verification_status = "pending" if valid else "invalid"
    profile.verification_note = None if valid else "GSTIN structure or checksum is invalid."
    profile.verification_provider, profile.verification_checked_at = "format_checksum", now_utc()
    profile.verification_response, profile.verification_attempts = {"mode": "no_provider_configured", "format_valid": valid}, 0
    await s.commit()
    return await _me_out(s, m)


@router.post("/me/trader/gstin/retry", response_model=MeOut)
async def retry_gstin_verification(m: User = Depends(current_member), s: AsyncSession = Depends(get_session)):
    if m.role != "trader":
        raise HTTPException(403, "Only traders can retry GST verification")
    profile = await s.get(TraderProfile, m.id)
    if not profile or not profile.gstin:
        raise HTTPException(422, "Add a GSTIN before requesting verification")
    if not is_valid_gstin(profile.gstin):
        profile.gstin_format_valid, profile.verification_status = False, "invalid"
        profile.verification_note = "GSTIN structure or checksum is invalid."
        await s.commit()
        return await _me_out(s, m)
    if profile.verification_checked_at and (now_utc() - profile.verification_checked_at).total_seconds() < 60:
        raise HTTPException(429, "Please wait one minute before retrying verification")
    # Integration boundary: a configured authorized GSP/ASP replaces this branch; format alone never verifies.
    profile.gstin_format_valid = True
    profile.verification_status = "unable_to_verify"
    profile.verification_note = "No authorized GST verification provider is configured. Your GSTIN has not been verified."
    profile.verification_provider = "not_configured"
    profile.verification_checked_at = now_utc()
    profile.verification_attempts += 1
    profile.verification_response = {"status": "provider_not_configured", "format_valid": True}
    for (aid,) in (await s.execute(select(User.id).where(User.role == "admin"))).all():
        await notify(s, aid, "trader_gstin_exception", {"name": m.full_name, "business": profile.business_name},
                     link="/app/admin/verifications", dedupe_key=f"gstin-exception:{m.id}:{profile.verification_attempts}")
    await s.commit()
    return await _me_out(s, m)


@router.patch("/me", response_model=MeOut)
async def patch_me(body: MePatch, m: User = Depends(current_member), s: AsyncSession = Depends(get_session)):
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(m, k, {**(m.details or {}), **v} if k == "details" else v)
    await s.commit()
    return await _me_out(s, m)


async def _count(s: AsyncSession, stmt) -> float:
    return float((await s.execute(stmt)).scalar_one() or 0)


@router.get("/dashboard", response_model=DashboardOut)
async def dashboard(m: User = Depends(current_member), s: AsyncSession = Depends(get_session)):
    c: dict[str, float] = {}
    if m.role == "farmer":
        c["declarations"] = await _count(s, select(func.count()).select_from(HarvestDeclaration).where(
            HarvestDeclaration.farmer_id == m.id, HarvestDeclaration.status == "declared"))
        c["active_listings"] = await _count(s, select(func.count()).select_from(HarvestListing).where(
            HarvestListing.farmer_id == m.id, HarvestListing.status == "active"))
        c["open_offers"] = await _count(s, select(func.count()).select_from(Offer).where(
            Offer.farmer_id == m.id, Offer.status.in_(("pending", "countered"))))
        c["pool_contributions"] = await _count(s, select(func.count()).select_from(PoolContribution).where(
            PoolContribution.farmer_id == m.id, PoolContribution.status.in_(("interested", "invited", "committed"))))
        c["deals"] = await _count(s, select(func.count()).select_from(Deal).where(Deal.farmer_id == m.id))
        c["bookings"] = await _count(s, select(func.count()).select_from(StorageBooking).where(
            StorageBooking.requester_id == m.id, StorageBooking.status.in_(("requested", "approved", "active"))))
    elif m.role == "trader":
        c["open_requirements"] = await _count(s, select(func.count()).select_from(BuyerRequirement).where(
            BuyerRequirement.trader_id == m.id, BuyerRequirement.status == "open"))
        c["open_offers"] = await _count(s, select(func.count()).select_from(Offer).where(
            Offer.trader_id == m.id, Offer.status.in_(("pending", "countered"))))
        c["deals"] = await _count(s, select(func.count()).select_from(Deal).where(Deal.trader_id == m.id))
        c["contracted_kg"] = await _count(s, select(func.coalesce(func.sum(Deal.qty_kg), 0)).where(
            Deal.trader_id == m.id, Deal.status != "cancelled"))
        c["active_listings_market"] = await _count(s, select(func.count()).select_from(HarvestListing).where(
            HarvestListing.status == "active"))
    elif m.role == "storage_manager":
        fac_ids = select(StorageFacility.id).where(StorageFacility.manager_id == m.id)
        c["facilities"] = await _count(s, select(func.count()).select_from(StorageFacility).where(
            StorageFacility.manager_id == m.id))
        c["pending_bookings"] = await _count(s, select(func.count()).select_from(StorageBooking).where(
            StorageBooking.facility_id.in_(fac_ids), StorageBooking.status == "requested"))
        c["active_lots"] = await _count(s, select(func.count()).select_from(StorageLot).join(
            StorageBooking, StorageBooking.id == StorageLot.booking_id).where(
            StorageBooking.facility_id.in_(fac_ids), StorageLot.status != "released"))
        c["open_alerts"] = await _count(s, select(func.count()).select_from(StorageAlert).where(
            StorageAlert.facility_id.in_(fac_ids), StorageAlert.resolved_at.is_(None)))
    return DashboardOut(counts=c)
