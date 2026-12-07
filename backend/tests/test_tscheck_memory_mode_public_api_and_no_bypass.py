"""Criterion: 'Original blocker regression' — real running /api/ works without
PostgreSQL and with no demo bypass. Runs against the LIVE server (localhost:8001),
no mocking. Confirms: public root/runtime/reference, /me and protected routes
reject unauthenticated access, /demo/login is gone, forged/legacy Demo bearer
headers never authenticate, and no sample/demo records are returned.
"""


def test_root_runtime_reference_public_memory_mode(client):
    root = client.get("/")
    assert root.status_code == 200, root.text
    body = root.json()
    assert body.get("status") == "ok"
    assert body.get("data_mode") == "memory"  # no PostgreSQL/DATABASE_URL dependency

    runtime = client.get("/runtime")
    assert runtime.status_code == 200, runtime.text
    rbody = runtime.json()
    assert rbody["mode"] == "memory"
    assert isinstance(rbody["persistent_accounts"], bool)
    assert isinstance(rbody["groq_configured"], bool)
    assert "notice" in rbody and "memory" in rbody["notice"].lower()

    ref = client.get("/reference")
    assert ref.status_code == 200, ref.text
    rb = ref.json()
    assert len(rb["districts"]) == 36
    assert len(rb["crops"]) == 20
    # Vocabulary only, not marketplace seed data: no listings/offers/users keys here.
    assert "listings" not in rb and "offers" not in rb


def test_me_requires_real_signin_401(client):
    r = client.get("/me")
    assert r.status_code == 401, r.text
    assert "not signed in" in r.json()["detail"].lower()


def test_protected_workspace_route_requires_signin(client):
    r = client.get("/listings")
    assert r.status_code == 401, r.text


def test_demo_login_route_removed(client):
    r = client.post("/demo/login")
    assert r.status_code == 404, r.text


def test_forged_demo_bearer_never_authenticates(client):
    r = client.get("/me", headers={"Authorization": "Demo forged.fake.token"})
    assert r.status_code == 401, r.text
    assert "role" not in r.json()

    r2 = client.get("/listings", headers={"Authorization": "Demo legacy-room-token"})
    assert r2.status_code == 401, r2.text


def test_bearer_with_junk_token_rejected_not_bypassed(client):
    r = client.get("/me", headers={"Authorization": "Bearer not-a-real-jwt"})
    # Either a 401 (bad/expired session) or a 503 (Clerk config unavailable for this
    # original-key instance) is an honest failure; a 200 would be a bypass bug.
    assert r.status_code in (401, 503), r.text
