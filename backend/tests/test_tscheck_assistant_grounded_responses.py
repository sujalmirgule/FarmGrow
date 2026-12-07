"""Criterion: Groq text responses work in English with grounded role context.

For farmer, trader and storage_manager, a practical role question produces a completed
streamed response (SSE 'done' event, not just tool/checking events), is saved to that
user's /assistant/messages history, and the tools used (meta.tools) are only from that
role's own authorized tool set (lib/ai_tools.TOOLS roles column).
"""
import json
import os

import httpx
import pytest

BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:8001")
API_URL = f"{BACKEND_URL}/api"

ROLE_QUESTIONS = {
    "farmer": "What buyer requirements currently match my harvest listings? Keep it brief.",
    "trader": "Summarize my open buyer requirements and any matching farmer listings. Keep it brief.",
    "storage_manager": "Give me my cold storage capacity summary. Keep it brief.",
}

# role -> (allowed tool names), lifted from lib/ai_tools.TOOLS so this test fails loudly if a tool
# is ever exposed to the wrong role (rather than silently importing the production module).
ROLE_TOOL_PREFIXES = {
    "farmer": {
        "get_my_dashboard", "get_my_notifications", "get_my_offers", "get_offer_details", "get_my_deals",
        "get_crop_reference", "get_market_prices", "find_storage_facilities", "get_my_storage",
        "calculate_sell_vs_store", "get_my_harvest_plans", "get_my_listings", "find_buyer_requirements",
        "match_buyers_for_listing", "get_collective_orders", "get_collective_order", "draft_offer",
    },
    "trader": {
        "get_my_dashboard", "get_my_notifications", "get_my_offers", "get_offer_details", "get_my_deals",
        "get_crop_reference", "get_market_prices", "find_storage_facilities", "get_my_storage",
        "get_collective_orders", "get_collective_order", "draft_offer", "get_my_requirements", "get_requirement",
        "match_supply_for_requirement", "find_harvest_listings", "find_upcoming_harvests",
        "get_procurement_summary", "draft_buyer_requirement",
    },
    "storage_manager": {
        "get_my_notifications", "get_crop_reference", "get_capacity_summary", "get_booking_requests",
        "get_active_storage", "get_storage_alerts", "get_storage_schedule",
    },
}


def _demo_login(role: str) -> str:
    with httpx.Client(base_url=API_URL, timeout=30.0) as c:
        r = c.post("/demo/login", json={"role": role})
        assert r.status_code == 200, r.text
        return r.json()["token"]


def _stream_chat(headers: dict, message: str) -> tuple[list[dict], str]:
    """POST /assistant/chat and collect SSE events. Returns (events, full_text)."""
    events: list[dict] = []
    text_parts: list[str] = []
    with httpx.Client(base_url=API_URL, timeout=120.0) as c:
        with c.stream("POST", "/assistant/chat", json={"message": message}, headers=headers) as r:
            assert r.status_code == 200, r.read()
            buffer = ""
            for chunk in r.iter_text():
                buffer += chunk
                while "\n\n" in buffer:
                    raw, buffer = buffer.split("\n\n", 1)
                    if raw.startswith("data: "):
                        evt = json.loads(raw[6:])
                        events.append(evt)
                        if isinstance(evt.get("delta"), str):
                            text_parts.append(evt["delta"])
    return events, "".join(text_parts)


@pytest.mark.parametrize("role", ["farmer", "trader", "storage_manager"])
def test_role_grounded_english_response_completes_and_saves(role):
    token = _demo_login(role)
    headers = {"Authorization": f"Demo {token}"}
    events, text = _stream_chat(headers, ROLE_QUESTIONS[role])

    done = [e for e in events if "done" in e]
    errors = [e for e in events if "error" in e]
    assert not errors, f"{role}: assistant returned an error event: {errors}"
    assert done, f"{role}: no 'done' event received, events={events[:5]}"
    assert text.strip(), f"{role}: no textual content streamed"

    msg_id = done[0]["message_id"]
    with httpx.Client(base_url=API_URL, timeout=30.0) as c:
        hist = c.get("/assistant/messages", headers=headers)
    assert hist.status_code == 200, hist.text
    rows = hist.json()
    saved = next((row for row in rows if row["id"] == msg_id), None)
    assert saved is not None, f"{role}: completed message {msg_id} not found in /assistant/messages history"
    assert saved["content"].strip(), f"{role}: saved assistant message has empty content"

    tools_used = set((saved.get("meta") or {}).get("tools") or [])
    allowed = ROLE_TOOL_PREFIXES[role]
    leaked = tools_used - allowed
    assert not leaked, f"{role}: assistant used tool(s) outside its authorized set: {leaked}"
