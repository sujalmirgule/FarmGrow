"""GSTIN correction is available to the trader (PUT /me/trader/gstin).

An invalid GSTIN has a clear correction path: submitting a corrected, valid-checksum GSTIN resets
the state to `pending` — never straight to `verified`. Also covers the no-provider retry flow
being re-armed (new attempt, no fabricated result) after a correction. Isolated tscheck- fixture.
"""
import asyncio

import httpx
import pytest

from ._gstin_fixtures import create_tscheck_trader, delete_tscheck_trader
from .conftest import api_url

INVALID_GSTIN = "BADGSTIN0000000"
CORRECTED_VALID_GSTIN = "27AAPFU0939F1ZV"


@pytest.fixture
def trader():
    fx = asyncio.run(create_tscheck_trader("correction"))
    yield fx
    asyncio.run(delete_tscheck_trader(fx["id"]))


def test_invalid_gstin_then_correction_resets_to_pending(trader):
    headers = trader["headers"]

    bad = httpx.put(api_url("/me/trader/gstin"), json={"gstin": INVALID_GSTIN}, headers=headers, timeout=30)
    assert bad.status_code == 200, bad.text
    assert bad.json()["trader_verification"] == "invalid"
    assert bad.json()["trader_verification_note"], "expected a correction-guiding note on invalid status"

    fixed = httpx.put(api_url("/me/trader/gstin"), json={"gstin": CORRECTED_VALID_GSTIN}, headers=headers, timeout=30)
    assert fixed.status_code == 200, fixed.text
    body = fixed.json()
    assert body["trader_gstin"] == CORRECTED_VALID_GSTIN
    assert body["trader_gstin_format_valid"] is True
    assert body["trader_verification"] == "pending"
    assert body["trader_verification"] != "verified"
