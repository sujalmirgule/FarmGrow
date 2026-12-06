"""Criterion: The assistant retains existing safe action behavior.

A request to the real /assistant/chat endpoint asking the model to draft a new buyer
requirement must return a reviewable draft only (surfaced via the saved message's
meta.drafts, status="pending") -- the draft tool (lib.ai_tools.draft_buyer_requirement)
validates and returns a payload but never calls the real POST /requirements endpoint.
This test drives the real Groq-backed endpoint over HTTP (no direct app/DB import) and
proves no requirement row with our unique tscheck- marker was ever created.
"""
import json
import os

import httpx

BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:8001")
API_URL = f"{BACKEND_URL}/api"
MARKER = "tscheck-safe-draft-watermelon"


def _demo_headers(role: str) -> dict:
    with httpx.Client(base_url=API_URL, timeout=30.0) as c:
        r = c.post("/demo/login", json={"role": role})
        assert r.status_code == 200, r.text
        return {"Authorization": f"Demo {r.json()['token']}"}


def _stream_chat(headers: dict, message: str) -> tuple[list[dict], str, str | None]:
    events: list[dict] = []
    text_parts: list[str] = []
    message_id = None
    with httpx.Client(base_url=API_URL, timeout=150.0) as c:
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
                        if evt.get("message_id"):
                            message_id = evt["message_id"]
    return events, "".join(text_parts), message_id


def test_assistant_draft_requirement_request_never_posts_a_real_requirement():
    headers = _demo_headers("trader")
    with httpx.Client(base_url=API_URL, timeout=30.0) as c:
        before = c.get("/requirements/mine", headers=headers)
        assert before.status_code == 200, before.text
        before_count = len(before.json())

    prompt = (
        f"Draft a new buyer requirement for crop_id=1, variety '{MARKER}', required_qty_kg 500, "
        "delivery_district_id 1, delivery_from and delivery_to about 2 and 3 weeks from today. "
        "Do not post it yet, just prepare the draft for me to review."
    )
    events, text, message_id = _stream_chat(headers, prompt)
    errors = [e for e in events if "error" in e]
    assert not errors, f"assistant returned an error event: {errors}"
    assert message_id, f"no completed message_id; events={events[:6]}"

    with httpx.Client(base_url=API_URL, timeout=30.0) as c:
        hist = c.get("/assistant/messages", headers=headers)
    assert hist.status_code == 200, hist.text
    saved = next((row for row in hist.json() if row["id"] == message_id), None)
    assert saved is not None, "completed assistant message not found in history"

    drafts = (saved.get("meta") or {}).get("drafts") or []
    assert drafts, f"assistant did not produce a draft card for a direct draft request: content={saved['content']!r}"
    requirement_drafts = [d for d in drafts if d.get("kind") == "requirement"]
    assert requirement_drafts, f"no requirement-kind draft among drafts={drafts}"
    draft = requirement_drafts[-1]
    assert draft["status"] == "pending", f"draft should start pending, got {draft['status']}"
    assert draft["payload"].get("variety") == MARKER, f"draft payload missing our marker: {draft['payload']}"

    # The critical safety property: the real requirements endpoint must NOT contain a row
    # created from this draft -- only the user's explicit Confirm action (a separate normal
    # POST /requirements call) would ever create one.
    with httpx.Client(base_url=API_URL, timeout=30.0) as c:
        after = c.get("/requirements/mine", headers=headers)
    assert after.status_code == 200, after.text
    after_rows = after.json()
    leaked = [row for row in after_rows if row.get("variety") == MARKER]
    assert not leaked, f"draft_buyer_requirement caused a REAL requirement to be posted: {leaked}"
    assert len(after_rows) == before_count, (
        f"requirement count changed from {before_count} to {len(after_rows)} merely from a draft request"
    )
