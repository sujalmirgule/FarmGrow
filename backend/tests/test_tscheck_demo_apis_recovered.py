"""Recovered database-backed demo APIs are operational.

A fresh demo login must succeed and the returned demo session must be able to load the
seeded listings, buyer requirements and storage facilities; the same resources must reject
an unauthenticated request. This guards against the previously-reported startup failure
(missing greenlet dependency / unseeded Postgres)."""

import os

import httpx

BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:8001")
API_URL = f"{BACKEND_URL}/api"


def test_demo_login_and_seeded_resources_load_for_each_role(client):
    # Farmer: fresh demo login -> listings/mine
    r = client.post("/demo/login", json={"role": "farmer"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["role"] == "farmer"
    token = body["token"]

    r = client.get("/listings/mine", headers={"Authorization": f"Demo {token}"})
    assert r.status_code == 200, r.text
    listings = r.json()
    assert isinstance(listings, list) and len(listings) >= 1, "expected seeded demo listings"

    # Trader: fresh demo login -> requirements/mine
    r = client.post("/demo/login", json={"role": "trader"})
    assert r.status_code == 200, r.text
    trader_token = r.json()["token"]

    r = client.get("/requirements/mine", headers={"Authorization": f"Demo {trader_token}"})
    assert r.status_code == 200, r.text
    requirements = r.json()
    assert isinstance(requirements, list) and len(requirements) >= 1, "expected seeded demo requirements"

    # Storage manager: fresh demo login -> manager/facilities
    r = client.post("/demo/login", json={"role": "storage_manager"})
    assert r.status_code == 200, r.text
    manager_token = r.json()["token"]

    r = client.get("/manager/facilities", headers={"Authorization": f"Demo {manager_token}"})
    assert r.status_code == 200, r.text
    facilities = r.json()
    assert isinstance(facilities, list) and len(facilities) >= 1, "expected seeded demo facilities"


def test_protected_demo_resource_rejects_unauthenticated_request():
    with httpx.Client(base_url=API_URL, timeout=30.0) as c:
        r = c.get("/listings/mine")
        assert r.status_code == 401, r.text

        r = c.get("/requirements/mine")
        assert r.status_code == 401, r.text

        r = c.get("/manager/facilities")
        assert r.status_code == 401, r.text
