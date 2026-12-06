"""Deterministic tests for the AI tool layer (no LLM calls): role gating, ownership via the real API,
no-write drafts, calculations and collective-supply semantics. Uses seeded DEMO accounts."""

import json
from datetime import date

import pytest
from dotenv import load_dotenv

load_dotenv()

from sqlalchemy import func, select  # noqa: E402

from lib.ai_tools import Ctx, dispatch, tools_for  # noqa: E402
from lib.authz import demo_token  # noqa: E402
from lib.db import SessionLocal  # noqa: E402
from models.orm import BuyerRequirement, Offer, User  # noqa: E402

pytestmark = pytest.mark.asyncio(loop_scope="module")  # one loop: the pooled DB engine is shared across tests


async def _ctx(clerk_id: str) -> Ctx:
    async with SessionLocal() as s:
        u = (await s.execute(select(User).where(User.clerk_user_id == clerk_id))).scalar_one()
    return Ctx(auth=f"Demo {demo_token(u.id)}", role=u.role, today=date.today())


async def _run(ctx: Ctx, name: str, **args) -> dict:
    return json.loads(await dispatch(ctx, name, args))


async def _count(model) -> int:
    async with SessionLocal() as s:
        return (await s.execute(select(func.count()).select_from(model))).scalar_one()


class TestRoleGating:
    async def test_tool_lists_are_role_specific(self):
        f = {t["function"]["name"] for t in tools_for("farmer")}
        tr = {t["function"]["name"] for t in tools_for("trader")}
        m = {t["function"]["name"] for t in tools_for("storage_manager")}
        assert "calculate_sell_vs_store" in f and "get_active_storage" not in f and "draft_buyer_requirement" not in f
        assert "draft_buyer_requirement" in tr and "get_capacity_summary" not in tr
        assert "get_capacity_summary" in m and "get_my_offers" not in m and "find_harvest_listings" not in m
        assert tools_for("admin") == []

    async def test_farmer_cannot_call_manager_tool(self):
        r = await _run(await _ctx("demo_farmer_1"), "get_active_storage")
        assert "not available for role farmer" in r["error"]

    async def test_manager_cannot_call_trader_tool(self):
        r = await _run(await _ctx("demo_manager_1"), "find_harvest_listings")
        assert "not available" in r["error"]


class TestGroundedData:
    async def test_farmer_offers_are_own_only(self):
        ctx = await _ctx("demo_farmer_1")
        async with SessionLocal() as s:
            me = (await s.execute(select(User).where(User.clerk_user_id == "demo_farmer_1"))).scalar_one()
            mine = (await s.execute(select(func.count()).select_from(Offer).where(Offer.farmer_id == me.id))).scalar_one()
        r = await _run(ctx, "get_my_offers")
        assert r["count"] == mine and all(o["farmer_id"] == me.id for o in r["items"])

    async def test_requirements_are_demo_world_only(self):
        r = await _run(await _ctx("demo_farmer_1"), "find_buyer_requirements")
        assert r["count"] >= 1 and all(x.get("is_demo") for x in r["items"])

    async def test_unknown_offer_id_returns_error_not_data(self):
        r = await _run(await _ctx("demo_farmer_1"), "get_offer_details", offer_id="00000000-0000-0000-0000-000000000000")
        assert "error" in r

    async def test_bad_id_rejected(self):
        r = await _run(await _ctx("demo_trader_1"), "get_requirement", requirement_id="../admin/users")
        assert "Invalid requirement_id" in r["error"]

    async def test_manager_capacity_and_schedule(self):
        ctx = await _ctx("demo_manager_1")
        cap = await _run(ctx, "get_capacity_summary")
        assert cap["facilities"] and cap["active_lots"] >= 1
        sch = await _run(ctx, "get_storage_schedule")
        assert sch["count"] >= 1
        row = sch["items"][0]
        assert "next_quality_review_date" in row and "recorded_temp_c_manual" in row
        # crop references are unverified drafts -> must never be presented as verified
        assert all(x.get("condition_status") == "no_verified_reference" for x in sch["items"])

    async def test_unverified_reference_not_exposed(self):
        r = await _run(await _ctx("demo_manager_1"), "get_crop_reference", crop_id=1)
        assert r["status"] == "no_verified_reference" and "storage_temp_c_min" not in r


