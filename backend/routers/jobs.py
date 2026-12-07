"""Platform cron webhook: harvest reminders, storage alerts, offer expiry. Idempotent via dedupe keys."""

import hmac
import logging
import os
from datetime import date, timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from sqlalchemy import func, select

from lib.db import SessionLocal
from lib.helpers import crop_name, now_utc
from lib.dates import today_iso
from lib.authz import require_role
from lib.notify import flush_email_queue, notify
from models.orm import (
    CropReference, HarvestDeclaration, Inspection, Offer, StorageAlert, StorageBooking, StorageChamber, StorageFacility, StorageLot, User,
)

router = APIRouter()
logger = logging.getLogger(__name__)
REMINDER_DAYS = (30, 7, 2, 0)
INSPECTION_EVERY_DAYS = 7


def _check_auth(request: Request) -> None:
    secret = os.environ.get("WEBHOOK_CRON_SECRET", "")
    auth = request.headers.get("authorization", "")
    token = auth[7:] if auth.lower().startswith("bearer ") else ""
    if not secret or not token or not hmac.compare_digest(token, secret):
        raise HTTPException(401, "Unauthorized")


async def _add_alert(s, **kw) -> bool:
    if not (await s.execute(select(StorageAlert.id).where(StorageAlert.dedupe_key == kw["dedupe_key"]))).first():
        s.add(StorageAlert(**kw))
        return True
    return False


async def _notify_storage_parties(s, facility_id: str, booking_id: str | None, params: dict, dedupe_key: str) -> None:
    facility = await s.get(StorageFacility, facility_id)
    booking = await s.get(StorageBooking, booking_id) if booking_id else None
    recipients = {facility.manager_id} if facility else set()
    if booking:
        recipients.add(booking.requester_id)
    for user_id in recipients:
        await notify(s, user_id, "storage_alert", params, link="/app/storage", dedupe_key=f"notify:{dedupe_key}:{user_id}")


async def run_daily(today: date | None = None) -> dict:
    today = today or date.fromisoformat(today_iso("Asia/Kolkata"))
    stats = {"reminders": 0, "alerts": 0, "expired_offers": 0}
    async with SessionLocal() as s:
        # Exact daily checkpoints: roughly a month before, near harvest, then confirmation due.
        for d in (await s.execute(select(HarvestDeclaration).where(
                HarvestDeclaration.status == "declared", HarvestDeclaration.expected_from >= today,
                HarvestDeclaration.expected_from <= today + timedelta(days=max(REMINDER_DAYS))))).scalars():
            days = (d.expected_from - today).days
            offset = next((o for o in REMINDER_DAYS if days == o), None)
            if offset is None:
                continue
            u = await s.get(User, d.farmer_id)
            n = await notify(s, d.farmer_id, "harvest_reminder",
                             {"crop": await crop_name(s, d.crop_id, u.language if u else "en"),
                              "date": d.expected_from.isoformat(), "days": days,
                              "stage": "prepare" if days == 30 else "confirm" if days == 0 else "near_harvest"},
                             link="/app/harvests", dedupe_key=f"harvest:{d.id}:{offset}", email=True)
            stats["reminders"] += 1 if n else 0
        # Storage alerts for lots in storage.
        for lot in (await s.execute(select(StorageLot).where(StorageLot.status != "released"))).scalars():
            ch = await s.get(StorageChamber, lot.chamber_id)
            last = (await s.execute(select(func.max(Inspection.inspected_on)).where(Inspection.lot_id == lot.id))).scalar_one()
            if (today - (last or lot.received_on)).days >= INSPECTION_EVERY_DAYS:
                added = await _add_alert(s, facility_id=ch.facility_id, lot_id=lot.id, type="inspection_due", severity="warning",
                                 params={"lot": lot.lot_code, "last": (last or lot.received_on).isoformat()},
                                 dedupe_key=f"insp:{lot.id}:{(last or lot.received_on).isoformat()}")
                if added:
                    await _notify_storage_parties(s, ch.facility_id, lot.booking_id, {"lot": lot.lot_code, "recommendation": "inspection"}, f"insp:{lot.id}:{(last or lot.received_on).isoformat()}")
                stats["alerts"] += 1
            ref = (await s.execute(select(CropReference).where(CropReference.crop_id == lot.crop_id, CropReference.status == "verified")
                                   .order_by(CropReference.version.desc()).limit(1))).scalar_one_or_none()
            if ref and ref.storage_life_days_min:
                earliest = lot.received_on + timedelta(days=ref.storage_life_days_min)
                if earliest - today <= timedelta(days=7):
                    added = await _add_alert(s, facility_id=ch.facility_id, lot_id=lot.id, type="storage_life_nearing",
                    severity="warning",
                                     params={"lot": lot.lot_code, "earliest_end": earliest.isoformat(), "source": ref.source_name,
                                             "recommendation": "inspection", "window_state": "review_due" if earliest <= today else "approaching"},
                                     dedupe_key=f"life:{lot.id}:{ref.id}")
                    if added:
                        await _notify_storage_parties(s, ch.facility_id, lot.booking_id, {"lot": lot.lot_code, "recommendation": "inspection", "window_state": "review_due" if earliest <= today else "approaching"}, f"life:{lot.id}:{ref.id}")
                    stats["alerts"] += 1
        # Booking end approaching (3 days).
        for b in (await s.execute(select(StorageBooking).where(
                StorageBooking.status.in_(("approved", "active")), StorageBooking.end_date <= today + timedelta(days=3),
                StorageBooking.end_date >= today))).scalars():
            added = await _add_alert(s, facility_id=b.facility_id, booking_id=b.id, type="booking_end_nearing", severity="info",
                             params={"end": b.end_date.isoformat()}, dedupe_key=f"bend:{b.id}")
            if added:
                await _notify_storage_parties(s, b.facility_id, b.id, {"end": b.end_date.isoformat(), "recommendation": "plan_release"}, f"bend:{b.id}")
            stats["alerts"] += 1
        # Expire stale offers.
        for o in (await s.execute(select(Offer).where(Offer.status.in_(("pending", "countered")),
                                                      Offer.expires_at < now_utc()))).scalars():
            o.status = "expired"
            stats["expired_offers"] += 1
        await s.commit()
    await flush_email_queue()
    return stats


async def _run_safely():
    try:
        logger.info("daily job: %s", await run_daily())
    except Exception:
        logger.exception("daily job failed")


@router.post("/cron/daily")
async def cron_daily(request: Request, bg: BackgroundTasks):
    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    _check_auth(request)
    try:
        await request.json()
    except Exception:
        pass  # envelope is informational; work is idempotent via dedupe keys
    bg.add_task(_run_safely)
    return {"accepted": True, "run_id": request.headers.get("x-webhook-id")}


@router.post("/admin/jobs/test-daily")
async def test_daily(today: date, _: User = Depends(require_role("admin"))):
    """Admin-only simulation trigger; exercises the same persisted reminder and alert rules."""
    return await run_daily(today)
