from datetime import date, timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from lib.authz import require_role
from lib.capacity import chamber_capacity, sum_capacity
from lib.db import get_session
from routers.demo import guard_demo, same_world
from lib.helpers import ensure_crop, names_for, not_found, now_utc
from lib.media import media_for
from lib.notify import audit, flush_email_queue, notify
from models.orm import (
    CropReference, District, Inspection, StorageAlert, StorageBooking, StorageChamber, StorageFacility, StorageLot,
    StorageMovement, User,
)
from models.schemas import (
    AlertOut, BookingIn, BookingOut, CapacityOut, ChamberIn, ChamberOut, DecisionIn, FacilityIn, FacilityOut,
    FacilityPatch, InspectionIn, IntakeIn, LotOut, ManagerDashboardOut, ReleaseIn, StorageLifeOut,
)

router = APIRouter()
manager = require_role("storage_manager")
WINDOW = 30


async def facility_out(s: AsyncSession, f: StorageFacility, start: date | None = None, end: date | None = None) -> FacilityOut:
    start = start or date.today()
    end = end or start + timedelta(days=WINDOW)
    out = FacilityOut.model_validate(f)
    out.images = await media_for(s, "facility", f.id)
    chambers = (await s.execute(select(StorageChamber).where(StorageChamber.facility_id == f.id)
                                .order_by(StorageChamber.name))).scalars().all()
    caps = []
    for c in chambers:
        cap = await chamber_capacity(s, c, start, end)
        caps.append(cap)
        co = ChamberOut.model_validate(c)
        co.capacity = CapacityOut(**cap)
        out.chambers.append(co)
    out.capacity = CapacityOut(**sum_capacity(caps)) if caps else None
    return out


async def booking_outs(s: AsyncSession, rows: list[StorageBooking], show_requester_contact: bool) -> list[BookingOut]:
    names = await names_for(s, {b.requester_id for b in rows})
    out = []
    for b in rows:
        o = BookingOut.model_validate(b)
        f = await s.get(StorageFacility, b.facility_id)
        c = await s.get(StorageChamber, b.chamber_id)
        o.facility_name, o.chamber_name = (f.name if f else None), (c.name if c else None)
        if f:
            o.facility_address, o.facility_contact_phone = f.address, f.contact_phone
            o.facility_latitude, o.facility_longitude, o.facility_google_maps_url = f.latitude, f.longitude, f.google_maps_url
        u = names.get(b.requester_id)
        o.requester_name = u.full_name if u else None
        if show_requester_contact and u:
            o.requester_phone = u.phone
        o.received_qty_kg = float((await s.execute(select(func.coalesce(func.sum(StorageLot.received_qty_kg), 0))
                                                   .where(StorageLot.booking_id == b.id))).scalar_one())
        out.append(o)
    return out


def estimate_cost(qty_kg: float, rate: float, start: date, end: date) -> float:
    return round((qty_kg / 1000) * rate * ((end - start).days / 30), 2)


# ---------------------------------------------------------------- discovery & requests (farmers / traders)
@router.get("/storage/facilities", response_model=list[FacilityOut])
async def discover(district_id: int | None = None, location_query: str | None = None, start: date | None = None, end: date | None = None,
                   min_available_kg: float | None = None,
                   m: User = Depends(require_role("farmer", "trader", "admin")), s: AsyncSession = Depends(get_session)):
    q = select(StorageFacility).where(StorageFacility.status == "approved", same_world(StorageFacility.is_demo, m))
    if district_id:
        q = q.where(StorageFacility.district_id == district_id)
    if location_query and (term := location_query.strip()):
        pattern = f"%{term}%"
        q = q.where(or_(StorageFacility.address.ilike(pattern), StorageFacility.city.ilike(pattern),
                         StorageFacility.village.ilike(pattern), StorageFacility.pincode.ilike(pattern)))
    start = start or date.today()
    end = end if end and end > start else start + timedelta(days=WINDOW)
    out = [await facility_out(s, f, start, end) for f in (await s.execute(q.order_by(StorageFacility.name))).scalars()]
    if min_available_kg:
        out = [f for f in out if any(c.capacity and c.capacity.available_kg >= min_available_kg for c in f.chambers)]
    return out