class TestCalculations:
    async def test_sell_vs_store_exact(self):
        r = await _run(await _ctx("demo_farmer_1"), "calculate_sell_vs_store", qty_qtl=100, price_now_per_qtl=1800,
                       assumed_future_price_per_qtl=2400, storage_months=3, storage_rate_per_qtl_month=45,
                       transport_cost=5000, handling_cost=2000, wastage_pct=10)
        assert r["sell_now_net"] == 175000 and r["store_net"] == 195500 and r["difference"] == 20500
        assert r["verdict"] == "store_estimated_better" and any("assumption" in x for x in r["labels"])

    async def test_sell_vs_store_per_tonne_rate(self):
        r = await _run(await _ctx("demo_farmer_1"), "calculate_sell_vs_store", qty_qtl=10, price_now_per_qtl=1000,
                       assumed_future_price_per_qtl=1000, storage_months=1, storage_rate_per_tonne_month=450)
        assert r["storage_cost"] == 450.0  # 10 qtl * (450/10) * 1 month

    async def test_sell_vs_store_missing_inputs(self):
        r = await _run(await _ctx("demo_farmer_1"), "calculate_sell_vs_store", qty_qtl=10)
        assert "error" in r

    async def test_pool_interest_is_not_supply(self):
        r = await _run(await _ctx("demo_trader_1"), "get_collective_orders")
        assert r["count"] >= 1
        sup = r["items"][0]["supply"]
        assert sup["remaining_demand_kg"] == sup["target_kg"] - sup["committed_or_confirmed_kg"]
        assert "interested_or_invited_kg_NOT_confirmed" in sup


class TestDraftsNeverWrite:
    async def test_trader_requirement_draft_does_not_save(self):
        before = await _count(BuyerRequirement)
        ctx = await _ctx("demo_trader_1")
        r = await _run(ctx, "draft_buyer_requirement", crop_id=2, required_qty_kg=8000, delivery_district_id=1,
                       delivery_from=str(date.today()), delivery_to="2099-01-01")
        assert r["draft_created"] and r["submitted"] is False and len(ctx.drafts) == 1
        assert await _count(BuyerRequirement) == before

    async def test_requirement_draft_validation(self):
        r = await _run(await _ctx("demo_trader_1"), "draft_buyer_requirement", crop_id=2, required_qty_kg=-5,
                       delivery_district_id=1, delivery_from="2099-01-02", delivery_to="2099-01-01")
        assert "error" in r

    async def test_farmer_cannot_draft_offer_with_someone_elses_listing(self):
        f2 = await _ctx("demo_farmer_2")
        other = (await _run(await _ctx("demo_farmer_1"), "get_my_listings"))["items"][0]["id"]
        req = (await _run(f2, "find_buyer_requirements"))["items"][0]["id"]
        r = await _run(f2, "draft_offer", listing_id=other, requirement_id=req, qty_kg=100, price_per_qtl=1000)
        assert "own ACTIVE listings" in r["error"] and not f2.drafts

    async def test_offer_draft_does_not_save(self):
        before = await _count(Offer)
        ctx = await _ctx("demo_trader_1")
        listing = (await _run(ctx, "find_harvest_listings"))["items"][0]
        r = await _run(ctx, "draft_offer", listing_id=listing["id"], qty_kg=100, price_per_qtl=1500)
        assert r.get("draft_created") and await _count(Offer) == before


@pytest.mark.parametrize("role", ["farmer", "trader", "storage_manager"])
async def test_every_tool_has_valid_schema(role):
    for t in tools_for(role):
        fn = t["function"]
        assert fn["parameters"]["type"] == "object" and fn["description"]


async def test_oversized_result_stays_valid_json():
    from lib.ai_tools import MAX_CHARS, _fit
    big = {"count": 500, "items": [{"id": str(i), "message": "x" * 200} for i in range(500)]}
    out = _fit(big)
    parsed = json.loads(out)
    assert len(out) <= MAX_CHARS and 0 < parsed["truncated_to"] < 500
