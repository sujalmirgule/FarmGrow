"""Single source of truth for storage capacity.

For a chamber and date range [start, end):
  occupied  = Σ current_qty of lots physically in the chamber (not released)
  reserved  = peak over days of Σ (approved/active booking qty − qty already received) for bookings overlapping that day
  available = capacity − occupied − reserved   (never below 0)
  pending   = Σ qty of REQUESTED bookings overlapping the range (shown, never deducted)
"""

from collections import defaultdict
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.orm import StorageBooking, StorageChamber, StorageLot

HOLDING = ("approved", "active")


async def chamber_capacity(
    s: AsyncSession, chamber: StorageChamber, start: date, end: date, exclude_booking_id: str | None = None
) -> dict:
    occupied = (await s.execute(
        select(func.coalesce(func.sum(StorageLot.current_qty_kg), 0))
        .where(StorageLot.chamber_id == chamber.id, StorageLot.status != "released")
    )).scalar_one()

    bookings = (await s.execute(
        select(StorageBooking).where(
            StorageBooking.chamber_id == chamber.id,
            StorageBooking.status.in_(HOLDING + ("requested",)),
            StorageBooking.start_date < end, StorageBooking.end_date > start,
        )
    )).scalars().all()
    ids = [b.id for b in bookings if b.status in HOLDING]
    received: dict[str, float] = defaultdict(float)
    if ids:
        for bid, qty in (await s.execute(
            select(StorageLot.booking_id, func.sum(StorageLot.received_qty_kg))
            .where(StorageLot.booking_id.in_(ids)).group_by(StorageLot.booking_id)
        )).all():
            received[bid] = float(qty or 0)

    day_reserved: dict[date, float] = defaultdict(float)
    pending = 0.0
    for b in bookings:
        if b.id == exclude_booking_id:
            continue
        if b.status == "requested":
            pending += b.qty_kg
            continue
        remaining = max(0.0, b.qty_kg - received[b.id])
        if remaining <= 0:
            continue
        d = max(b.start_date, start)
        while d < min(b.end_date, end):
            day_reserved[d] += remaining
            d += timedelta(days=1)
    reserved = max(day_reserved.values(), default=0.0)
    cap = float(chamber.capacity_kg) if chamber.status == "active" else 0.0
    return {
        "capacity_kg": float(chamber.capacity_kg),
        "occupied_kg": float(occupied),
        "reserved_kg": round(reserved, 2),
        "available_kg": round(max(0.0, cap - float(occupied) - reserved), 2),
        "pending_kg": round(pending, 2),
    }


def sum_capacity(items: list[dict]) -> dict:
    keys = ("capacity_kg", "occupied_kg", "reserved_kg", "available_kg", "pending_kg")
    return {k: round(sum(i[k] for i in items), 2) for k in keys}