@router.post("/storage/bookings", response_model=BookingOut)
async def request_booking(body: BookingIn, m: User = Depends(require_role("farmer", "trader")),
                          s: AsyncSession = Depends(get_session)):
    await ensure_crop(s, body.crop_id)
    f = await s.get(StorageFacility, body.facility_id)
    if not f or f.status != "approved":
        raise HTTPException(422, "Facility is not available")
    guard_demo(m, f.is_demo)
    c = await s.get(StorageChamber, body.chamber_id)
    if not c or c.facility_id != f.id or c.status != "active":
        raise HTTPException(422, "Chamber is not available")
    if body.start_date < date.today():
        raise HTTPException(422, "Start date cannot be in the past")
    if (body.end_date - body.start_date).days < f.min_duration_days:
        raise HTTPException(422, f"Minimum booking duration is {f.min_duration_days} days")
    cap = await chamber_capacity(s, c, body.start_date, body.end_date)
    if body.qty_kg > cap["available_kg"]:
        raise HTTPException(409, f"Only {cap['available_kg']:g} kg is available in this chamber for those dates")
    b = StorageBooking(requester_id=m.id, rate_per_tonne_month=f.rate_per_tonne_month,
                       estimated_cost=estimate_cost(body.qty_kg, f.rate_per_tonne_month, body.start_date, body.end_date),
                       status="requested", is_demo=m.is_demo, **body.model_dump())
    s.add(b)
    await notify(s, f.manager_id, "booking_requested", {"name": m.full_name, "qty": body.qty_kg, "facility": f.name},
                 link="/app/storage/bookings")
    await s.commit()
    return (await booking_outs(s, [b], False))[0]


@router.get("/storage/bookings/mine", response_model=list[BookingOut])
async def my_bookings(m: User = Depends(require_role("farmer", "trader")), s: AsyncSession = Depends(get_session)):
    rows = (await s.execute(select(StorageBooking).where(StorageBooking.requester_id == m.id)
                            .order_by(StorageBooking.created_at.desc()))).scalars().all()
    return await booking_outs(s, list(rows), False)


@router.post("/storage/bookings/{bid}/cancel", response_model=BookingOut)
async def cancel_booking(bid: str, m: User = Depends(require_role("farmer", "trader")), s: AsyncSession = Depends(get_session)):
    b = (await s.execute(select(StorageBooking).where(StorageBooking.id == bid, StorageBooking.requester_id == m.id)
                         .with_for_update())).scalar_one_or_none()
    if not b:
        raise not_found()
    if b.status not in ("requested", "approved"):
        raise HTTPException(409, f"Booking is {b.status}")
    b.status = "cancelled"
    f = await s.get(StorageFacility, b.facility_id)
    await notify(s, f.manager_id, "booking_cancelled", {"name": m.full_name, "qty": b.qty_kg}, link="/app/storage/bookings")
    await s.commit()
    return (await booking_outs(s, [b], False))[0]


# ---------------------------------------------------------------- manager: facilities
async def _my_facility(s: AsyncSession, fid: str, m: User) -> StorageFacility:
    f = (await s.execute(select(StorageFacility).where(StorageFacility.id == fid, StorageFacility.manager_id == m.id))).scalar_one_or_none()
    if not f:
        raise not_found()
    return f


@router.get("/manager/facilities", response_model=list[FacilityOut])
async def my_facilities(m: User = Depends(manager), s: AsyncSession = Depends(get_session)):
    rows = (await s.execute(select(StorageFacility).where(StorageFacility.manager_id == m.id)
                            .order_by(StorageFacility.created_at))).scalars().all()
    return [await facility_out(s, f) for f in rows]


@router.post("/manager/facilities", response_model=FacilityOut)
async def create_facility(body: FacilityIn, m: User = Depends(manager), s: AsyncSession = Depends(get_session)):
    if not await s.get(District, body.district_id):
        raise HTTPException(422, "Unknown district")
    for ch in body.chambers:
        if ch.temp_c_min is not None and ch.temp_c_max is not None and ch.temp_c_min > ch.temp_c_max:
            raise HTTPException(422, "Chamber temperature min must be <= max")
    f = StorageFacility(manager_id=m.id, status="pending", is_demo=m.is_demo, **body.model_dump(exclude={"chambers"}))
    s.add(f)
    await s.flush()
    for ch in body.chambers:
        s.add(StorageChamber(facility_id=f.id, **ch.model_dump()))
    for (aid,) in (await s.execute(select(User.id).where(User.role == "admin"))).all():
        await notify(s, aid, "facility_pending", {"name": f.name}, link="/app/admin/verifications")
    await s.commit()
    return await facility_out(s, f)


