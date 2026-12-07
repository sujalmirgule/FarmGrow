"""Scheduled reminders and storage recommendations can be simulated.

The admin-only /admin/jobs/test-daily endpoint is run against a chosen date against a lot
this test itself created (received more than the inspection interval ago), producing a
persisted, non-spoilage "inspection due" StorageAlert, and notifying BOTH the facility
manager and the original booking requester."""

import uuid
from datetime import date, timedelta
from zoneinfo import ZoneInfo

import httpx

from tests.conftest import api_url

IST = ZoneInfo("Asia/Kolkata")


def _today() -> date:
    from datetime import datetime
    return datetime.now(IST).date()


def test_simulated_daily_job_raises_inspection_due_alert_and_notifies_both_parties(
    admin_headers, manager_headers, farmer_headers,
):
    today = _today()
    tag = uuid.uuid4().hex[:8]

    # 1. Manager creates and admin approves a facility (own fixture, not seeded data).
    with httpx.Client(base_url=api_url(), timeout=30.0, headers=manager_headers) as c:
        r = c.post("/manager/facilities", json={
            "name": f"TSCHECK Alert Facility {tag}", "address": "tscheck address, MH", "district_id": 1,
            "facility_type": "cold", "rate_per_tonne_month": 800, "min_duration_days": 10,
            "chambers": [{"name": f"tscheck-chamber-{tag}", "capacity_kg": 20000}],
        })
        assert r.status_code == 200, r.text
        facility = r.json()
        facility_id, chamber_id = facility["id"], facility["chambers"][0]["id"]

    with httpx.Client(base_url=api_url(), timeout=30.0, headers=admin_headers) as c:
        r = c.post(f"/admin/facilities/{facility_id}/approve", json={"note": "tscheck approval"})
        assert r.status_code == 200, r.text
        assert r.json()["status"] == "approved"

    # 2. Farmer requests a booking against it.
    with httpx.Client(base_url=api_url(), timeout=30.0, headers=farmer_headers) as c:
        r = c.post("/storage/bookings", json={
            "facility_id": facility_id, "chamber_id": chamber_id, "crop_id": 1, "qty_kg": 500,
            "start_date": today.isoformat(), "end_date": (today + timedelta(days=60)).isoformat(),
        })
        assert r.status_code == 200, r.text
        booking_id = r.json()["id"]

    # 3. Manager approves the booking and records intake dated well past the inspection interval.
    with httpx.Client(base_url=api_url(), timeout=30.0, headers=manager_headers) as c:
        r = c.post(f"/manager/bookings/{booking_id}/approve", json={})
        assert r.status_code == 200, r.text

        received_on = today - timedelta(days=10)
        r = c.post(f"/manager/bookings/{booking_id}/intake", json={
            "qty_kg": 500, "received_on": received_on.isoformat(), "intake_condition": "good",
        })
        assert r.status_code == 200, r.text

    # 4. Admin runs the simulated daily job for "today".
    with httpx.Client(base_url=api_url(), timeout=30.0, headers=admin_headers) as c:
        r = c.post("/admin/jobs/test-daily", params={"today": today.isoformat()})
        assert r.status_code == 200, r.text
        stats = r.json()
        assert stats["alerts"] >= 1, f"expected at least one persisted alert, got {stats}"

    # 5. Manager sees the open alert, and it recommends inspection (never declares spoilage).
    with httpx.Client(base_url=api_url(), timeout=30.0, headers=manager_headers) as c:
        r = c.get("/manager/alerts")
        assert r.status_code == 200, r.text
        alerts = [a for a in r.json() if a["facility_id"] == facility_id]
        assert alerts, "no open alert found for this facility"
        assert any(a["type"] == "inspection_due" for a in alerts)
        for a in alerts:
            dump = str(a).lower()
            assert "spoiled" not in dump and "spoilage" not in dump

    # 6. BOTH the manager and the booking requester (farmer) were notified.
    with httpx.Client(base_url=api_url(), timeout=30.0, headers=manager_headers) as c:
        r = c.get("/notifications")
        assert r.status_code == 200, r.text
        mgr_notifs = [n for n in r.json()["items"] if n["type"] == "storage_alert"]
        assert mgr_notifs, "facility manager was not notified of the new storage alert"

    with httpx.Client(base_url=api_url(), timeout=30.0, headers=farmer_headers) as c:
        r = c.get("/notifications")
        assert r.status_code == 200, r.text
        farmer_notifs = [n for n in r.json()["items"] if n["type"] == "storage_alert"]
        assert farmer_notifs, "booking requester was not notified of the new storage alert"


def test_test_daily_endpoint_is_admin_only(manager_headers, farmer_headers):
    today = _today().isoformat()
    with httpx.Client(base_url=api_url(), timeout=30.0, headers=manager_headers) as c:
        r = c.post("/admin/jobs/test-daily", params={"today": today})
        assert r.status_code == 403, r.text
    with httpx.Client(base_url=api_url(), timeout=30.0, headers=farmer_headers) as c:
        r = c.post("/admin/jobs/test-daily", params={"today": today})
        assert r.status_code == 403, r.text
    with httpx.Client(base_url=api_url(), timeout=30.0) as c:
        r = c.post("/admin/jobs/test-daily", params={"today": today})
        assert r.status_code == 401, r.text
