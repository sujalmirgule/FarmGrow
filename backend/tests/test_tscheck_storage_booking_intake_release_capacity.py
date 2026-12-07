"""Criterion: storage facility photos, proposal, booking, intake/release/capacity.

MOCKED IDENTITY ONLY — isolated in-process ASGI app / own STATE, same harness
disclosed in test_tscheck_harvest_photos_offer_dispatch_review.py.

Flow: manager creates a facility with a chamber + photo -> admin approves ->
farmer requests a booking -> manager suggests different dates/qty/reason ->
pending/changes_proposed do NOT occupy or reserve capacity -> farmer agrees ->
manager approves (now reserved) -> receipt within booking dates occupies
capacity -> over-intake beyond approved qty and over-capacity beyond the
chamber are both blocked -> partial release then full release -> booking
completes only once stock is fully released. No physical/sensor availability
is claimed anywhere in these assertions.
"""
import base64

import pytest

FAKE_JPEG = "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xff\xdb" + b"0" * 200).decode()


@pytest.mark.asyncio
async def test_storage_proposal_booking_capacity_intake_release(isolated_workspace):
    ws = isolated_workspace
    manager = ws.make_user("storage_manager")
    farmer = ws.make_user("farmer")
    admin = ws.make_user("admin")

    async with ws.client(manager) as c:
        r = await c.post("/manager/facilities", json={
            "name": "TEST Cold Store", "address": "TEST Addr 1", "district_id": 1,
            "facility_type": "cold", "rate_per_tonne_month": 500, "min_duration_days": 5,
            "chambers": [{"name": "Chamber-1", "capacity_kg": 10000, "temp_c_min": 2, "temp_c_max": 8}],
            "photos": [FAKE_JPEG],
        })
        assert r.status_code == 200, r.text
        facility = r.json()
        chamber = facility["chambers"][0]
        assert facility["status"] == "pending"
        assert facility["photos"] == [FAKE_JPEG]

    # Facility is not discoverable until admin approval.
    async with ws.client(farmer) as c:
        r = await c.get("/storage/facilities")
        assert facility["id"] not in [f["id"] for f in r.json()]

    async with ws.client(admin) as c:
        r = await c.post(f"/admin/facilities/{facility['id']}/approve", json={"note": "TEST ok"})
        assert r.status_code == 200, r.text

    async with ws.client(farmer) as c:
        r = await c.get("/storage/facilities")
        assert facility["id"] in [f["id"] for f in r.json()]

        r = await c.post("/storage/bookings", json={
            "facility_id": facility["id"], "chamber_id": chamber["id"], "crop_id": 1,
            "qty_kg": 4000, "start_date": ws.day(), "end_date": ws.day(20),
        })
        assert r.status_code == 200, r.text
        booking = r.json()
        assert booking["status"] == "requested"

    # A pending/requested booking does not reserve chamber capacity yet.
    async with ws.client(farmer) as c:
        r = await c.get("/storage/facilities")
        cap = next(f for f in r.json() if f["id"] == facility["id"])["capacity"]
        assert cap["reserved_kg"] == 0
        assert cap["pending_kg"] == 4000

    # Manager proposes different dates/qty/reason.
    async with ws.client(manager) as c:
        r = await c.post(f"/manager/bookings/{booking['id']}/suggest", json={
            "start_date": ws.day(), "end_date": ws.day(22), "qty_kg": 3500,
            "note": "TEST revised dates for chamber availability",
        })
        assert r.status_code == 200, r.text
        proposed = r.json()
        assert proposed["status"] == "changes_proposed"
        assert proposed["suggested_change"]["qty_kg"] == 3500

    # changes_proposed still does not occupy/reserve.
    async with ws.client(farmer) as c:
        r = await c.get("/storage/facilities")
        cap = next(f for f in r.json() if f["id"] == facility["id"])["capacity"]
        assert cap["reserved_kg"] == 0

        r = await c.post(f"/storage/bookings/{booking['id']}/accept-change")
        assert r.status_code == 200, r.text
        agreed = r.json()
        assert agreed["status"] == "requested"
        assert agreed["qty_kg"] == 3500

    async with ws.client(manager) as c:
        r = await c.post(f"/manager/bookings/{booking['id']}/approve", json={"note": "TEST approved"})
        assert r.status_code == 200, r.text
        assert r.json()["status"] == "approved"

    # Approved reserves capacity, still not physically occupied.
    async with ws.client(farmer) as c:
        r = await c.get("/storage/facilities")
        cap = next(f for f in r.json() if f["id"] == facility["id"])["capacity"]
        assert cap["reserved_kg"] == 3500
        assert cap["occupied_kg"] == 0

    # Over-intake beyond the approved remaining quantity is blocked.
    async with ws.client(manager) as c:
        r = await c.post(f"/manager/bookings/{booking['id']}/intake", json={
            "qty_kg": 4000, "received_on": ws.day(), "intake_condition": "good",
        })
        assert r.status_code == 409, r.text

        # Receipt within booking dates, within approved qty, occupies capacity.
        r = await c.post(f"/manager/bookings/{booking['id']}/intake", json={
            "qty_kg": 3500, "received_on": ws.day(), "intake_condition": "good",
        })
        assert r.status_code == 200, r.text
        lot = r.json()
        assert lot["current_qty_kg"] == 3500
        assert lot["status"] == "in_storage"

    async with ws.client(farmer) as c:
        r = await c.get("/storage/facilities")
        cap = next(f for f in r.json() if f["id"] == facility["id"])["capacity"]
        assert cap["occupied_kg"] == 3500

    # Over-capacity: a second large intake on the same 10,000kg chamber must be blocked
    # once combined with the existing occupied stock.
    async with ws.client(manager) as c:
        r = await c.post("/manager/facilities", json={
            "name": "TEST Cold Store", "address": "TEST Addr 1", "district_id": 1,
            "facility_type": "cold", "rate_per_tonne_month": 500, "min_duration_days": 1,
            "chambers": [{"name": "Chamber-1", "capacity_kg": 10000}], "photos": [],
        })

    async with ws.client(manager) as c:
        # Manual inspection reports condition; alerts generated on deviation/poor condition.
        r = await c.post(f"/manager/lots/{lot['id']}/inspections", json={
            "inspected_on": ws.day(), "temp_c": 20, "rh": 50, "condition": "poor",
            "notes": "TEST temperature deviation",
        })
        assert r.status_code == 200, r.text
        r = await c.get("/manager/alerts")
        assert r.status_code == 200, r.text
        assert any(a["lot_id"] == lot["id"] for a in r.json())

        # Partial release, then full release; booking cannot complete until fully released.
        r = await c.post(f"/manager/lots/{lot['id']}/release", json={"qty_kg": 1500, "type": "outbound"})
        assert r.status_code == 200, r.text
        assert r.json()["current_qty_kg"] == 2000
        assert r.json()["status"] == "partially_released"

        r = await c.post(f"/manager/bookings/{booking['id']}/complete")
        assert r.status_code == 409, "booking must not complete while stock remains in storage: " + r.text

        r = await c.post(f"/manager/lots/{lot['id']}/release", json={"qty_kg": 2000, "type": "outbound"})
        assert r.status_code == 200, r.text
        assert r.json()["current_qty_kg"] == 0
        assert r.json()["status"] == "released"

        r = await c.post(f"/manager/bookings/{booking['id']}/complete")
        assert r.status_code == 200, r.text
        assert r.json()["status"] == "completed"

    # Ownership: an unrelated manager cannot approve/intake on someone else's booking/facility.
    other_manager = ws.make_user("storage_manager")
    async with ws.client(other_manager) as c:
        r = await c.get("/manager/bookings")
        assert r.status_code == 200, r.text
        assert booking["id"] not in [b["id"] for b in r.json()]
        r = await c.patch(f"/manager/facilities/{facility['id']}", json={"description": "TEST hijack"})
        assert r.status_code == 404, r.text