@router.patch("/manager/facilities/{fid}", response_model=FacilityOut)
async def patch_facility(fid: str, body: FacilityPatch, m: User = Depends(manager), s: AsyncSession = Depends(get_session)):
    f = await _my_facility(s, fid, m)
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(f, k, v)
    await s.commit()
    return await facility_out(s, f)


@router.post("/manager/facilities/{fid}/chambers", response_model=FacilityOut)
async def add_chamber(fid: str, body: ChamberIn, m: User = Depends(manager), s: AsyncSession = Depends(get_session)):
    f = await _my_facility(s, fid, m)
    s.add(StorageChamber(facility_id=f.id, **body.model_dump()))
    await s.commit()
    return await facility_out(s, f)


# ---------------------------------------------------------------- manager: bookings
async def _my_booking(s: AsyncSession, bid: str, m: User) -> StorageBooking:
    b = (await s.execute(select(StorageBooking).join(StorageFacility, StorageFacility.id == StorageBooking.facility_id)
                         .where(StorageBooking.id == bid, StorageFacility.manager_id == m.id)
                         .with_for_update(of=StorageBooking))).scalar_one_or_none()
    if not b:
        raise not_found()
    return b


@router.get("/manager/bookings", response_model=list[BookingOut])
async def manager_bookings(status: str | None = None, m: User = Depends(manager), s: AsyncSession = Depends(get_session)):
    q = select(StorageBooking).join(StorageFacility, StorageFacility.id == StorageBooking.facility_id).where(
        StorageFacility.manager_id == m.id)
    if status:
        q = q.where(StorageBooking.status == status)
    rows = (await s.execute(q.order_by(StorageBooking.start_date))).scalars().all()
    return await booking_outs(s, list(rows), True)


@router.post("/manager/bookings/{bid}/approve", response_model=BookingOut)
async def approve_booking(bid: str, body: DecisionIn, bg: BackgroundTasks, m: User = Depends(manager),
                          s: AsyncSession = Depends(get_session)):
    b = await _my_booking(s, bid, m)
    if b.status != "requested":
        raise HTTPException(409, f"Booking is {b.status}")
    f = await s.get(StorageFacility, b.facility_id)
    if f.status != "approved":
        raise HTTPException(409, "Facility must be verified by FarmGrow before accepting bookings")
    # Lock the chamber so two approvals can never over-allocate the same space.
    c = (await s.execute(select(StorageChamber).where(StorageChamber.id == b.chamber_id).with_for_update())).scalar_one()
    cap = await chamber_capacity(s, c, b.start_date, b.end_date, exclude_booking_id=b.id)
    if b.qty_kg > cap["available_kg"]:
        raise HTTPException(409, f"Not enough capacity: {cap['available_kg']:g} kg available for these dates")
    b.status, b.decision_note, b.decided_by, b.decided_at = "approved", body.note, m.id, now_utc()
    audit(s, m.id, "booking.approve", "storage_booking", b.id, qty=b.qty_kg)
    await notify(s, b.requester_id, "booking_decided",
                 {"status": "approved", "facility": f.name, "qty": b.qty_kg, "start": b.start_date.isoformat(),
                  "end": b.end_date.isoformat()}, link="/app/storage", email=True)
    await s.commit()
    bg.add_task(flush_email_queue)
    return (await booking_outs(s, [b], True))[0]


@router.post("/manager/bookings/{bid}/reject", response_model=BookingOut)
async def reject_booking(bid: str, body: DecisionIn, bg: BackgroundTasks, m: User = Depends(manager),
                         s: AsyncSession = Depends(get_session)):
    b = await _my_booking(s, bid, m)
    if b.status != "requested":
        raise HTTPException(409, f"Booking is {b.status}")
    f = await s.get(StorageFacility, b.facility_id)
    b.status, b.decision_note, b.decided_by, b.decided_at = "rejected", body.note, m.id, now_utc()
    audit(s, m.id, "booking.reject", "storage_booking", b.id)
    await notify(s, b.requester_id, "booking_decided",
                 {"status": "rejected", "facility": f.name, "qty": b.qty_kg, "start": b.start_date.isoformat(),
                  "end": b.end_date.isoformat()}, link="/app/storage", email=True)
    await s.commit()
    bg.add_task(flush_email_queue)
    return (await booking_outs(s, [b], True))[0]


