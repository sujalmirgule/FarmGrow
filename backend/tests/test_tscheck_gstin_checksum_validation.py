"""GSTIN format/checksum validation is deterministic via the live PUT /me/trader/gstin endpoint.

A known-valid GSTIN checksum passes and lands the trader in `pending` (never auto-verified); a
malformed GSTIN and a structurally-correct-but-wrong-checksum GSTIN both land in `invalid`.
Uses an isolated tscheck- trader fixture (own Postgres row) so the seeded legacy demo trader is
never touched.
"""
import asyncio

import httpx
import pytest

from ._gstin_fixtures import create_tscheck_trader, delete_tscheck_trader
from .conftest import api_url

VALID_GSTIN = "27AAPFU0939F1ZV"          # known-valid structure + checksum
WRONG_CHECKSUM_GSTIN = "27AAPFU0939F1ZA"  # right shape, wrong check digit
MALFORMED_GSTIN = "ABCDE12345FGHIJ"  # 15 chars (passes min-length), wrong structure entirely


@pytest.fixture
def trader():
    fx = asyncio.run(create_tscheck_trader("checksum"))
    yield fx
    asyncio.run(delete_tscheck_trader(fx["id"]))


def test_valid_checksum_is_pending_never_verified(trader):
    r = httpx.put(api_url("/me/trader/gstin"), json={"gstin": VALID_GSTIN}, headers=trader["headers"], timeout=30)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["trader_gstin_format_valid"] is True
    assert body["trader_verification"] == "pending"
    assert body["trader_verification"] not in ("verified", "inactive")
    assert body["trader_verification_provider"] in ("format_checksum", None)


def test_malformed_gstin_is_invalid(trader):
    r = httpx.put(api_url("/me/trader/gstin"), json={"gstin": MALFORMED_GSTIN}, headers=trader["headers"], timeout=30)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["trader_gstin_format_valid"] is False
    assert body["trader_verification"] == "invalid"


def test_wrong_checksum_gstin_is_invalid(trader):
    r = httpx.put(api_url("/me/trader/gstin"), json={"gstin": WRONG_CHECKSUM_GSTIN}, headers=trader["headers"], timeout=30)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["trader_gstin_format_valid"] is False
    assert body["trader_verification"] == "invalid"
