"""GST verification endpoints enforce authentication and role boundaries.

Unauthenticated GSTIN update/retry requests are rejected (401); a farmer and a storage-manager
demo session (seeded, read-only here) cannot update or retry a trader's GSTIN (403); a trader can
only affect their own profile (authz has no uid param, ownership comes entirely from the session).
"""
import asyncio

import httpx
import pytest

from ._gstin_fixtures import create_tscheck_trader, delete_tscheck_trader
from .conftest import api_url

VALID_GSTIN = "27AAPFU0939F1ZV"


def demo_login(role: str) -> str:
    r = httpx.post(api_url("/demo/login"), json={"role": role}, timeout=30)
    assert r.status_code == 200, r.text
    return r.json()["token"]


@pytest.fixture
def trader():
    fx = asyncio.run(create_tscheck_trader("authz"))
    yield fx
    asyncio.run(delete_tscheck_trader(fx["id"]))


def test_unauthenticated_update_and_retry_rejected():
    r = httpx.put(api_url("/me/trader/gstin"), json={"gstin": VALID_GSTIN}, timeout=30)
    assert r.status_code == 401, r.text

    r2 = httpx.post(api_url("/me/trader/gstin/retry"), timeout=30)
    assert r2.status_code == 401, r2.text


def test_farmer_cannot_update_or_retry_trader_gstin():
    farmer_token = demo_login("farmer")
    headers = {"Authorization": f"Demo {farmer_token}"}

    r = httpx.put(api_url("/me/trader/gstin"), json={"gstin": VALID_GSTIN}, headers=headers, timeout=30)
    assert r.status_code == 403, r.text

    r2 = httpx.post(api_url("/me/trader/gstin/retry"), headers=headers, timeout=30)
    assert r2.status_code == 403, r2.text


def test_storage_manager_cannot_update_or_retry_trader_gstin():
    manager_token = demo_login("storage_manager")
    headers = {"Authorization": f"Demo {manager_token}"}

    r = httpx.put(api_url("/me/trader/gstin"), json={"gstin": VALID_GSTIN}, headers=headers, timeout=30)
    assert r.status_code == 403, r.text

    r2 = httpx.post(api_url("/me/trader/gstin/retry"), headers=headers, timeout=30)
    assert r2.status_code == 403, r2.text


def test_trader_can_update_own_profile(trader):
    r = httpx.put(api_url("/me/trader/gstin"), json={"gstin": VALID_GSTIN}, headers=trader["headers"], timeout=30)
    assert r.status_code == 200, r.text
    assert r.json()["trader_gstin"] == VALID_GSTIN
