"""Offer saved and visible to both parties: farmer creates an offer on the Kisan Agro
Traders (Demo) Onion collective requirement using Ramesh's existing Onion listing; the
trader (reachable via the fixed demo trader persona) sees it too.
"""
import httpx

from .conftest import api_url


def demo_login(role: str) -> str:
    r = httpx.post(api_url("/demo/login"), json={"role": role}, timeout=30)
    assert r.status_code == 200, r.text
    return r.json()["token"]


def auth(token: str) -> dict:
    return {"Authorization": f"Demo {token}"}


def test_offer_visible_to_both_farmer_and_trader():
    farmer_token = demo_login("farmer")
    trader_token = demo_login("trader")

    me_trader = httpx.get(api_url("/me"), headers=auth(trader_token), timeout=30).json()

    reqs = httpx.get(api_url("/requirements"), headers=auth(farmer_token), timeout=30).json()
    trader_reqs = [r for r in reqs if r["status"] == "open" and r["trader_id"] == me_trader["id"]]
    assert trader_reqs, "expected at least one open requirement owned by the demo trader"
    requirement = trader_reqs[0]

    # Fresh listing for the requirement's crop guarantees no pre-existing open negotiation
    # with this trader (the seeded onion listing already has one, by design - see seed_facts).
    listing = _create_fresh_listing(farmer_token, crop_id=requirement["crop_id"], district_id=requirement["delivery_district_id"])
    listing_id = listing["id"]

    offer_payload = {
        "listing_id": listing_id,
        "requirement_id": requirement["id"],
        "qty_kg": 500,
        "price_per_qtl": 1990,
        "message": "tscheck cross-visibility offer",
    }
    r = httpx.post(api_url("/offers"), json=offer_payload, headers=auth(farmer_token), timeout=30)
    assert r.status_code == 200, r.text
    offer_id = r.json()["id"]

    farmer_offers = httpx.get(api_url("/offers"), headers=auth(farmer_token), timeout=30).json()
    assert any(o["id"] == offer_id for o in farmer_offers)

    trader_offers = httpx.get(api_url("/offers"), headers=auth(trader_token), timeout=30).json()
    assert any(o["id"] == offer_id for o in trader_offers), "trader must see the farmer's offer"

    # Cleanup: withdraw so a later rerun doesn't hit "open negotiation already exists".
    httpx.post(api_url(f"/offers/{offer_id}/withdraw"), headers=auth(farmer_token), timeout=30)
    httpx.post(api_url(f"/listings/{listing_id}/withdraw"), headers=auth(farmer_token), timeout=30)


def _create_fresh_listing(farmer_token: str, crop_id: int, district_id: int) -> dict:
    payload = {
        "crop_id": crop_id,
        "variety": "tscheck-fresh",
        "grade": "A",
        "total_qty_kg": 900,
        "asking_price_per_qtl": 1200,
        "negotiable": True,
        "available_from": "2026-12-20",
        "available_to": "2027-01-10",
        "district_id": district_id,
        "pickup_location": "tscheck pickup",
    }
    r = httpx.post(api_url("/listings"), json=payload, headers=auth(farmer_token), timeout=30)
    assert r.status_code == 200, r.text
    return r.json()


def test_trader_can_offer_on_farmers_listing():
    trader_token = demo_login("trader")
    farmer_token = demo_login("farmer")

    # Fresh listing (garlic) guarantees no pre-existing open negotiation with this trader.
    listing = _create_fresh_listing(farmer_token, crop_id=4, district_id=22)

    offer_payload = {
        "listing_id": listing["id"],
        "qty_kg": 300,
        "price_per_qtl": 1180,
        "message": "tscheck trader-initiated offer",
    }
    r = httpx.post(api_url("/offers"), json=offer_payload, headers=auth(trader_token), timeout=30)
    assert r.status_code == 200, r.text
    offer = r.json()
    assert offer["listing_id"] == listing["id"]

    trader_offers = httpx.get(api_url("/offers"), headers=auth(trader_token), timeout=30).json()
    assert any(o["id"] == offer["id"] for o in trader_offers)

    httpx.post(api_url(f"/offers/{offer['id']}/withdraw"), headers=auth(trader_token), timeout=30)
    httpx.post(api_url(f"/listings/{listing['id']}/withdraw"), headers=auth(farmer_token), timeout=30)


def test_negotiation_counter_adds_revision_and_accept_changes_status():
    farmer_token = demo_login("farmer")
    trader_token = demo_login("trader")

    # Fresh listing (cauliflower) avoids colliding with any pre-existing open negotiation.
    listing = _create_fresh_listing(farmer_token, crop_id=6, district_id=22)

    # Trader-initiated offer does not require a requirement_id.
    offer_payload = {"listing_id": listing["id"], "qty_kg": 200, "price_per_qtl": 1150, "message": "tscheck negotiation"}
    r = httpx.post(api_url("/offers"), json=offer_payload, headers=auth(trader_token), timeout=30)
    assert r.status_code == 200, r.text
    offer = r.json()
    offer_id = offer["id"]
    assert offer["current_revision"] == 1

    # The trader just proposed, so it's the farmer's turn to respond.
    r = httpx.post(
        api_url(f"/offers/{offer_id}/counter"),
        json={"qty_kg": 200, "price_per_qtl": 1200, "message": "tscheck counter"},
        headers=auth(farmer_token),
        timeout=30,
    )
    assert r.status_code == 200, r.text
    countered = r.json()
    assert countered["current_revision"] == 2
    assert countered["status"] == "countered"

    # Trader accepts the counter.
    r = httpx.post(api_url(f"/offers/{offer_id}/accept"), headers=auth(trader_token), timeout=30)
    assert r.status_code == 200, r.text
    accepted = r.json()
    assert accepted["status"] == "accepted"
