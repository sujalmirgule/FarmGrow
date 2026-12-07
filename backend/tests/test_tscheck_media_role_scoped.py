"""Media operations are role-scoped: a farmer cannot request a facility signature, a manager
cannot request a harvest/listing signature, and an unauthenticated caller is rejected outright."""

import uuid

import httpx
import pytest

from tests.conftest import api_url


@pytest.fixture
def farmer_listing(farmer_headers):
    body = {
        "crop_id": 1, "variety": f"tscheck-rolescope-{uuid.uuid4().hex[:6]}", "grade": "A",
        "total_qty_kg": 300, "asking_price_per_qtl": 1400, "negotiable": True,
        "available_from": "2026-12-20", "available_to": "2027-01-10",
        "district_id": 1, "pickup_location": "tscheck farm gate",
    }
    with httpx.Client(base_url=api_url(), timeout=30.0, headers=farmer_headers) as c:
        r = c.post("/listings", json=body)
        assert r.status_code == 200, r.text
        return r.json()


@pytest.fixture
def manager_facility(manager_headers):
    body = {
        "name": f"TSCHECK Media Role Facility {uuid.uuid4().hex[:6]}", "address": "tscheck address, MH",
        "district_id": 1, "facility_type": "cold", "rate_per_tonne_month": 900, "min_duration_days": 15,
        "chambers": [{"name": "tscheck-chamber", "capacity_kg": 10000}],
    }
    with httpx.Client(base_url=api_url(), timeout=30.0, headers=manager_headers) as c:
        r = c.post("/manager/facilities", json=body)
        assert r.status_code == 200, r.text
        return r.json()


def test_farmer_cannot_sign_facility_upload(farmer_headers, manager_facility):
    with httpx.Client(base_url=api_url(), timeout=30.0, headers=farmer_headers) as c:
        r = c.post("/media/upload-signature", json={"entity_type": "facility", "entity_id": manager_facility["id"]})
        assert r.status_code == 403, r.text


def test_manager_cannot_sign_harvest_upload(manager_headers, farmer_listing):
    with httpx.Client(base_url=api_url(), timeout=30.0, headers=manager_headers) as c:
        r = c.post("/media/upload-signature", json={"entity_type": "listing", "entity_id": farmer_listing["id"]})
        assert r.status_code == 403, r.text

        r = c.post("/media/upload-signature", json={"entity_type": "declaration", "entity_id": farmer_listing["id"]})
        assert r.status_code == 403, r.text


def test_unauthenticated_signature_request_rejected(farmer_listing):
    with httpx.Client(base_url=api_url(), timeout=30.0) as c:
        r = c.post("/media/upload-signature", json={"entity_type": "listing", "entity_id": farmer_listing["id"]})
        assert r.status_code == 401, r.text
