"""Original identity mapping and admin allowlist - isolated verification only.

MOCKED IDENTITY-PROVIDER TESTS. These do NOT prove the real Clerk integration works
(the original ORIGINAL_CLERK_PUBLISHABLE_KEY/SECRET_KEY pair is known-invalid and the
owner's actual account is never touched here). Instead they call the real
`lib.workspace_store.context` dependency function directly, in-process, with:
  - `store.require_user` monkeypatched to return a fixed Clerk `user_id` (no real session
    token/JWT verification is exercised - that is covered elsewhere by clerk_auth tests).
  - The Clerk Backend API network call (`httpx.AsyncClient.get` to
    `https://api.clerk.com/v1/users/{id}`) monkeypatched to return a scripted response.

This proves the actual identity-mapping/admin-allowlist LOGIC that ships in the running
app (STATE user creation, ADMIN_EMAIL casefold matching, verified-primary-email
requirement, fail-closed on Clerk API failure) - not a parallel/fake auth system.
"""
import asyncio
import importlib
import os
from pathlib import Path

import pytest
from starlette.requests import Request

store = importlib.import_module("lib.workspace_store")


def _load_admin_email() -> str:
    """ADMIN_EMAIL from the real process env, falling back to backend/.env (dotenv is
    not auto-loaded in the pytest process, but it IS loaded by the running server)."""
    if os.environ.get("ADMIN_EMAIL"):
        return os.environ["ADMIN_EMAIL"]
    env_path = Path(__file__).resolve().parents[1] / ".env"
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            line = line.strip()
            if line.startswith("ADMIN_EMAIL="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


ADMIN_EMAIL_ENV = _load_admin_email()


def _request(path="/api/me"):
    return Request({"type": "http", "path": path, "headers": [], "method": "GET", "query_string": b""})


class _FakeResp:
    def __init__(self, status_code, body):
        self.status_code = status_code
        self._body = body

    def json(self):
        return self._body


def _clerk_info(email, verified=True, primary=True, first="TEST_First", last="Last"):
    addr = {
        "id": "em_1",
        "email_address": email,
        "verification": {"status": "verified" if verified else "unverified"},
    }
    return {
        "email_addresses": [addr],
        "primary_email_address_id": "em_1" if primary else "em_other",
        "first_name": first,
        "last_name": last,
    }


def _run_context(monkeypatch, ident, clerk_status, clerk_body, path="/api/me"):
    monkeypatch.setattr(store, "require_user", lambda request: {"user_id": ident})

    async def fake_get(self, url, headers=None):
        return _FakeResp(clerk_status, clerk_body)

    monkeypatch.setattr(store.httpx.AsyncClient, "get", fake_get)
    return asyncio.run(store.context(_request(path)))


@pytest.fixture(autouse=True)
def _cleanup_identity_fixtures():
    created = []
    yield created
    for ident in created:
        store.STATE["users"].pop(ident, None)


def test_verified_configured_admin_email_becomes_admin(monkeypatch, _cleanup_identity_fixtures):
    assert ADMIN_EMAIL_ENV, "ADMIN_EMAIL must be configured for this test to be meaningful"
    # context() reads os.environ directly in THIS process when called in-process below;
    # make sure it matches what the running server is actually configured with.
    monkeypatch.setenv("ADMIN_EMAIL", ADMIN_EMAIL_ENV)
    admin_email = ADMIN_EMAIL_ENV.split(",")[0].strip()
    ident = f"tscheck-identity-admin-{store.uid()}"
    _cleanup_identity_fixtures.append(ident)

    r, u = _run_context(monkeypatch, ident, 200, _clerk_info(admin_email))

    assert u["role"] == "admin", f"configured verified admin email did not map to admin role: {u}"
    assert u["onboarded"] is True
    assert u["email"] == admin_email
    assert r["users"][ident]["role"] == "admin"


def test_verified_non_admin_email_does_not_become_admin(monkeypatch, _cleanup_identity_fixtures):
    ident = f"tscheck-identity-plain-{store.uid()}"
    _cleanup_identity_fixtures.append(ident)
    email = f"TEST_plain_{ident[-8:]}@example.test"

    r, u = _run_context(monkeypatch, ident, 200, _clerk_info(email))

    assert u["role"] is None, f"non-admin verified email unexpectedly granted a role: {u}"
    assert u["onboarded"] is False


def test_unverified_primary_email_rejected(monkeypatch, _cleanup_identity_fixtures):
    ident = f"tscheck-identity-unverified-{store.uid()}"
    _cleanup_identity_fixtures.append(ident)
    email = f"TEST_unverified_{ident[-8:]}@example.test"

    with pytest.raises(Exception) as exc_info:
        _run_context(monkeypatch, ident, 200, _clerk_info(email, verified=False))

    status = getattr(exc_info.value, "status_code", None)
    assert status == 403, f"expected 403 for unverified primary email, got {exc_info.value!r}"
    assert ident not in store.STATE["users"], "unverified identity must not be materialized as a user"


def test_clerk_backend_api_failure_fails_closed(monkeypatch, _cleanup_identity_fixtures):
    ident = f"tscheck-identity-clerkdown-{store.uid()}"
    _cleanup_identity_fixtures.append(ident)

    with pytest.raises(Exception) as exc_info:
        _run_context(monkeypatch, ident, 401, {"errors": [{"message": "unauthorized"}]})

    status = getattr(exc_info.value, "status_code", None)
    assert status == 503, f"expected 503 fail-closed on Clerk API failure, got {exc_info.value!r}"
    assert ident not in store.STATE["users"], "a failed Clerk verification must not create a user record"


def test_body_role_admin_tampering_rejected_on_onboarding(isolated_workspace):
    """A plain authenticated (mocked-identity) user cannot self-grant 'admin' via the
    onboarding request body - the onboarding schema's role Literal excludes 'admin'."""
    import httpx as _httpx

    user = isolated_workspace.make_user("farmer", onboarded=False)

    async def _call():
        async with isolated_workspace.client(user) as c:
            return await c.post(
                "/me/onboarding",
                json={
                    "role": "admin",
                    "full_name": "TEST_Tamper User",
                    "phone": "9000000002",
                    "district_id": 1,
                    "language": "en",
                    "details": {},
                },
            )

    resp = asyncio.run(_call())
    assert resp.status_code == 422, f"expected 422 rejecting role=admin in onboarding body, got {resp.status_code}: {resp.text[:200]}"
    assert user["id"] not in isolated_workspace.STATE["users"] or isolated_workspace.STATE["users"][user["id"]]["role"] != "admin"


def test_non_admin_cannot_grant_admin_via_set_role_endpoint(isolated_workspace):
    """Even an admin actor cannot use PATCH /admin/users/{id}/role to grant admin -
    admin is allowlist-only (ADMIN_EMAIL), never settable through the API."""
    admin_actor = isolated_workspace.make_user("admin", onboarded=True)
    target = isolated_workspace.make_user("farmer", onboarded=True)

    async def _call():
        async with isolated_workspace.client(admin_actor) as c:
            return await c.patch(f"/admin/users/{target['id']}/role", json={"role": "admin"})

    resp = asyncio.run(_call())
    assert resp.status_code == 403, f"expected 403 rejecting admin grant via API, got {resp.status_code}: {resp.text[:200]}"
    assert isolated_workspace.STATE["users"][target["id"]]["role"] != "admin"
