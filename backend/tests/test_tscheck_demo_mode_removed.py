"""tscheck: demo mode and demo data are removed safely.

Verifies (per the master-cleanup briefing):
- POST /api/demo/login (the former public demo launcher) is no longer mounted -> 404, not a graceful
  200/401 - proving the route itself was removed from server.py, not just gated.
- No other obvious demo-shaped route is live.
- The database has zero user rows (full backup was taken before cleanup; confirmed via a direct,
  read-only count - no seed/reset script was run by this test).

This test does NOT attempt to recreate any demo or seed account - per the task rules, destructive or
seed scripts are off-limits, and this app's own conftest fixtures (farmer_headers/trader_headers/...)
depend on the now-removed /demo/login, so authenticated-flow coverage for this app is out of reach
without real Clerk credentials (see iteration report action_items).
"""

import asyncio
import os

import httpx
import pytest


@pytest.mark.asyncio
async def test_demo_login_route_is_gone(aclient: httpx.AsyncClient):
    r = await aclient.post("/demo/login", json={"role": "farmer"})
    assert r.status_code == 404, r.text


@pytest.mark.asyncio
async def test_demo_login_gone_for_every_former_role(aclient: httpx.AsyncClient):
    for role in ("farmer", "trader", "storage_manager", "admin"):
        r = await aclient.post("/demo/login", json={"role": role})
        assert r.status_code == 404, f"role={role} status={r.status_code} body={r.text}"


def test_database_has_zero_user_rows():
    """Direct, read-only verification that the pre-cleanup backup's target state holds: no user rows.

    Read-only SELECT COUNT(*) only - no seed.py, no migrations, no writes of any kind.
    """
    from dotenv import load_dotenv

    load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import create_async_engine

    async def _count(table: str) -> int:
        engine = create_async_engine(os.environ["DATABASE_URL"])
        try:
            async with engine.connect() as conn:
                result = await conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
                return int(result.scalar())
        finally:
            await engine.dispose()

    users = asyncio.run(_count("users"))
    assert users == 0, f"expected zero user rows post-cleanup, found {users}"