def _out_of_range(c: StorageChamber, temp: float | None) -> bool:
    return temp is not None and ((c.temp_c_min is not None and temp < c.temp_c_min - 1) or
                                 (c.temp_c_max is not None and temp > c.temp_c_max + 1))


@router.post("/manager/bookings/{bid}/intake", response_model=LotOut)
async def intake(bid: str, body: IntakeIn, m: User = Depends(manager), s: AsyncSession = Depends(get_session)):
    """Record physically received produce against an approved reservation."""
    b = await _my_booking(s, bid, m)
    if b.status not in ("approved", "active"):
        raise HTTPException(409, "Produce can be received only against an approved booking")
    received = float((await s.execute(select(func.coalesce(func.sum(StorageLot.received_qty_kg), 0))
                                      .where(StorageLot.booking_id == b.id))).scalar_one())
    if received + body.qty_kg > b.qty_kg:
        raise HTTPException(409, f"Only {b.qty_kg - received:g} kg remains on this booking")
    c = (await s.execute(select(StorageChamber).where(StorageChamber.id == b.chamber_id).with_for_update())).scalar_one()
    ref = (await s.execute(select(CropReference).where(CropReference.crop_id == b.crop_id, CropReference.status == "verified")
                           .order_by(CropReference.version.desc()).limit(1))).scalar_one_or_none()
    n = (await s.execute(select(func.count()).select_from(StorageLot).where(StorageLot.booking_id == b.id))).scalar_one()
    lot = StorageLot(booking_id=b.id, chamber_id=c.id, crop_id=b.crop_id, lot_code=f"{b.id[:6].upper()}-{n + 1}",
                     received_qty_kg=body.qty_kg, current_qty_kg=body.qty_kg, received_on=body.received_on,
                     intake_condition=body.intake_condition, recorded_temp_c=body.recorded_temp_c,
                     recorded_rh=body.recorded_rh, reference_id=ref.id if ref else None, is_demo=b.is_demo)
    s.add(lot)
    await s.flush()
    s.add(StorageMovement(lot_id=lot.id, type="inbound", qty_kg=body.qty_kg, recorded_by=m.id))
    b.status = "active"
    if _out_of_range(c, body.recorded_temp_c):
        s.add(StorageAlert(facility_id=b.facility_id, lot_id=lot.id, type="reading_out_of_range", severity="critical",
                           params={"temp": body.recorded_temp_c, "lot": lot.lot_code}, dedupe_key=f"range:{lot.id}:intake"))
    audit(s, m.id, "lot.intake", "storage_lot", lot.id, qty=body.qty_kg)
    await s.commit()
    return (await lot_outs(s, [lot]))[0]


@router.post("/manager/bookings/{bid}/complete", response_model=BookingOut)
async def complete_booking(bid: str, m: User = Depends(manager), s: AsyncSession = Depends(get_session)):
    b = await _my_booking(s, bid, m)
    if b.status != "active":
        raise HTTPException(409, f"Booking is {b.status}")
    open_lots = (await s.execute(select(func.count()).select_from(StorageLot).where(
        StorageLot.booking_id == b.id, StorageLot.status != "released"))).scalar_one()
    if open_lots:
        raise HTTPException(409, "Release all lots before completing the booking")
    b.status = "completed"
    await s.commit()
    return (await booking_outs(s, [b], True))[0]


