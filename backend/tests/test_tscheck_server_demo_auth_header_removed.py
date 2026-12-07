"""tscheck: no server-side demo authentication path remains (retest of iteration_9 finding).

iteration_9 proved lib/authz.py current_member() still special-cased an `Authorization: Demo <jwt>`
header, minted via a leftover demo_token()/DEMO_SECRET helper derivable from WEBHOOK_CRON_SECRET in
backend/.env, and accepted a locally-forged token's signature (only failing at a DB lookup for an
is_demo user that happened not to exist). The exact fix removed DEMO_SECRET/demo_token and the
`Authorization: Demo` branch from backend/lib/authz.py.

This file reproduces the exact iteration_9 repro (forged JWT + malformed `Authorization: Demo ...`)
and asserts both now fall through to the ORDINARY Clerk bearer-auth failure path: no demo-specific
error body, same generic "Not signed in" / invalid-session message a plain garbage bearer gets.
"""

import os

import httpx
import jwt
import pytest


def _forge_demo_token(user_id: str = "00000000-0000-0000-0000-000000000000") -> str:
    from datetime import datetime, timedelta, timezone

    from dotenv import load_dotenv

    load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
    secret = os.environ["WEBHOOK_CRON_SECRET"] + ":demo"
    return jwt.encode(
        {"sub": user_id, "demo": True, "exp": datetime.now(timezone.utc) + timedelta(hours=12)},
        secret,
        algorithm="HS256",
    )


@pytest.mark.asyncio
async def test_malformed_demo_header_follows_generic_bearer_failure_path(aclient: httpx.AsyncClient):
    """A junk `Demo ` header must now get the SAME generic failure as a junk `Bearer` header -
    proving there is no more demo-specific branch parsing the `Demo ` scheme at all."""
    demo_resp = await aclient.get("/me", headers={"Authorization": "Demo not-a-real-jwt"})
    bearer_resp = await aclient.get("/me", headers={"Authorization": "Bearer not-a-real-jwt"})
    assert demo_resp.status_code == 401, demo_resp.text
    assert bearer_resp.status_code == 401, bearer_resp.text
    # `Demo ...` doesn't match the `bearer ` prefix clerk_auth.require_user checks for, so it is
    # treated as "no token" -> same generic "Not signed in" body as having no Authorization header
    # at all - never a demo-specific error string like "Demo session expired/invalid".
    assert demo_resp.json()["detail"] == "Not signed in", demo_resp.text
    assert "demo" not in demo_resp.text.lower(), demo_resp.text


@pytest.mark.asyncio
async def test_locally_forged_demo_token_gets_no_special_handling(aclient: httpx.AsyncClient):
    """A token forged with the old derivable DEMO_SECRET (WEBHOOK_CRON_SECRET + ':demo') must not be
    decoded by any demo-specific jwt.decode() call. Since it's sent under the `Demo ` scheme (not
    `Bearer `), require_user never even attempts to verify it as a Clerk session - it's just treated
    as an absent token, proving no code path still verifies a self-signed `Demo` JWT's signature."""
    token = _forge_demo_token()
    r = await aclient.get("/me", headers={"Authorization": f"Demo {token}"})
    assert r.status_code == 401, r.text
    assert r.json()["detail"] == "Not signed in", (
        "expected the forged Demo-scheme token to get zero special handling (generic 'Not signed "
        "in', same as no Authorization header), got: " + r.text
    )
    assert "demo" not in r.text.lower(), r.text


@pytest.mark.asyncio
async def test_forged_token_also_rejected_when_sent_as_bearer(aclient: httpx.AsyncClient):
    """Even presented as `Bearer <forged-jwt>` (HS256, our own secret) it must fail Clerk's RS256/JWKS
    signature verification - proving the forged token has no path to acceptance under any scheme."""
    token = _forge_demo_token()
    r = await aclient.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401, r.text
    assert r.json()["detail"] == "Invalid or expired session", r.text
