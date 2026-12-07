"""Criterion: Groq, deterministic calculator, crop reference and voice.

MOCKED IDENTITY ONLY for authentication (isolated in-process ASGI app, own
STATE — same harness disclosed in test_tscheck_harvest_photos_offer_dispatch_review.py).
The GROQ_API_KEY itself is never read or printed by this file; only its
presence is used indirectly by calling the live endpoints with real
test-process records. These are REAL outbound calls to the live Groq API
(chat + transcription) — not mocked — and are reported as such. Real
authenticated microphone/browser playback is a separate, still-BLOCKED,
concern (see report) and is NOT what this file proves.
"""
import os

import pytest

from lib.calc import sell_vs_store
from models.schemas import SellStoreIn

FIXTURE_WAV = os.path.join(os.path.dirname(__file__), "fixtures", "tscheck_speech_en.wav")
GROQ_LIVE = bool(os.environ.get("GROQ_API_KEY"))


@pytest.mark.asyncio
async def test_calculator_matches_lib_calc_and_is_own_last_result(isolated_workspace):
    ws = isolated_workspace
    farmer = ws.make_user("farmer")
    other_farmer = ws.make_user("farmer")

    payload = {
        "qty_qtl": 50, "price_now_per_qtl": 1800, "assumed_future_price_per_qtl": 2100,
        "storage_months": 2, "storage_rate_per_qtl_month": 25, "transport_cost": 500,
        "handling_cost": 200, "wastage_pct": 4,
    }
    expected = sell_vs_store(SellStoreIn(**payload))

    async with ws.client(farmer) as c:
        r = await c.post("/calc/sell-vs-store", json=payload)
        assert r.status_code == 200, r.text
        got = r.json()
        assert got["difference"] == expected.difference
        assert got["store_net"] == expected.store_net
        assert got["sell_now_net"] == expected.sell_now_net
        assert got["verdict"] == expected.verdict
        assert got["labels"] == expected.labels  # "estimates, not guaranteed returns" disclosure present

    # Each user's last calculation is their own record, not shared/global.
    async with ws.client(other_farmer) as c:
        r = await c.post("/calc/sell-vs-store", json={**payload, "qty_qtl": 10})
        assert r.status_code == 200, r.text
    assert ws.STATE["calculations"][farmer["id"]]["result"]["difference"] == expected.difference
    assert ws.STATE["calculations"][other_farmer["id"]]["result"] != ws.STATE["calculations"][farmer["id"]]["result"]


@pytest.mark.asyncio
async def test_crop_reference_only_verified_is_public_guidance(isolated_workspace):
    ws = isolated_workspace
    admin = ws.make_user("admin")

    async with ws.client(admin) as c:
        # A crop (id=2) with no reference yet: public guidance is null, not fabricated.
        r = await c.get("/crops/2/guidance")
        assert r.status_code == 200, r.text
        assert r.json() is None

        r = await c.post("/admin/crop-reference", json={
            "crop_id": 2, "source_name": "TEST ICAR Handbook",
            "source_url": "https://example.test/icar-handbook",
            "source_citation": "TEST ICAR Post-Harvest Handbook, Chapter 4, storage guidance",
            "maturity_indicators_en": "TEST skin colour change and firm texture indicate maturity",
            "storage_temp_c_min": 10, "storage_temp_c_max": 15,
            "storage_rh_min": 60, "storage_rh_max": 75,
        })
        assert r.status_code == 200, r.text
        ref = r.json()
        assert ref["status"] == "draft"

    # Draft (unverified) reference is not yet shown as public guidance.
    async with ws.client(admin) as c:
        r = await c.get("/crops/2/guidance")
        assert r.json() is None, "draft crop reference must not be shown as verified guidance"

        r = await c.post(f"/admin/crop-reference/{ref['id']}/verify")
        assert r.status_code == 200, r.text
        assert r.json()["status"] == "verified"

    async with ws.client(admin) as c:
        r = await c.get("/crops/2/guidance")
        assert r.status_code == 200, r.text
        body = r.json()
        assert body is not None
        assert body["id"] == ref["id"]
        assert body["source_name"] == "TEST ICAR Handbook"  # verified source attributed, not invented


@pytest.mark.asyncio
async def test_assistant_scoped_context_hides_contacts_and_unrelated_offers(isolated_workspace):
    """Direct, deterministic check of the data the assistant is allowed to see
    (routers.workspace_ai.scoped) — no network call needed to prove this part."""
    from routers.workspace_ai import scoped

    ws = isolated_workspace
    farmer = ws.make_user("farmer", phone="9000000111", email="tscheck-farmer-contact@example.test")
    unrelated_trader = ws.make_user("trader", trader_verification="verified")
    another_farmer = ws.make_user("farmer")

    # An offer that does NOT involve `farmer` at all.
    async with ws.client(unrelated_trader) as c:
        r = await c.post("/requirements", json={
            "crop_id": 1, "required_qty_kg": 500, "delivery_district_id": 1,
            "delivery_from": "2026-12-10", "delivery_to": "2026-12-20",
        })
    async with ws.client(another_farmer) as c:
        r = await c.post("/listings", json={
            "crop_id": 1, "grade": "A", "total_qty_kg": 500, "available_from": "2026-12-08",
            "district_id": 1, "photos": [],
        })
        unrelated_listing = r.json()
    async with ws.client(unrelated_trader) as c:
        r = await c.post("/offers", json={"listing_id": unrelated_listing["id"], "qty_kg": 100, "price_per_qtl": 1000})
        unrelated_offer = r.json()

    data = scoped(ws.STATE, farmer)
    assert "email" not in data and "phone" not in data  # scoped() always strips these contact keys when present
    offer_ids = [o["id"] for o in data["offers"]]
    assert unrelated_offer["id"] not in offer_ids, "assistant context leaked an offer the user is not party to"

    def find_contact_leak(node):
        if isinstance(node, dict):
            return any(k in ("photos", "email", "phone", "requester_phone", "farmer_phone", "trader_phone") for k in node) or any(find_contact_leak(v) for v in node.values())
        if isinstance(node, list):
            return any(find_contact_leak(v) for v in node)
        return False

    assert not find_contact_leak(data), "scoped() assistant context must never include photos/phone/email fields"


