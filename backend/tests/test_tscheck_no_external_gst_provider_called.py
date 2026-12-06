"""No external GST lookup is simulated.

The no-provider retry endpoint never contacts a GST provider: no provider credential is
configured in this environment, the response always carries the `not_configured` provider
marker (never a provider name), and the call completes fast enough to rule out a real network
round-trip to an external registry. Isolated tscheck- trader fixture.
"""
import asyncio
import os
import time

import httpx
import pytest

from ._gstin_fixtures import backdate_verification_check, create_tscheck_trader, delete_tscheck_trader
from .conftest import api_url

VALID_GSTIN = "27AAPFU0939F1ZV"


@pytest.fixture
def trader_with_valid_gstin():
    fx = asyncio.run(create_tscheck_trader("noprovider"))
    r = httpx.put(api_url("/me/trader/gstin"), json={"gstin": VALID_GSTIN}, headers=fx["headers"], timeout=30)
    assert r.status_code == 200, r.text
    asyncio.run(backdate_verification_check(fx["id"], 61))
    yield fx
    asyncio.run(delete_tscheck_trader(fx["id"]))


def test_no_gst_provider_credential_configured():
    # Provider-neutral boundary: this environment carries no GSP/ASP credential at all.
    assert not any(k for k in os.environ if "GST" in k.upper() and "PROVIDER" in k.upper())
    assert "GSTIN_PROVIDER_API_KEY" not in os.environ
    assert "GSP_API_KEY" not in os.environ


def test_retry_response_shows_not_configured_boundary_without_network_delay(trader_with_valid_gstin):
    start = time.monotonic()
    r = httpx.post(api_url("/me/trader/gstin/retry"), headers=trader_with_valid_gstin["headers"], timeout=30)
    elapsed = time.monotonic() - start

    assert r.status_code == 200, r.text
    body = r.json()
    assert body["trader_verification_provider"] == "not_configured"
    assert body["trader_verification"] == "unable_to_verify"
    # No real GST registry round-trip happened: a local DB write completes well under a second.
    assert elapsed < 2.0, f"retry took {elapsed:.2f}s, suspiciously slow for a no-network local check"
