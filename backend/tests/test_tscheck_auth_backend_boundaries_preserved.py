"""Auth and backend boundaries remain preserved after the landing/style restoration.

Criterion: API health is 200 and Clerk auth config is enabled (publishable key configured,
not a placeholder/disabled state) - part of the "auth and backend boundaries remain preserved"
acceptance item. Demo-route/forged-Demo-header rejection is covered by
test_tscheck_demo_route_and_token_blocked.py.
"""
import os
from pathlib import Path


def _load_backend_env() -> dict:
    """Read backend/.env directly (dotenv is not auto-loaded in the pytest process)."""
    env_path = Path(__file__).resolve().parents[1] / ".env"
    values = {}
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            values[k.strip()] = v.strip().strip('"').strip("'")
    return values


def test_api_health_is_200(client):
    r = client.get("/")
    assert r.status_code == 200, f"expected 200, got {r.status_code}: {r.text[:200]}"
    body = r.json()
    assert body.get("status") == "ok", f"unexpected health body: {body}"


def test_clerk_publishable_key_configured_and_enabled():
    # Original Clerk keys are supplied as process env vars (ORIGINAL_CLERK_*),
    # not committed to backend/.env — see clerk_auth.py. Never print the values.
    key = os.environ.get("ORIGINAL_CLERK_PUBLISHABLE_KEY") or os.environ.get("CLERK_PUBLISHABLE_KEY", "")
    secret = os.environ.get("ORIGINAL_CLERK_SECRET_KEY") or os.environ.get("CLERK_SECRET_KEY", "")
    assert key.startswith("pk_"), "Clerk publishable key missing/invalid (prefix check only)"
    assert secret.startswith("sk_"), "Clerk secret key missing/invalid (prefix check only)"
