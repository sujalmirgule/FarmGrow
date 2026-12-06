"""Cold storage booking workflow: farmer requests a booking at a demo facility; the
facility's manager sees it in their booking requests and can approve it.
"""
import httpx

from .conftest import api_url


def demo_login(role: str) -> str:
    r = httpx.post(api_url("/demo/login"), json={"role": role}, timeout=30)
    assert r.status_code == 200, r.text
    return r.json()["token"]


def auth(token: str) -> dict:
    return {"Authorization": f"Demo {token}"}


def test_farmer_booking_request_seen_and_approved_by_manager():
    farmer_token = demo_login("farmer")
    manager_token = demo_login("storage_manager")

    facilities = httpx.get(api_url("/storage/facilities"), headers=auth(farmer_token), timeout=30).json()
    assert facilities, "expected at least one demo facility"

    me_manager = httpx.get(api_url("/me"), headers=auth(manager_token), timeout=30).json()
    own_facilities = [f for f in facilities if f.get("manager_id") == me_manager["id"]]
    assert own_facilities, "fixture assumption: demo manager must manage a seeded facility"
    facility = own_facilities[0]
    chamber = facility["chambers"][0]

    booking_payload = {
        "facility_id": facility["id"],
        "chamber_id": chamber["id"],
        "crop_id": chamber.get("crop_id") or 1,
        "qty_kg": 500,
        "start_date": "2027-01-15",
        "end_date": "2027-02-15",
        "requester_note": "tscheck booking request",
    }
    r = httpx.post(api_url("/storage/bookings"), json=booking_payload, headers=auth(farmer_token), timeout=30)
    assert r.status_code == 200, r.text
    booking = r.json()
    booking_id = booking["id"]
    assert booking["status"] == "requested"

    # Visible in farmer's own bookings.
    mine = httpx.get(api_url("/storage/bookings/mine"), headers=auth(farmer_token), timeout=30).json()
    assert any(b["id"] == booking_id for b in mine)

    # Visible to the manager's booking requests.
    mgr_bookings = httpx.get(api_url("/manager/bookings"), headers=auth(manager_token), timeout=30).json()
    assert any(b["id"] == booking_id for b in mgr_bookings), "manager must see the farmer's booking request"

    # Manager approves it.
    r = httpx.post(
        api_url(f"/manager/bookings/{booking_id}/approve"),
        json={"note": "tscheck approved"},
        headers=auth(manager_token),
        timeout=30,
    )
    assert r.status_code == 200, r.text
    approved = r.json()
    assert approved["status"] == "approved"