# ---------------------------------------------------------------- manager: lots, inspections, alerts
async def storage_life(s: AsyncSession, lot: StorageLot) -> StorageLifeOut:
    ref = await s.get(CropReference, lot.reference_id) if lot.reference_id else None
    if ref is None or ref.status == "draft":
        ref = (await s.execute(select(CropReference).where(CropReference.crop_id == lot.crop_id, CropReference.status == "verified")
                               .order_by(CropReference.version.desc()).limit(1))).scalar_one_or_none()
    insp = (await s.execute(select(Inspection).where(Inspection.lot_id == lot.id)
                            .order_by(Inspection.inspected_on.desc(), Inspection.created_at.desc()).limit(1))).scalar_one_or_none()
    temp = insp.temp_c if insp and insp.temp_c is not None else lot.recorded_temp_c
    rh = insp.rh if insp and insp.rh is not None else lot.recorded_rh
    cond = insp.condition if insp else lot.intake_condition
    if not ref or ref.storage_life_days_min is None:
        return StorageLifeOut(status="no_verified_reference", latest_condition=cond)
    ok_temp = temp is not None and (ref.storage_temp_c_min is None or temp >= ref.storage_temp_c_min) and \
        (ref.storage_temp_c_max is None or temp <= ref.storage_temp_c_max)
    ok_rh = rh is None or ((ref.storage_rh_min is None or rh >= ref.storage_rh_min) and (ref.storage_rh_max is None or rh <= ref.storage_rh_max))
    return StorageLifeOut(
        status="within_reference_conditions" if ok_temp and ok_rh and cond != "poor" else "outside_reference_conditions",
        earliest_end=lot.received_on + timedelta(days=ref.storage_life_days_min),
        latest_end=lot.received_on + timedelta(days=ref.storage_life_days_max or ref.storage_life_days_min),
        reference_temp_c_min=ref.storage_temp_c_min, reference_temp_c_max=ref.storage_temp_c_max,
        reference_rh_min=ref.storage_rh_min, reference_rh_max=ref.storage_rh_max,
        source_name=ref.source_name, source_citation=ref.source_citation, latest_condition=cond,
    )


async def lot_outs(s: AsyncSession, lots: list[StorageLot]) -> list[LotOut]:
    out = []
    for lot in lots:
        o = LotOut.model_validate(lot)
        c = await s.get(StorageChamber, lot.chamber_id)
        b = await s.get(StorageBooking, lot.booking_id)
        owner = await s.get(User, b.requester_id) if b else None
        o.chamber_name, o.facility_id = (c.name if c else None), (c.facility_id if c else None)
        o.owner_name = owner.full_name if owner else None
        o.last_inspected_on = (await s.execute(select(func.max(Inspection.inspected_on)).where(Inspection.lot_id == lot.id))).scalar_one()
        o.storage_life = await storage_life(s, lot)
        out.append(o)
    return out


async def _my_lot(s: AsyncSession, lot_id: str, m: User) -> StorageLot:
    lot = (await s.execute(select(StorageLot).join(StorageChamber, StorageChamber.id == StorageLot.chamber_id)
                           .join(StorageFacility, StorageFacility.id == StorageChamber.facility_id)
                           .where(StorageLot.id == lot_id, StorageFacility.manager_id == m.id)
                           .with_for_update(of=StorageLot))).scalar_one_or_none()
    if not lot:
        raise not_found()
    return lot


@router.get("/manager/lots", response_model=list[LotOut])
async def manager_lots(include_released: bool = False, m: User = Depends(manager), s: AsyncSession = Depends(get_session)):
    q = (select(StorageLot).join(StorageChamber, StorageChamber.id == StorageLot.chamber_id)
         .join(StorageFacility, StorageFacility.id == StorageChamber.facility_id).where(StorageFacility.manager_id == m.id))
    if not include_released:
        q = q.where(StorageLot.status != "released")
    return await lot_outs(s, list((await s.execute(q.order_by(StorageLot.received_on))).scalars()))


@router.get("/storage/lots/mine", response_model=list[LotOut])
async def my_lots(m: User = Depends(require_role("farmer", "trader")), s: AsyncSession = Depends(get_session)):
    q = select(StorageLot).join(StorageBooking, StorageBooking.id == StorageLot.booking_id).where(
        StorageBooking.requester_id == m.id, StorageLot.status != "released")
    return await lot_outs(s, list((await s.execute(q)).scalars()))


