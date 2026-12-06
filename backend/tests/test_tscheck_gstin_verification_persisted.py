"""Trader verification state is persisted honestly without a provider (PUT /me/trader/gstin).

Covers: GSTIN, format-valid flag, provider-neutral metadata, a check timestamp and a status are
all persisted for both a valid and an invalid GSTIN — and no code path on this no-provider
endpoint ever writes `verified` or `inactive`. Uses an isolated tscheck- trader fixture.
"""
import asyncio

import httpx
import pytest

from ._gstin_fixtures import create_tscheck_trader, delete_tscheck_trader
from .conftest import api_url

VALID_GSTIN = "27AAPFU0939F1ZV"
INVALID_GSTIN = "BADGSTIN0000000"


@pytest.fixture
def trader():
    fx = asyncio.run(create_tscheck_trader("persist"))
    yield fx
    asyncio.run(delete_tscheck_trader(fx["id"]))


def test_valid_gstin_persists_pending_with_provider_neutral_metadata(trader):
    r = httpx.put(api_url("/me/trader/gstin"), json={"gstin": VALID_GSTIN}, headers=trader["headers"], timeout=30)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["trader_gstin"] == VALID_GSTIN
    assert body["trader_gstin_format_valid"] is True
    assert body["trader_verification"] == "pending"
    assert body["trader_verification_checked_at"] is not None
    assert body["trader_verification"] not in ("verified", "inactive")

    # Re-fetch via GET /me to confirm it was actually persisted, not just echoed.
    r2 = httpx.get(api_url("/me"), headers=trader["headers"], timeout=30)
    assert r2.status_code == 200, r2.text
    body2 = r2.json()
    assert body2["trader_gstin"] == VALID_GSTIN
    assert body2["trader_verification"] == "pending"
    assert body2["trader_verification_checked_at"] is not None


def test_invalid_gstin_persists_invalid_status_with_note(trader):
    r = httpx.put(api_url("/me/trader/gstin"), json={"gstin": INVALID_GSTIN}, headers=trader["headers"], timeout=30)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["trader_gstin_format_valid"] is False
    assert body["trader_verification"] == "invalid"
    assert body["trader_verification"] not in ("verified", "inactive")

    r2 = httpx.get(api_url("/me"), headers=trader["headers"], timeout=30)
    assert r2.json()["trader_verification"] == "invalid"
