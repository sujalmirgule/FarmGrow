"""Existing estimator and reference rules remain transparent.

Sell-vs-store results must keep their user-assumption and non-guarantee disclosure labels,
and public crop guidance must return only verified records, with draft references staying
unavailable to public (unauthenticated) guidance lookups."""

import httpx

from tests.conftest import api_url


def test_sell_vs_store_keeps_assumption_and_non_guarantee_labels(farmer_headers):
    body = {
        "qty_qtl": 50, "price_now_per_qtl": 1200, "assumed_future_price_per_qtl": 1500,
        "storage_months": 2, "storage_rate_per_qtl_month": 40, "transport_cost": 100,
        "handling_cost": 50, "wastage_pct": 2,
    }
    with httpx.Client(base_url=api_url(), timeout=30.0, headers=farmer_headers) as c:
        r = c.post("/calc/sell-vs-store", json=body)
    assert r.status_code == 200, r.text
    out = r.json()
    joined = " ".join(out["labels"]).lower()
    assert "user" in joined and ("assumption" in joined), out["labels"]
    assert "estimate" in joined or "not guaranteed" in joined or "guarantee" in joined, out["labels"]
    assert out["verdict"] in ("store_estimated_better", "sell_now_estimated_better", "equal")


def test_public_crop_guidance_returns_only_verified_and_draft_is_hidden():
    with httpx.Client(base_url=api_url(), timeout=30.0) as c:
        # Onion (crop_id 1) has a verified Bhima Super/Bhima Shakti reference AND a draft (no variety) row.
        r = c.get("/crops/1/guidance")
        assert r.status_code == 200, r.text
        body = r.json()
        assert body is not None, "expected the verified onion reference to be publicly visible"
        assert body["status"] == "verified"

        # Crop 2 (per seed data) has only a draft reference -> guidance must not surface it.
        r = c.get("/crops/2/guidance")
        assert r.status_code == 200, r.text
        assert r.json() is None, "a draft/unverified crop reference must not be exposed as guidance"
