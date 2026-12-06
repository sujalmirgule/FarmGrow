"""Role isolation: storage manager (farmer-only / manager-only routes) is rejected across roles."""
import httpx

from .conftest import api_url


def demo_login(role: str) -> str:
    r = httpx.post(api_url("/demo/login"), json={"role": role}, timeout=30)
    assert r.status_code == 200, r.text
    return r.json()["token"]


def auth(token: str) -> dict:
    return {"Authorization": f"Demo {token}"}


def test_farmer_cannot_access_manager_bookings():
    farmer_token = demo_login("farmer")
    r = httpx.get(api_url("/manager/bookings"), headers=auth(farmer_token), timeout=30)
    assert r.status_code == 403, r.text


def test_trader_cannot_access_manager_bookings():
    trader_token = demo_login("trader")
    r = httpx.get(api_url("/manager/bookings"), headers=auth(trader_token), timeout=30)
    assert r.status_code == 403, r.text


def test_manager_can_access_manager_bookings():
    manager_token = demo_login("storage_manager")
    r = httpx.get(api_url("/manager/bookings"), headers=auth(manager_token), timeout=30)
    assert r.status_code == 200, r.text


def test_no_token_rejected():
    r = httpx.get(api_url("/manager/bookings"), timeout=30)
    assert r.status_code in (401, 403), r.text