@router.post("/manager/lots/{lot_id}/release", response_model=LotOut)
async def release_lot(lot_id: str, body: ReleaseIn, m: User = Depends(manager), s: AsyncSession = Depends(get_session)):
    lot = await _my_lot(s, lot_id, m)
    if lot.status == "released":
        raise HTTPException(409, "Lot is already released")
    if body.qty_kg > lot.current_qty_kg:
        raise HTTPException(409, f"Only {lot.current_qty_kg:g} kg is in this lot")
    lot.current_qty_kg = round(lot.current_qty_kg - body.qty_kg, 2)
    lot.status = "released" if lot.current_qty_kg <= 0 else "partially_released"
    s.add(StorageMovement(lot_id=lot.id, type=body.type, qty_kg=body.qty_kg, recorded_by=m.id, note=body.note))
    audit(s, m.id, f"lot.{body.type}", "storage_lot", lot.id, qty=body.qty_kg)
    await s.commit()
    return (await lot_outs(s, [lot]))[0]


@router.post("/manager/lots/{lot_id}/inspections", response_model=LotOut)
async def inspect_lot(lot_id: str, body: InspectionIn, m: User = Depends(manager), s: AsyncSession = Depends(get_session)):
    lot = await _my_lot(s, lot_id, m)
    if body.inspected_on > date.today():
        raise HTTPException(422, "Inspection date cannot be in the future")
    s.add(Inspection(lot_id=lot.id, recorded_by=m.id, **body.model_dump()))
    c = await s.get(StorageChamber, lot.chamber_id)
    if _out_of_range(c, body.temp_c) or body.condition == "poor":
        s.add(StorageAlert(facility_id=c.facility_id, lot_id=lot.id, type="reading_out_of_range", severity="critical",
                           params={"temp": body.temp_c, "condition": body.condition, "lot": lot.lot_code},
                           dedupe_key=f"range:{lot.id}:{body.inspected_on.isoformat()}:{now_utc().timestamp():.0f}"))
    # An inspection resolves any open "inspection due" alert for this lot.
    for a in (await s.execute(select(StorageAlert).where(StorageAlert.lot_id == lot.id, StorageAlert.type == "inspection_due",
                                                         StorageAlert.resolved_at.is_(None)))).scalars():
        a.resolved_at = now_utc()
    await s.commit()
    return (await lot_outs(s, [lot]))[0]


@router.get("/manager/alerts", response_model=list[AlertOut])
async def manager_alerts(m: User = Depends(manager), s: AsyncSession = Depends(get_session)):
    q = (select(StorageAlert).join(StorageFacility, StorageFacility.id == StorageAlert.facility_id)
         .where(StorageFacility.manager_id == m.id, StorageAlert.resolved_at.is_(None))
         .order_by(StorageAlert.created_at.desc()))
    return [AlertOut.model_validate(a) for a in (await s.execute(q)).scalars()]


@router.post("/manager/alerts/{aid}/resolve", response_model=AlertOut)
async def resolve_alert(aid: str, m: User = Depends(manager), s: AsyncSession = Depends(get_session)):
    a = (await s.execute(select(StorageAlert).join(StorageFacility, StorageFacility.id == StorageAlert.facility_id)
                         .where(StorageAlert.id == aid, StorageFacility.manager_id == m.id))).scalar_one_or_none()
    if not a:
        raise not_found()
    a.resolved_at = now_utc()
    await s.commit()
    return AlertOut.model_validate(a)


@router.get("/manager/dashboard", response_model=ManagerDashboardOut)
async def manager_dashboard(m: User = Depends(manager), s: AsyncSession = Depends(get_session)):
    facs = (await s.execute(select(StorageFacility).where(StorageFacility.manager_id == m.id))).scalars().all()
    ids = [f.id for f in facs] or ["-"]
    pending = (await s.execute(select(func.count()).select_from(StorageBooking).where(
        StorageBooking.facility_id.in_(ids), StorageBooking.status == "requested"))).scalar_one()
    lots = (await s.execute(select(func.count()).select_from(StorageLot).join(StorageChamber, StorageChamber.id == StorageLot.chamber_id)
                            .where(StorageChamber.facility_id.in_(ids), StorageLot.status != "released"))).scalar_one()
    alerts = (await s.execute(select(func.count()).select_from(StorageAlert).where(
        StorageAlert.facility_id.in_(ids), StorageAlert.resolved_at.is_(None)))).scalar_one()
    return ManagerDashboardOut(facilities=[await facility_out(s, f) for f in facs], pending_bookings=pending,
                               active_lots=lots, open_alerts=alerts)
