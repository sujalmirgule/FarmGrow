"""Seed demo cold-storage activity through FarmGrow's own API (so capacity, movements and alerts stay consistent).
Idempotent: skips if the demo Nashik facility already has produce lots. Run: python seed_storage_demo.py"""

import asyncio
from datetime import date, timedelta

import httpx
from dotenv import load_dotenv

load_dotenv()

from sqlalchemy import select  # noqa: E402

from lib.authz import demo_token  # noqa: E402
from lib.db import SessionLocal  # noqa: E402
from models.orm import Crop, StorageChamber, StorageFacility, StorageLot, User  # noqa: E402


async def main() -> None:
    from server import app

    async with SessionLocal() as s:
        users = {u.clerk_user_id: u for u in (await s.execute(select(User).where(User.is_demo.is_(True)))).scalars()}
        mgr = users["demo_manager_1"]
        fac = (await s.execute(select(StorageFacility).where(StorageFacility.manager_id == mgr.id))).scalars().first()
        chs = (await s.execute(select(StorageChamber).where(StorageChamber.facility_id == fac.id))).scalars().all()
        ch = chs[0]
        pick = lambda crop: next((c for c in chs if crop.lower() in c.name.lower()), ch)  # noqa: E731
        if (await s.execute(select(StorageLot.id).where(StorageLot.chamber_id.in_([c.id for c in chs])))).first():
            print("storage demo already seeded")
            return
        crops = {c.code: c.id for c in (await s.execute(select(Crop))).scalars()}

    H = lambda u: {"Authorization": f"Demo {demo_token(users[u].id)}"}  # noqa: E731
    t = date.today()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://seed") as c:
        async def call(method, path, who, body=None):
            r = await c.request(method, f"/api{path}", json=body, headers=H(who))
            if r.status_code >= 400:
                raise SystemExit(f"{method} {path} -> {r.status_code} {r.text}")
            return r.json()

        plan = [  # (farmer, crop, booked kg, start offset, intake kg or None, temp, rh, condition)
            ("demo_farmer_1", "onion", 25000, 0, 24000, 27.0, 68, "good"),
            ("demo_farmer_3", "potato", 8000, 0, 8000, 9.0, 92, "fair"),  # recorded temp above potato reference -> deviation
            ("demo_farmer_4", "grapes", 5000, 10, None, None, None, None),  # approved reservation, produce not yet received
        ]
        for farmer, crop, qty, start, intake_kg, temp, rh, cond in plan:
            b = await call("POST", "/storage/bookings", farmer, {
                "facility_id": fac.id, "chamber_id": pick(crop).id, "crop_id": crops[crop], "qty_kg": qty,
                "start_date": str(t + timedelta(days=start)), "end_date": str(t + timedelta(days=start + 90)),
                "requester_note": "Demo booking"})
            await call("POST", f"/manager/bookings/{b['id']}/approve", "demo_manager_1", {"note": "Demo approval"})
            if intake_kg:
                lot = await call("POST", f"/manager/bookings/{b['id']}/intake", "demo_manager_1", {
                    "qty_kg": intake_kg, "received_on": str(t), "intake_condition": cond, "recorded_temp_c": temp, "recorded_rh": rh})
                print("lot", lot.get("lot_code") if isinstance(lot, dict) else lot)
    print("storage demo seeded")


if __name__ == "__main__":
    asyncio.run(main())
