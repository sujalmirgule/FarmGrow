"""Removed demo route and forged legacy Demo-token header stay blocked.

Criterion: `/api/demo/login` is 404 and forged/malformed old `Authorization: Demo`
values receive generic unauthenticated handling, never a demo-specific response or session.
"""


def test_demo_login_route_removed(client):
    r = client.post("/demo/login", json={"role": "farmer"})
    assert r.status_code == 404, f"expected 404, got {r.status_code}: {r.text[:200]}"


def test_forged_demo_header_rejected_generically(client):
    # A forged/malformed legacy "Authorization: Demo <token>" value must not unlock a
    # demo-specific response or any session - it should be handled like any other
    # unauthenticated/invalid-auth request (401/403/404), never a 2xx user payload.
    r = client.get("/me", headers={"Authorization": "Demo forged.fake.token"})
    assert r.status_code in (401, 403, 404), f"expected rejection, got {r.status_code}: {r.text[:200]}"
    body_lower = r.text.lower()
    assert "farmer" not in body_lower and "trader" not in body_lower and "storage_manager" not in body_lower


def test_malformed_demo_header_on_protected_route_rejected(client):
    r = client.get("/notifications", headers={"Authorization": "Demo not-even-a-jwt"})
    assert r.status_code in (401, 403, 404), f"expected rejection, got {r.status_code}: {r.text[:200]}"
