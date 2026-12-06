"""Verified Indian-extension maturity estimates are deterministic and honest.

The seeded Onion/Bhima Super reference must return a stable planning window, cited source
and reviewed date on repeated calls with the same input; an unsupported crop/variety
combination must return a clear unavailable result rather than an invented date."""

import httpx

from tests.conftest import api_url


def test_seeded_onion_bhima_super_estimate_is_deterministic_and_cited(farmer_headers):
    params = {"crop_id": 1, "sowing_date": "2026-06-01", "variety": "Bhima Super"}
    with httpx.Client(base_url=api_url(), timeout=30.0, headers=farmer_headers) as c:
        r1 = c.get("/harvest/maturity-estimate", params=params)
        r2 = c.get("/harvest/maturity-estimate", params=params)
    assert r1.status_code == 200, r1.text
    assert r2.status_code == 200, r2.text
    b1, b2 = r1.json(), r2.json()
    assert b1 == b2, "same inputs produced different estimates -- not deterministic"
    assert b1["available"] is True
    assert b1["estimated_from"] and b1["estimated_to"]
    assert b1["estimated_from"] < b1["estimated_to"]
    assert b1["source_name"], "estimate is missing a cited source"
    assert b1["source_citation"]
    assert b1["last_reviewed_at"], "estimate is missing a reviewed date"
    assert b1["reliability"] == "verified_indian_extension"


def test_seeded_potato_kufri_chipsona3_storage_guidance_is_verified_and_cited():
    """Potato/Kufri Chipsona-3's verified reference carries storage (not sowing-to-maturity) data;
    the public crop-guidance endpoint must surface it as verified with its citation, honestly, without
    the maturity-estimate endpoint inventing a planning date range it has no verified data for."""
    with httpx.Client(base_url=api_url(), timeout=30.0) as c:
        r = c.get("/crops/3/guidance")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body is not None and body["status"] == "verified"
    assert body["source_name"] and body["source_citation"]
    assert body["storage_life_days_min"] and body["storage_life_days_max"]


def test_seeded_potato_without_crop_duration_data_is_honestly_unavailable_for_maturity(farmer_headers):
    with httpx.Client(base_url=api_url(), timeout=30.0, headers=farmer_headers) as c:
        r = c.get("/harvest/maturity-estimate", params={"crop_id": 3, "sowing_date": "2026-06-01", "variety": "Kufri Chipsona-3"})
    assert r.status_code == 200, r.text
    body = r.json()
    # The seeded Kufri Chipsona-3 reference carries verified storage data but no verified
    # sowing-to-maturity range, so the estimate must say "unavailable" rather than invent dates.
    assert body["available"] is False
    assert body["estimated_from"] is None and body["estimated_to"] is None


def test_unsupported_variety_returns_unavailable_not_invented(farmer_headers):
    with httpx.Client(base_url=api_url(), timeout=30.0, headers=farmer_headers) as c:
        r = c.get("/harvest/maturity-estimate",
                   params={"crop_id": 1, "sowing_date": "2026-06-01", "variety": "TSCHECK-no-such-variety"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["available"] is False
    assert body["estimated_from"] is None and body["estimated_to"] is None
    assert body["explanation"], "must explain why no estimate is available"
    assert body["source_name"] is None
