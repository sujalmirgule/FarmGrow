"""Farmer creates an offer on a buyer requirement using one of their own active listings
of the same crop (the fixed 'Make offer' flow, customer-reported bug). Covers:
 - creating the inline listing for a crop the farmer has no active listing for (Potato, Vidarbha req)
 - rejecting an offer that references a non-existent/mismatched listing
"""
import httpx

from .conftest import api_url


def demo_login(role: str) -> str:
    r = httpx.post(api_url("/demo/login"), json={"role": role}, timeout=30)
    assert r.status_code == 200, r.text
    return r.json()["token"]


def auth(token: str) -> dict:
    return {"Authorization": f"Demo {token}"}


def test_farmer_creates_listing_and_offers_on_requirement_with_no_existing_listing():
    farmer_token = demo_login("farmer")

    # Find the Potato requirement (Vidarbha Agro Mart) - crop Ramesh has no listing for.
    reqs = httpx.get(api_url("/requirements"), headers=auth(farmer_token), timeout=30).json()
    potato_reqs = [r for r in reqs if r["crop_id"] == 3 and r["status"] == "open"]
    assert potato_reqs, "expected an open potato requirement seeded for this test"
    requirement = potato_reqs[0]

    # Confirm farmer currently has no active listing for potato (crop_id 3) - matches the
    # customer-reported empty-dropdown scenario. Residue from a previous tscheck run of this
    # same test is withdrawn first so the check stays rerun-safe without touching seed data.
    mine = httpx.get(api_url("/listings/mine"), headers=auth(farmer_token), timeout=30).json()
    potato_listings = [l for l in mine if l["crop_id"] == 3 and l["status"] == "active"]
    for stale in potato_listings:
        assert stale.get("variety") == "tscheck-potato", (
            "fixture assumption violated: farmer already has a non-tscheck active potato listing"
        )
        httpx.post(api_url(f"/listings/{stale['id']}/withdraw"), headers=auth(farmer_token), timeout=30)
    mine = httpx.get(api_url("/listings/mine"), headers=auth(farmer_token), timeout=30).json()
    potato_listings = [l for l in mine if l["crop_id"] == 3 and l["status"] == "active"]
    assert not potato_listings, "fixture assumption violated: farmer already has an active potato listing"

    # Create the listing inline (what the UI's create-listing panel does on the fix).
    listing_payload = {
        "crop_id": 3,
        "variety": "tscheck-potato",
        "grade": "A",
        "total_qty_kg": 1200,
        "asking_price_per_qtl": 1400,
        "negotiable": True,
        "available_from": "2026-12-20",
        "available_to": "2027-01-10",
        "district_id": requirement["delivery_district_id"],
        "pickup_location": "tscheck pickup point",
    }
    r = httpx.post(api_url("/listings"), json=listing_payload, headers=auth(farmer_token), timeout=30)
    assert r.status_code == 200, r.text
    listing = r.json()
    assert listing["crop_id"] == 3
    listing_id = listing["id"]

    # Now the create-listing panel auto-selects it; submit the offer referencing it + requirement.
    offer_payload = {
        "listing_id": listing_id,
        "requirement_id": requirement["id"],
        "qty_kg": 1000,
        "price_per_qtl": 1400,
        "message": "tscheck offer",
    }
    r = httpx.post(api_url("/offers"), json=offer_payload, headers=auth(farmer_token), timeout=30)
    assert r.status_code == 200, r.text
    offer = r.json()
    offer_id = offer["id"]
    assert offer["listing_id"] == listing_id
    assert offer["requirement_id"] == requirement["id"]
    assert offer["status"] == "pending"

    # Offer visible to the farmer immediately.
    mine_offers = httpx.get(api_url("/offers"), headers=auth(farmer_token), timeout=30).json()
    assert any(o["id"] == offer_id for o in mine_offers)

    # Cleanup: withdraw the tscheck listing so a later rerun starts from "no active listing" again.
    httpx.post(api_url(f"/listings/{listing_id}/withdraw"), headers=auth(farmer_token), timeout=30)


def test_farmer_offer_rejected_when_listing_does_not_exist():
    farmer_token = demo_login("farmer")
    reqs = httpx.get(api_url("/requirements"), headers=auth(farmer_token), timeout=30).json()
    requirement = reqs[0]
    offer_payload = {
        "listing_id": "00000000-0000-0000-0000-000000000000",
        "requirement_id": requirement["id"],
        "qty_kg": 100,
        "price_per_qtl": 1000,
    }
    r = httpx.post(api_url("/offers"), json=offer_payload, headers=auth(farmer_token), timeout=30)
    assert r.status_code in (400, 404, 422), r.text
