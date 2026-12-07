"""Existing operational gates remain safe under the GSTIN verification boundary.

A non-verified (pending) trader cannot post buyer requirements or send offers, while the
manually-verified legacy demo trader (demo_trader_1) retains the ability to post requirements.
The tscheck- fixture trader is isolated; the legacy trader is only read from / posted as (a new
child row), never edited.
"""
import asyncio

import httpx
import pytest

from ._gstin_fixtures import create_tscheck_trader, delete_tscheck_trader
from .conftest import api_url


def demo_login(role: str) -> str:
    r = httpx.post(api_url("/demo/login"), json={"role": role}, timeout=30)
    assert r.status_code == 200, r.text
    return r.json()["token"]


@pytest.fixture
def pending_trader():
    fx = asyncio.run(create_tscheck_trader("gate"))
    yield fx
    asyncio.run(delete_tscheck_trader(fx["id"]))


def test_pending_trader_cannot_post_requirement(pending_trader):
    ref = httpx.get(api_url("/reference"), headers=pending_trader["headers"], timeout=30)
    assert ref.status_code == 200, ref.text
    ref_body = ref.json()
    assert ref_body["crops"] and ref_body["districts"], "expected seeded reference data"
    crop_id, district_id = ref_body["crops"][0]["id"], ref_body["districts"][0]["id"]

    payload = {
        "crop_id": crop_id, "grade": "A", "required_qty_kg": 100, "target_price_per_qtl": 1000,
        "delivery_district_id": district_id, "delivery_from": "2027-01-01", "delivery_to": "2027-01-15",
    }
    r2 = httpx.post(api_url("/requirements"), json=payload, headers=pending_trader["headers"], timeout=30)
    assert r2.status_code == 403, r2.text


def test_legacy_verified_demo_trader_can_still_post_requirement():
    trader_token = demo_login("trader")  # resolves to the seeded, manually-verified demo_trader_1
    headers = {"Authorization": f"Demo {trader_token}"}

    ref = httpx.get(api_url("/reference"), headers=headers, timeout=30)
    assert ref.status_code == 200, ref.text
    ref_body = ref.json()
    crop_id, district_id = ref_body["crops"][0]["id"], ref_body["districts"][0]["id"]

    payload = {
        "crop_id": crop_id, "grade": "A", "required_qty_kg": 100, "target_price_per_qtl": 1000,
        "delivery_district_id": district_id, "delivery_from": "2027-01-01", "delivery_to": "2027-01-15",
        "notes": "tscheck-gate-legacy",
    }
    r = httpx.post(api_url("/requirements"), json=payload, headers=headers, timeout=30)
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "open"
