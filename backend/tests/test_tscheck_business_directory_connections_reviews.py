"""Criterion: owner-entered business directory, recipient connections, messages, ratings.

MOCKED IDENTITY ONLY — isolated in-process ASGI app / own STATE, same harness
disclosed in test_tscheck_harvest_photos_offer_dispatch_review.py.

Flow: a trader publishes a real test-entered business profile (owner-entered,
explicitly unverified) -> a different user (farmer) sends a connection request
-> only the recipient (business owner) can accept/reject/complete it -> both
participants can message on the thread, a third party cannot -> once
completed, one authorized review is allowed with average/count/date/author
present -> admin cannot act as the recipient to accept on their behalf.
"""
import pytest


@pytest.mark.asyncio
async def test_business_directory_connection_messages_reviews(isolated_workspace):
    ws = isolated_workspace
    owner = ws.make_user("trader", trader_verification="verified")
    farmer = ws.make_user("farmer")
    other_farmer = ws.make_user("farmer")
    admin = ws.make_user("admin")

    async with ws.client(owner) as c:
        r = await c.post("/buyers", json={
            "name": "TEST Nashik Institutional Buyer", "category": "Institutional buyer",
            "location": "TEST Nashik APMC road", "description": "TEST canteen produce buyer",
            "crop_ids": [1], "photos": [],
        })
        assert r.status_code == 200, r.text
        business = r.json()
        assert business["verification"].lower().startswith("owner-entered")
        assert business["average_rating"] is None
        assert business["review_count"] == 0

    async with ws.client(farmer) as c:
        r = await c.get("/buyers")
        assert business["id"] in [b["id"] for b in r.json()]

        # Owner cannot be connected-to by themselves (self-connection blocked) is covered
        # implicitly; here a different user sends the connection request.
        r = await c.post("/connections", json={"buyer_id": business["id"], "message": "TEST interested in supply"})
        assert r.status_code == 200, r.text
        connection = r.json()
        assert connection["status"] == "requested"
        assert connection["recipient_id"] == owner["id"]

        # Requester themselves cannot accept their own request.
        r = await c.post(f"/connections/{connection['id']}/accept")
        assert r.status_code == 404, r.text

    # Admin cannot impersonate the recipient to accept on the owner's behalf.
    async with ws.client(admin) as c:
        r = await c.post(f"/connections/{connection['id']}/accept")
        assert r.status_code == 404, r.text

    # Third party cannot read/write the private conversation thread yet.
    async with ws.client(other_farmer) as c:
        r = await c.get(f"/conversations/connection/{connection['id']}")
        assert r.status_code == 404, r.text

    # Only the recipient (business owner) accepts.
    async with ws.client(owner) as c:
        r = await c.post(f"/connections/{connection['id']}/accept")
        assert r.status_code == 200, r.text
        assert r.json()["status"] == "accepted"

        # Owner messages the requester.
        r = await c.post(f"/conversations/connection/{connection['id']}", json={"content": "TEST what volume do you need?"})
        assert r.status_code == 200, r.text

    async with ws.client(farmer) as c:
        r = await c.get(f"/conversations/connection/{connection['id']}")
        assert r.status_code == 200, r.text
        assert any("TEST what volume" in m["content"] for m in r.json())

        r = await c.post(f"/conversations/connection/{connection['id']}", json={"content": "TEST 500kg weekly"})
        assert r.status_code == 200, r.text

    # Third party still denied even after messages exist.
    async with ws.client(other_farmer) as c:
        r = await c.get(f"/conversations/connection/{connection['id']}")
        assert r.status_code == 404, r.text
        r = await c.post(f"/conversations/connection/{connection['id']}", json={"content": "TEST snooping"})
        assert r.status_code == 404, r.text

    # Only the recipient completes the interaction.
    async with ws.client(farmer) as c:
        r = await c.post(f"/connections/{connection['id']}/complete")
        assert r.status_code == 404, r.text  # requester cannot complete; only recipient can

    async with ws.client(owner) as c:
        r = await c.post(f"/connections/{connection['id']}/complete")
        assert r.status_code == 200, r.text
        assert r.json()["status"] == "completed"

    # One authorized review per author/transaction; self-review and duplicate rejected.
    async with ws.client(farmer) as c:
        r = await c.post("/reviews", json={"transaction_id": connection["id"], "rating": 5, "comment": "TEST great buyer"})
        assert r.status_code == 200, r.text
        review = r.json()
        assert review["subject_id"] == business["id"]
        assert review["author_id"] == farmer["id"]
        assert "created_at" in review  # date shown
        assert review["author_name"]  # author shown

        r = await c.post("/reviews", json={"transaction_id": connection["id"], "rating": 1, "comment": "TEST dup"})
        assert r.status_code == 409, r.text

    async with ws.client(owner) as c:
        # Only the connection requester may review this transaction (not the recipient).
        r = await c.post("/reviews", json={"transaction_id": connection["id"], "rating": 5, "comment": "TEST self"})
        assert r.status_code == 404, r.text

    async with ws.client(other_farmer) as c:
        r = await c.post("/reviews", json={"transaction_id": connection["id"], "rating": 2, "comment": "TEST unauthorized"})
        assert r.status_code == 404, r.text

    # Average/count correct and visible from the directory listing.
    async with ws.client(farmer) as c:
        r = await c.get("/buyers")
        listed = next(b for b in r.json() if b["id"] == business["id"])
        assert listed["average_rating"] == 5
        assert listed["review_count"] == 1
        assert len(listed["reviews"]) == 1
