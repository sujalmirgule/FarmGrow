"""Criterion: original Clerk access — now corrected; verify honest enabled state
and that protected routes still fail-closed without a real identity.

ORIGINAL_CLERK_PUBLISHABLE_KEY/ORIGINAL_CLERK_SECRET_KEY were corrected on
2026-12-07 03:59 UTC (read-only Clerk API returns 200, key types/structure match).
This test verifies /api/clerk/config now honestly reports enabled=true with a
real publishable key exposed (needed by the frontend widgets), while retaining
the negative/fail-closed cases: no admin promotion and no onboarding without a
real identity. Key/token values are never printed.
"""


def test_clerk_config_honestly_reports_enabled(client):
    r = client.get("/clerk/config")
    assert r.status_code == 200, r.text
    body = r.json()
    # With the corrected original key pair, the app must report Clerk as usable
    # and expose the publishable key the frontend widgets need (never the secret).
    assert body["enabled"] is True, f"expected enabled=true given corrected original keys, got {body}"
    assert isinstance(body["publishable_key"], str) and body["publishable_key"].startswith("pk_"), (
        "expected a real pk_ publishable key to be exposed now that config is enabled"
    )


def test_no_admin_promotion_without_real_identity(client):
    # Admin-only route must reject outright; no header combination grants admin.
    r = client.get("/admin/overview", headers={"Authorization": "Bearer fake-admin-token"})
    assert r.status_code in (401, 403, 503), r.text


def test_onboarding_cannot_be_reached_without_identity(client):
    r = client.post("/me/onboarding", json={
        "role": "farmer", "full_name": "TEST_Nobody", "phone": "9123456780", "district_id": 1,
    })
    assert r.status_code == 401, r.text
