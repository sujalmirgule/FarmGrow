"""Backend health, PostgreSQL reachability, and Alembic migration state.

Criterion: `/api/` returns the expected health response, PostgreSQL is reachable (implied by
a DB-backed read endpoint succeeding), and Alembic has the current applied migration.
"""

import subprocess

from tests.conftest import BACKEND_URL
import httpx


def test_api_root_health():
    with httpx.Client(base_url=BACKEND_URL, timeout=30.0) as c:
        r = c.get("/api/")
    assert r.status_code == 200
    body = r.json()
    assert body.get("status") == "ok"
    assert "FarmGrow" in body.get("message", "")


def test_postgres_reachable_via_db_backed_endpoint(client):
    # /api/prices is a real DB read (market_prices table) - a 200 here proves Postgres
    # is reachable and queryable through the running app, not just that uvicorn is up.
    r = client.get("/prices")
    assert r.status_code == 200, f"DB-backed endpoint failed: {r.status_code} {r.text[:200]}"
    assert isinstance(r.json(), list)


def test_alembic_current_matches_head():
    result = subprocess.run(
        ["python", "-m", "alembic", "current"],
        cwd="/app/backend",
        capture_output=True,
        text=True,
        timeout=30,
    )
    heads = subprocess.run(
        ["python", "-m", "alembic", "heads"],
        cwd="/app/backend",
        capture_output=True,
        text=True,
        timeout=30,
    )
    combined = result.stdout + result.stderr
    assert "ERROR" not in combined, (
        f"`alembic current` could not resolve the applied revision against migration history "
        f"(DB alembic_version is stale/out of sync with backend/alembic/versions):\n{combined[:600]}"
    )
    head_rev = heads.stdout.strip().split()[0] if heads.stdout.strip() else ""
    assert head_rev and head_rev in combined, (
        f"DB is not stamped at the migration head. current={combined!r} head={heads.stdout!r}"
    )
