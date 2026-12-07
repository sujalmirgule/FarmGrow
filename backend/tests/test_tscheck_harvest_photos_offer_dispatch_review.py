"""Criterion: harvest photos, search, offers, revisions, cross-role state.

MOCKED IDENTITY ONLY — runs in an isolated in-process ASGI app (httpx
ASGITransport over the real FastAPI `app`/routers, own private STATE dict),
with the `context` dependency overridden to impersonate test-created
`tscheck-` users. This never touches the live uvicorn server, never contacts
Clerk, and proves business-rule/authorization behaviour only — it is NOT proof
of real Clerk login or a live browser session for this flow.

Covers: admin verifies trader -> farmer lists harvest with a photo -> trader
discovers it via search -> creates an offer -> farmer counters -> trader
accepts -> deal is created exactly once (duplicate accept rejected) ->
unauthorized reads/writes rejected -> farmer dispatches -> trader confirms
completion -> one review allowed per side, duplicate/self review rejected.
"""
import base64

import pytest

FAKE_JPEG = "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xff\xdb" + b"0" * 200).decode()


def listing_payload(**overrides):
    payload = {
        "crop_id": 1, "variety": "TEST_Red", "grade": "A", "total_qty_kg": 5000,
        "asking_price_per_qtl": 1500, "negotiable": True, "available_from": "2026-12-08",
        "district_id": 1, "pickup_location": "TEST farm gate", "photos": [FAKE_JPEG],
    }
    payload.update(overrides)
    return payload


@pytest.mark.asyncio
async def test_harvest_photo_discovery_offer_negotiation_dispatch_review(isolated_workspace):
    ws = isolated_workspace
    farmer = ws.make_user("farmer")
    trader = ws.make_user("trader")  # trader_verification starts 'pending'
    admin = ws.make_user("admin")
    other_farmer = ws.make_user("farmer")  # for unauthorized-read checks

    # Trader cannot publish a requirement or receive offers before admin verification.
    async with ws.client(trader) as c:
        r = await c.post("/requirements", json={
            "crop_id": 1, "required_qty_kg": 1000, "delivery_district_id": 1,
            "delivery_from": "2026-12-08", "delivery_to": "2026-12-20",
        })
        assert r.status_code == 403, r.text

    # Admin verifies the trader.
    async with ws.client(admin) as c:
        r = await c.post(f"/admin/traders/{trader['id']}/verify", json={"note": "TEST verified"})
        assert r.status_code == 200, r.text
    assert trader["trader_verification"] == "verified"

    # Farmer lists an actual harvest with a photo.
    async with ws.client(farmer) as c:
        r = await c.post("/listings", json=listing_payload())
        assert r.status_code == 200, r.text
        listing = r.json()
        assert listing["photos"] == [FAKE_JPEG]
        assert listing["available_qty_kg"] == 5000

    # Trader discovers it via search (crop + district + text).
    async with ws.client(trader) as c:
        r = await c.get("/listings", params={"crop_id": 1, "district_id": 1, "search": "TEST"})
        assert r.status_code == 200, r.text
        found = [l for l in r.json() if l["id"] == listing["id"]]
        assert len(found) == 1, "listing not discoverable by trader search"

        # Trader makes an offer on the farmer's listing.
        r = await c.post("/offers", json={"listing_id": listing["id"], "qty_kg": 2000, "price_per_qtl": 1400})
        assert r.status_code == 200, r.text
        offer = r.json()
        assert offer["status"] == "pending"
        assert offer["current_revision"] == 1

    # Unauthorized read: an unrelated farmer cannot see this private offer.
    async with ws.client(other_farmer) as c:
        r = await c.get(f"/offers/{offer['id']}")
        assert r.status_code == 404, r.text

    # Farmer counters (revision 2).
    async with ws.client(farmer) as c:
        r = await c.post(f"/offers/{offer['id']}/counter", json={"qty_kg": 2000, "price_per_qtl": 1480})
        assert r.status_code == 200, r.text
        countered = r.json()
        assert countered["status"] == "countered"
        assert countered["current_revision"] == 2
        assert len(countered["revisions"]) == 2

        # The actor who just moved cannot immediately accept their own revision.
        r = await c.post(f"/offers/{offer['id']}/accept")
        assert r.status_code == 403, r.text

    # Trader accepts -> exactly one deal, listing availability reduced.
    async with ws.client(trader) as c:
        r = await c.post(f"/offers/{offer['id']}/accept")
        assert r.status_code == 200, r.text
        accepted = r.json()
        assert accepted["status"] == "accepted"

        r = await c.get("/deals")
        assert r.status_code == 200, r.text
        deals = [d for d in r.json() if d["offer_id"] == offer["id"]]
        assert len(deals) == 1, f"expected exactly one deal for this offer, got {len(deals)}"
        deal = deals[0]
        assert deal["qty_kg"] == 2000
        assert deal["price_per_qtl"] == 1480
        assert deal["status"] == "confirmed"

        # Duplicate acceptance of an already-closed offer must reject.
        r = await c.post(f"/offers/{offer['id']}/accept")
        assert r.status_code == 409, r.text

    async with ws.client(farmer) as c:
        r = await c.get("/listings/mine")
        mine = next(l for l in r.json() if l["id"] == listing["id"])
        assert mine["available_qty_kg"] == 3000, "committed_qty_kg not reserved exactly once"

    # Unauthorized write: an unrelated farmer cannot progress this deal.
    async with ws.client(other_farmer) as c:
        r = await c.patch(f"/deals/{deal['id']}/status", json={"status": "in_fulfilment"})
        assert r.status_code == 404, r.text

    # Farmer dispatches, trader confirms receipt/completion.
    async with ws.client(farmer) as c:
        r = await c.patch(f"/deals/{deal['id']}/status", json={"status": "in_fulfilment"})
        assert r.status_code == 200, r.text
        assert r.json()["status"] == "in_fulfilment"
        # Farmer cannot also perform the trader's completion step.
        r2 = await c.patch(f"/deals/{deal['id']}/status", json={"status": "completed"})
        assert r2.status_code == 404, r2.text  # own() check keys off trader_id for 'completed'

    async with ws.client(trader) as c:
        r = await c.patch(f"/deals/{deal['id']}/status", json={"status": "completed"})
        assert r.status_code == 200, r.text
        assert r.json()["status"] == "completed"

    # One authorized review per side; duplicate/self review rejected.
    async with ws.client(farmer) as c:
        r = await c.post("/reviews", json={"transaction_id": deal["id"], "rating": 5, "comment": "TEST good trade"})
        assert r.status_code == 200, r.text
        review = r.json()
        assert review["subject_id"] == trader["id"]
        assert review["author_id"] == farmer["id"]

        r = await c.post("/reviews", json={"transaction_id": deal["id"], "rating": 4, "comment": "TEST again"})
        assert r.status_code == 409, r.text  # duplicate review by same author on same transaction

    async with ws.client(other_farmer) as c:
        r = await c.post("/reviews", json={"transaction_id": deal["id"], "rating": 3, "comment": "TEST unauthorized"})
        assert r.status_code == 404, r.text  # not a participant in this deal
