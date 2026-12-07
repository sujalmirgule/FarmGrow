"""Criterion: collective supply consistency (pools).

MOCKED IDENTITY ONLY — isolated in-process ASGI app, own private STATE, same
harness as the harvest-offer test file (see its header for the disclosure).

Flow: trader creates a bulk requirement with allow_collective + explicit
target_price_per_qtl (crop1=Onion, district1=Nashik per seed_facts) -> two
farmers express interest -> trader invites each -> each farmer explicitly
commits their OWN matching listing (interest != commitment) -> aggregate/
remaining stays consistent and no overcommit is possible -> trader confirms
-> per-farmer deals created. Also checks close/withdraw invariants.
"""
import pytest


def listing_payload(**overrides):
    payload = {
        "crop_id": 1, "grade": "A", "total_qty_kg": 4000, "available_from": "2026-12-08",
        "district_id": 1, "photos": [],
    }
    payload.update(overrides)
    return payload


@pytest.mark.asyncio
async def test_collective_supply_interest_invite_commit_confirm_no_overcommit(isolated_workspace):
    ws = isolated_workspace
    trader = ws.make_user("trader", trader_verification="verified")
    farmer_a = ws.make_user("farmer")
    farmer_b = ws.make_user("farmer")

    async with ws.client(trader) as c:
        r = await c.post("/requirements", json={
            "crop_id": 1, "grade": "A", "required_qty_kg": 6000, "target_price_per_qtl": 1600,
            "delivery_district_id": 1, "delivery_from": "2026-12-10", "delivery_to": "2026-12-25",
            "allow_collective": True,
        })
        assert r.status_code == 200, r.text
        requirement = r.json()
        pool_id = requirement["pool_id"]
        assert pool_id is not None

    # Farmers create their own listings to later commit from.
    async with ws.client(farmer_a) as c:
        r = await c.post("/listings", json=listing_payload())
        assert r.status_code == 200, r.text
        listing_a = r.json()
    async with ws.client(farmer_b) as c:
        r = await c.post("/listings", json=listing_payload())
        assert r.status_code == 200, r.text
        listing_b = r.json()

    # Interest is NOT commitment: expressing interest must not reserve any quantity.
    async with ws.client(farmer_a) as c:
        r = await c.post(f"/pools/{pool_id}/interest", json={"qty_kg": 3000, "note": "TEST interested"})
        assert r.status_code == 200, r.text
        pool = r.json()
        assert pool["committed_qty_kg"] == 0
        assert pool["interested_qty_kg"] == 3000
        contribution_a_id = pool["my_contribution"]["id"]

    async with ws.client(farmer_b) as c:
        r = await c.post(f"/pools/{pool_id}/interest", json={"qty_kg": 3000, "note": "TEST interested"})
        assert r.status_code == 200, r.text
        contribution_b_id = r.json()["my_contribution"]["id"]

    # Farmer cannot commit before the trader invites.
    async with ws.client(farmer_a) as c:
        r = await c.post(f"/contributions/{contribution_a_id}/commit", json={
            "listing_id": listing_a["id"], "qty_kg": 3000, "acknowledge": True,
        })
        assert r.status_code == 409, r.text

    # Trader invites both.
    async with ws.client(trader) as c:
        r = await c.post(f"/contributions/{contribution_a_id}/invite")
        assert r.status_code == 200, r.text
        r = await c.post(f"/contributions/{contribution_b_id}/invite")
        assert r.status_code == 200, r.text

    # Farmer A explicitly commits their OWN matching listing.
    async with ws.client(farmer_a) as c:
        r = await c.post(f"/contributions/{contribution_a_id}/commit", json={
            "listing_id": listing_a["id"], "qty_kg": 3000, "acknowledge": True,
        })
        assert r.status_code == 200, r.text
        pool = r.json()
        assert pool["committed_qty_kg"] == 3000

    # Overcommit guard: farmer B cannot commit more than the remaining target (3000 left).
    async with ws.client(farmer_b) as c:
        r = await c.post(f"/contributions/{contribution_b_id}/commit", json={
            "listing_id": listing_b["id"], "qty_kg": 3500, "acknowledge": True,
        })
        assert r.status_code == 409, "overcommit beyond remaining pool target must be rejected: " + r.text

        # Exactly the remaining amount succeeds.
        r = await c.post(f"/contributions/{contribution_b_id}/commit", json={
            "listing_id": listing_b["id"], "qty_kg": 3000, "acknowledge": True,
        })
        assert r.status_code == 200, r.text
        pool = r.json()
        assert pool["committed_qty_kg"] == 6000
        assert pool["status"] == "target_reached"

    # Trader confirms -> one deal per committed farmer, exact quantities.
    async with ws.client(trader) as c:
        r = await c.post(f"/pools/{pool_id}/confirm")
        assert r.status_code == 200, r.text
        confirmed = r.json()
        assert confirmed["status"] == "buyer_confirmed"

        r = await c.get("/deals")
        assert r.status_code == 200, r.text
        deals_for_pool = [d for d in r.json() if d.get("requirement_id") == requirement["id"]]
        assert len(deals_for_pool) == 2
        assert sorted(d["qty_kg"] for d in deals_for_pool) == [3000, 3000]
        assert all(d["price_per_qtl"] == 1600 for d in deals_for_pool)

        # Confirming an already-confirmed pool is rejected (no duplicate deals).
        r = await c.post(f"/pools/{pool_id}/confirm")
        assert r.status_code == 409, r.text


@pytest.mark.asyncio
async def test_collective_requirement_close_blocked_with_open_commitment(isolated_workspace):
    ws = isolated_workspace
    trader = ws.make_user("trader", trader_verification="verified")
    farmer = ws.make_user("farmer")

    async with ws.client(trader) as c:
        r = await c.post("/requirements", json={
            "crop_id": 1, "required_qty_kg": 2000, "target_price_per_qtl": 1500,
            "delivery_district_id": 1, "delivery_from": "2026-12-10", "delivery_to": "2026-12-25",
            "allow_collective": True,
        })
        assert r.status_code == 200, r.text
        requirement = r.json()
        pool_id = requirement["pool_id"]

    async with ws.client(farmer) as c:
        r = await c.post("/listings", json=listing_payload(total_qty_kg=2000))
        assert r.status_code == 200, r.text
        listing = r.json()
        r = await c.post(f"/pools/{pool_id}/interest", json={"qty_kg": 2000})
        contribution_id = r.json()["my_contribution"]["id"]

    async with ws.client(trader) as c:
        await c.post(f"/contributions/{contribution_id}/invite")

    async with ws.client(farmer) as c:
        r = await c.post(f"/contributions/{contribution_id}/commit", json={
            "listing_id": listing["id"], "qty_kg": 2000, "acknowledge": True,
        })
        assert r.status_code == 200, r.text

    # Trader cannot close the requirement while an outstanding commitment exists.
    async with ws.client(trader) as c:
        r = await c.post(f"/requirements/{requirement['id']}/close")
        assert r.status_code == 409, r.text

    # Farmer withdraws their commitment, freeing the listing quantity back up.
    async with ws.client(farmer) as c:
        r = await c.post(f"/contributions/{contribution_id}/withdraw")
        assert r.status_code == 200, r.text
        r = await c.get("/listings/mine")
        mine = next(l for l in r.json() if l["id"] == listing["id"])
        assert mine["available_qty_kg"] == 2000, "withdrawn contribution must release reserved quantity"

    async with ws.client(trader) as c:
        r = await c.post(f"/requirements/{requirement['id']}/close")
        assert r.status_code == 200, r.text
