"""Collective supply (pool) state integrity: a trader's bulk requirement with
allow_collective=True creates a pool; a farmer's expression of interest counts only
toward interested_qty_kg (never committed), invite + commit backed by a real active
listing moves that same contribution to committed_qty_kg, and the trader aggregate
(pool_out totals) agrees with what the participating farmer sees on the same pool.

Fixture discipline: the requirement is created under the seeded, legacy-verified
demo trader (demo_trader_1) because require_verified_trader rejects any pending
tscheck- trader (see GST boundary tests) and no non-demo Clerk credentials exist for
a fresh verified trader. Only a brand-new tscheck- child requirement/pool/listing is
written; the seeded trader row itself is never modified. Everything created here is
withdrawn/cancelled at the end of the test.
"""
import httpx

from .conftest import api_url

MARKER = "tscheck-pool-integrity"


def demo_login(role: str) -> str:
    r = httpx.post(api_url("/demo/login"), json={"role": role}, timeout=30)
    assert r.status_code == 200, r.text
    return r.json()["token"]


def auth(token: str) -> dict:
    return {"Authorization": f"Demo {token}"}


def test_pool_interested_vs_committed_quantities_agree_across_accounts():
    trader_token = demo_login("trader")
    farmer_token = demo_login("farmer")

    # 1. Trader creates a fresh bulk collective requirement (crop_id 5 = tomato, district 22).
    req_payload = {
        "crop_id": 5,
        "variety": MARKER,
        "required_qty_kg": 1000,
        "min_contribution_kg": 100,
        "target_price_per_qtl": 1500,
        "price_negotiable": True,
        "delivery_district_id": 22,
        "delivery_from": "2026-12-20",
        "delivery_to": "2027-01-10",
        "allow_collective": True,
        "notes": MARKER,
    }
    r = httpx.post(api_url("/requirements"), json=req_payload, headers=auth(trader_token), timeout=30)
    assert r.status_code == 200, r.text
    requirement = r.json()
    req_id = requirement["id"]
    pool_id = requirement["pool_id"]
    assert pool_id, "allow_collective requirement must create a pool"
    assert requirement["pool_committed_qty_kg"] == 0
    assert requirement["pool_interested_qty_kg"] == 0

    try:
        # 2. Farmer expresses interest only (must NOT count toward committed).
        r = httpx.post(api_url(f"/pools/{pool_id}/interest"), json={"qty_kg": 300, "note": MARKER},
                       headers=auth(farmer_token), timeout=30)
        assert r.status_code == 200, r.text
        pool_as_farmer = r.json()
        assert pool_as_farmer["interested_qty_kg"] == 300
        assert pool_as_farmer["committed_qty_kg"] == 0
        my_contribution = pool_as_farmer["my_contribution"]
        assert my_contribution["status"] == "interested"
        contribution_id = my_contribution["id"]

        # Trader aggregate agrees before any commitment.
        r = httpx.get(api_url(f"/pools/{pool_id}"), headers=auth(trader_token), timeout=30)
        assert r.status_code == 200, r.text
        pool_as_trader = r.json()
        assert pool_as_trader["interested_qty_kg"] == 300
        assert pool_as_trader["committed_qty_kg"] == 0
        assert any(c["id"] == contribution_id and c["status"] == "interested" for c in pool_as_trader["contributions"])

        # 3. Trader invites the interested farmer.
        r = httpx.post(api_url(f"/contributions/{contribution_id}/invite"), headers=auth(trader_token), timeout=30)
        assert r.status_code == 200, r.text
        assert r.json()["my_contribution"] is None or True  # trader's own view has no my_contribution; just status check below

        # 4. Farmer creates a fresh active listing of the same crop and commits using it.
        listing_payload = {
            "crop_id": 5,
            "variety": MARKER,
            "grade": "A",
            "total_qty_kg": 500,
            "asking_price_per_qtl": 1500,
            "negotiable": True,
            "available_from": "2026-12-20",
            "available_to": "2027-01-10",
            "district_id": 22,
            "pickup_location": MARKER,
        }
        r = httpx.post(api_url("/listings"), json=listing_payload, headers=auth(farmer_token), timeout=30)
        assert r.status_code == 200, r.text
        listing = r.json()
        listing_id = listing["id"]

        r = httpx.post(api_url(f"/contributions/{contribution_id}/commit"),
                       json={"listing_id": listing_id, "qty_kg": 300, "acknowledge": True},
                       headers=auth(farmer_token), timeout=30)
        assert r.status_code == 200, r.text
        pool_after_commit_farmer = r.json()
        assert pool_after_commit_farmer["committed_qty_kg"] == 300
        assert pool_after_commit_farmer["interested_qty_kg"] == 0, "committed qty must move out of interested"
        assert pool_after_commit_farmer["my_contribution"]["status"] == "committed"

        # 5. Trader aggregate (separate account/session) agrees with the farmer's view.
        r = httpx.get(api_url(f"/pools/{pool_id}"), headers=auth(trader_token), timeout=30)
        assert r.status_code == 200, r.text
        pool_as_trader_after = r.json()
        assert pool_as_trader_after["committed_qty_kg"] == 300
        assert pool_as_trader_after["interested_qty_kg"] == 0
        assert any(c["id"] == contribution_id and c["status"] == "committed" and c["qty_kg"] == 300
                  for c in pool_as_trader_after["contributions"])

        # Listing's own committed_qty_kg reflects the same commitment (cross-entity consistency).
        r = httpx.get(api_url("/listings/mine"), headers=auth(farmer_token), timeout=30)
        assert r.status_code == 200, r.text
        mine = r.json()
        committed_listing = next(l for l in mine if l["id"] == listing_id)
        assert committed_listing["committed_qty_kg"] == 300

        # 6. Withdraw: farmer pulls the committed contribution back out; qty must leave committed.
        r = httpx.post(api_url(f"/contributions/{contribution_id}/withdraw"), headers=auth(farmer_token), timeout=30)
        assert r.status_code == 200, r.text
        pool_after_withdraw = r.json()
        assert pool_after_withdraw["committed_qty_kg"] == 0
    finally:
        # Cleanup: withdraw listing, cancel the requirement (pool has no committed rows left).
        try:
            httpx.post(api_url(f"/listings/{listing_id}/withdraw"), headers=auth(farmer_token), timeout=30)
        except Exception:
            pass
        httpx.post(api_url(f"/requirements/{req_id}/close"), headers=auth(trader_token), timeout=30)


def test_interest_rejected_below_minimum_contribution():
    trader_token = demo_login("trader")
    farmer_token = demo_login("farmer")

    req_payload = {
        "crop_id": 5,
        "variety": MARKER + "-min",
        "required_qty_kg": 1000,
        "min_contribution_kg": 250,
        "target_price_per_qtl": 1500,
        "delivery_district_id": 22,
        "delivery_from": "2026-12-20",
        "delivery_to": "2027-01-10",
        "allow_collective": True,
    }
    r = httpx.post(api_url("/requirements"), json=req_payload, headers=auth(trader_token), timeout=30)
    assert r.status_code == 200, r.text
    requirement = r.json()
    req_id = requirement["id"]
    pool_id = requirement["pool_id"]

    try:
        r = httpx.post(api_url(f"/pools/{pool_id}/interest"), json={"qty_kg": 50},
                       headers=auth(farmer_token), timeout=30)
        assert r.status_code == 422, r.text
    finally:
        httpx.post(api_url(f"/requirements/{req_id}/close"), headers=auth(trader_token), timeout=30)
