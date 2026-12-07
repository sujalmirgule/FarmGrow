"""Criterion: Assistant authorization boundaries hold.

The model only ever sees its own role's tools (lib.ai_tools.tools_for), and the dispatch()
layer independently rejects a tool call for a role that doesn't own it -- so even a
malformed/crafted tool_call name can never cross a role boundary. Every data tool also goes
through FarmGrow's own REST API in-process with the caller's Authorization header, so normal
ownership filtering applies on top. This test exercises both layers directly against the
running app's tool registry (no model call needed -- the boundary is deterministic Python,
not an LLM decision) and confirms the admin role has no assistant tools/access at all.
"""
import os
import sys
from datetime import date

import httpx
import pytest

sys.path.insert(0, "/app/backend")

from lib.ai_tools import TOOLS, Ctx, dispatch, tools_for  # noqa: E402

BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:8001")
API_URL = f"{BACKEND_URL}/api"


def test_tools_for_role_never_exposes_another_roles_private_tools():
    farmer_tools = {t["function"]["name"] for t in tools_for("farmer")}
    trader_tools = {t["function"]["name"] for t in tools_for("trader")}
    manager_tools = {t["function"]["name"] for t in tools_for("storage_manager")}

    # Trader-only private tools must never be offered to a farmer, and vice versa.
    assert "get_my_requirements" not in farmer_tools and "get_my_requirements" in trader_tools
    assert "draft_buyer_requirement" not in farmer_tools and "draft_buyer_requirement" in trader_tools
    assert "find_buyer_requirements" not in trader_tools and "find_buyer_requirements" in farmer_tools
    assert "get_my_listings" not in trader_tools and "get_my_listings" in farmer_tools
    # Manager-only private tools must never be offered to farmer/trader.
    for name in ("get_capacity_summary", "get_booking_requests", "get_active_storage", "get_storage_schedule"):
        assert name in manager_tools
        assert name not in farmer_tools
        assert name not in trader_tools
    # admin has no tool list at all (not a role any TOOLS entry grants).
    assert tools_for("admin") == []


@pytest.mark.asyncio
async def test_dispatch_rejects_cross_role_tool_call_even_if_crafted():
    """If a farmer's conversation ever contained a tool_call for a trader-only tool
    (e.g. a crafted/hallucinated name), dispatch() must refuse it rather than execute it."""
    with httpx.Client(base_url=API_URL, timeout=30.0) as c:
        r = c.post("/demo/login", json={"role": "farmer"})
        assert r.status_code == 200, r.text
        token = r.json()["token"]
    ctx = Ctx(auth=f"Demo {token}", role="farmer", today=date.today())

    result = await dispatch(ctx, "get_my_requirements", {})
    assert "not available for role" in result, result
    assert "get_my_requirements" not in ctx.tools_used

    result2 = await dispatch(ctx, "get_capacity_summary", {})
    assert "not available for role" in result2, result2


def test_admin_role_has_no_assistant_access():
    with httpx.Client(base_url=API_URL, timeout=30.0) as c:
        r = c.post("/demo/login", json={"role": "admin"})
        assert r.status_code == 200, r.text
        token = r.json()["token"]
        chat = c.post("/assistant/chat", json={"message": "hello"}, headers={"Authorization": f"Demo {token}"})
    assert chat.status_code == 403, chat.text
    assert "assistant" in chat.text.lower()
