"""Alembic migration chain resolution + non-destructive schema reconciliation.

Criterion 1: `alembic current`, `alembic heads`, and `alembic upgrade head` all complete
successfully, with DB version and repo head both at f49a3e9b8c42 (the previously-missing
revision chain b648cf18d7f2 -> c372e7a8b6d1 -> e893a0d4e5b7 -> f49a3e9b8c42 has been restored).

Criterion 2: the reconciliation is non-destructive - media_assets table and the
facility-location / GSTIN-verification extension columns introduced by that chain remain
present in PostgreSQL after `alembic upgrade head`, with no user/data deletion implied.
"""

import os
import subprocess

import asyncpg
import pytest
from dotenv import load_dotenv

load_dotenv("/app/backend/.env")

DB_URL = os.environ.get("DATABASE_URL", "").replace("postgresql+asyncpg", "postgresql")

EXPECTED_HEAD = "f49a3e9b8c42"


def _run_alembic(*args):
    return subprocess.run(
        ["python", "-m", "alembic", *args],
        cwd="/app/backend",
        capture_output=True,
        text=True,
        timeout=30,
    )


def test_alembic_current_heads_and_upgrade_all_resolve_to_expected_head():
    current = _run_alembic("current")
    heads = _run_alembic("heads")
    upgrade = _run_alembic("upgrade", "head")

    for label, result in (("current", current), ("heads", heads), ("upgrade head", upgrade)):
        combined = result.stdout + result.stderr
        assert result.returncode == 0 and "ERROR" not in combined, (
            f"`alembic {label}` failed:\n{combined[:600]}"
        )

    assert EXPECTED_HEAD in current.stdout, f"DB not stamped at {EXPECTED_HEAD}: {current.stdout!r}"
    assert EXPECTED_HEAD in heads.stdout, f"Repo head is not {EXPECTED_HEAD}: {heads.stdout!r}"


@pytest.mark.asyncio
async def test_schema_reconciliation_is_non_destructive():
    assert DB_URL, "DATABASE_URL not configured"
    conn = await asyncpg.connect(DB_URL)
    try:
        # media_assets table (b648cf18d7f2) must still exist and be queryable.
        tables = {
            r["table_name"]
            for r in await conn.fetch(
                "SELECT table_name FROM information_schema.tables WHERE table_schema='public'"
            )
        }
        assert "media_assets" in tables, "media_assets table missing after migration reconciliation"
        # no destructive reset: query must succeed (table not dropped/recreated empty-schema).
        await conn.fetchval("SELECT count(*) FROM media_assets")

        # GSTIN verification audit fields (c372e7a8b6d1) on trader_profiles.
        trader_cols = {
            r["column_name"]
            for r in await conn.fetch(
                "SELECT column_name FROM information_schema.columns WHERE table_name='trader_profiles'"
            )
        }
        for col in ("gstin", "verification_status", "verification_provider", "verified_at"):
            assert col in trader_cols, f"trader_profiles.{col} missing after migration reconciliation"

        # Exact facility location columns (f49a3e9b8c42) on storage_facilities.
        facility_cols = {
            r["column_name"]
            for r in await conn.fetch(
                "SELECT column_name FROM information_schema.columns WHERE table_name='storage_facilities'"
            )
        }
        for col in ("latitude", "longitude", "google_maps_url"):
            assert col in facility_cols, f"storage_facilities.{col} missing after migration reconciliation"

        # No destructive reset occurred: alembic_version still points at the restored head.
        version = await conn.fetchval("SELECT version_num FROM alembic_version")
        assert version == EXPECTED_HEAD
    finally:
        await conn.close()