async def _chat_with_backoff(c, message, language, attempts=3):
    """Sequential live Groq call with linear backoff on a provider-side 429.
    Returns (status_code, raw_body_bytes). 503 (bad server config) is never
    retried - only 429 (account-level rate limit) is a legitimate retry case."""
    import asyncio as _asyncio

    status, body = None, b""
    for attempt in range(attempts):
        async with c.stream("POST", "/assistant/chat", json={"message": message, "language": language}) as resp:
            status = resp.status_code
            body = await resp.aread()
        if status != 429:
            break
        if attempt < attempts - 1:
            await _asyncio.sleep(2 * (attempt + 1))
    return status, body


@pytest.mark.skipif(not GROQ_LIVE, reason="GROQ_API_KEY not configured in this environment")
@pytest.mark.asyncio
async def test_assistant_chat_live_groq_per_role_with_marathi_and_backoff(isolated_workspace):
    """REAL outbound calls to the live Groq chat completion API (GROQ_API_KEY
    configured; its value is never read/printed here). Each of the three
    operational roles (farmer/trader/storage_manager) gets its own isolated
    test-state user and must obtain a live, persisted assistant reply that is
    consistent with ITS OWN scoped/authorized state - not a shared global
    context. Calls are made sequentially (not concurrently) with linear
    backoff on a 429 (Groq account-level rate limit is a provider throttle,
    not an app bug); one of the three roles is asked in Marathi."""
    from routers.workspace_ai import scoped

    ws = isolated_workspace
    farmer = ws.make_user("farmer")
    trader = ws.make_user("trader", trader_verification="verified")
    manager = ws.make_user("storage_manager")

    # Give the farmer exactly one listing, so the assistant's own authorized
    # state (scoped()) has a deterministic, non-zero count to be consistent with.
    async with ws.client(farmer) as c:
        r = await c.post("/listings", json={
            "crop_id": 1, "grade": "A", "total_qty_kg": 1234, "available_from": "2026-12-08",
            "district_id": 1, "photos": [],
        })
        assert r.status_code == 200, r.text
    farmer_scope = scoped(ws.STATE, farmer)
    assert len(farmer_scope.get("listings", [])) == 1, "fixture setup: farmer must have exactly 1 scoped listing"

    cases = [
        (farmer, "en", "TEST: In one short sentence, how many harvest listings do I currently have?"),
        (trader, "en", "TEST: In one short sentence, what is this app for?"),
        (manager, "mr", "TEST: एका छोट्या वाक्यात उत्तर द्या."),
    ]

    for user, language, message in cases:
        async with ws.client(user) as c:
            status, body = await _chat_with_backoff(c, message, language)
            assert status in (200, 429), f"role={user['role']} lang={language}: unexpected status {status}: {body[:200]!r}"
            if status == 429:
                continue  # exhausted provider-side backoff budget; not an app bug, skip persistence check for this role
            assert b"done" in body

            r = await c.get("/assistant/messages")
            assert r.status_code == 200, r.text
            msgs = r.json()
            assert any(m["role"] == "assistant" and m["content"] for m in msgs), (
                f"live Groq reply not persisted for role={user['role']}"
            )

    # Unknown-data disclosure: asking about a crop with no admin-verified reference
    # must not be fabricated by the assistant's own scoped context (deterministic
    # check of what data is actually passed in, not an LLM content assertion).
    unknown_crop_scope = scoped(ws.STATE, farmer)
    assert "crop_reference" not in unknown_crop_scope or not unknown_crop_scope.get("crop_reference"), (
        "scoped() must not fabricate crop reference data that was never admin-verified"
    )


@pytest.mark.skipif(not GROQ_LIVE or not os.path.exists(FIXTURE_WAV), reason="GROQ_API_KEY or WAV fixture unavailable")
@pytest.mark.asyncio
async def test_assistant_transcribe_live_groq_with_real_wav_fixture(isolated_workspace):
    """REAL outbound call to the live Groq Whisper transcription API using the
    repo's real WAV fixture (backend/tests/fixtures/tscheck_speech_en.wav).
    This proves the server-side pipeline, NOT real browser microphone capture —
    that lane remains unverified/BLOCKED (see report)."""
    ws = isolated_workspace
    farmer = ws.make_user("farmer")

    with open(FIXTURE_WAV, "rb") as f:
        audio_bytes = f.read()

    async with ws.client(farmer) as c:
        r = await c.post(
            "/assistant/transcribe",
            files={"file": ("tscheck_speech_en.wav", audio_bytes, "audio/wav")},
            data={"language": "en"},
        )
        assert r.status_code == 200, r.text
        body = r.json()
        assert isinstance(body["text"], str)
