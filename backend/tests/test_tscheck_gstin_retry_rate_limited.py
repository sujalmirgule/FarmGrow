"""No-provider retry (POST /me/trader/gstin/retry) is safe and rate-limited.

A structurally valid GSTIN retried records `unable_to_verify` with provider=not_configured and a
timestamp, and returns a truthful message (never claims success). An immediate repeat retry
within one minute is rejected 429 without fabricating a new result. Uses an isolated tscheck-
trader fixture so the seeded demo trader is never touched.
"""
import asyncio

import httpx
import pytest

from ._gstin_fixtures import backdate_verification_check, create_tscheck_trader, delete_tscheck_trader
from .conftest import api_url

VALID_GSTIN = "27AAPFU0939F1ZV"


@pytest.fixture
def trader_with_valid_gstin():
    fx = asyncio.run(create_tscheck_trader("retry"))
    r = httpx.put(api_url("/me/trader/gstin"), json={"gstin": VALID_GSTIN}, headers=fx["headers"], timeout=30)
    assert r.status_code == 200, r.text
    # The PUT itself stamped verification_checked_at=now(); push it back so the first retry call
    # in each test is outside the 60s rate-limit window (exercising the real window boundary,
    # not a sleep()).
    asyncio.run(backdate_verification_check(fx["id"], 61))
    yield fx
    asyncio.run(delete_tscheck_trader(fx["id"]))


def test_retry_records_unable_to_verify_not_configured(trader_with_valid_gstin):
    headers = trader_with_valid_gstin["headers"]
    r = httpx.post(api_url("/me/trader/gstin/retry"), headers=headers, timeout=30)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["trader_verification"] == "unable_to_verify"
    assert body["trader_verification"] not in ("verified", "inactive")
    assert body["trader_verification_provider"] == "not_configured"
    assert body["trader_verification_checked_at"] is not None
    note = body["trader_verification_note"] or ""
    assert note, "expected a truthful disclosure message"
    assert "not" in note.lower() and "verified" in note.lower(), note


def test_immediate_retry_is_rate_limited_429(trader_with_valid_gstin):
    headers = trader_with_valid_gstin["headers"]
    first = httpx.post(api_url("/me/trader/gstin/retry"), headers=headers, timeout=30)
    assert first.status_code == 200, first.text

    second = httpx.post(api_url("/me/trader/gstin/retry"), headers=headers, timeout=30)
    assert second.status_code == 429, second.text
