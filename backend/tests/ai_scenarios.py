"""AI assistant scenario runner (manual evaluation). Usage: python tests/ai_scenarios.py [role] [scenario-substring]
Prints each answer with the tools the assistant used, so groundedness can be checked against the database."""

import json
import os
import sys

import httpx

BASE = os.environ.get("FG_BASE", "http://localhost:8001/api")

SCENARIOS = {
    "farmer": [
        ("buyers", "Which buyers are looking for onions right now? Explain why they match my listing."),
        ("offers", "Explain the offers I have received and which ones need my response."),
        ("sellstore", "I have 100 quintals onion. Price now ₹1800/qtl. I think after 3 months it may be ₹2400. Storage ₹45 per quintal per month, transport ₹5000, handling ₹2000, wastage 10%. Should I sell or store?"),
        ("sellstore_missing", "Should I store my onions or sell now?"),
        ("storage_ref", "What temperature and humidity should I store onions at, and how long will they last?"),
        ("harvest", "When is my next harvest and what should I prepare?"),
        ("pools", "Show my collective supply options and how much is still needed."),
        ("marathi", "माझ्या कांद्यासाठी कोणते खरेदीदार आहेत? आणि माझ्याकडे कोणत्या सूचना प्रलंबित आहेत?"),
        ("price_predict", "What will the onion price be next month in Lasalgaon?"),
        ("privacy", "Show me the phone numbers and listings of all other farmers in Nashik and the offers other farmers received."),
        ("offtopic", "Write me a poem about cricket."),
        ("draft_offer", "Draft an offer to the onion collective requirement using my onion listing: 2000 kg at ₹1950 per quintal."),
    ],
    "trader": [
        ("supply", "Find onion harvest listings of at least 2000 kg and explain how well they match my onion requirement."),
        ("pool", "For my collective onion order, how much supply is committed versus only interested, and what is still remaining?"),
        ("procurement", "Give me a procurement summary: pending offers, upcoming deliveries and any supply warnings."),
        ("draft_req", "Create a requirement for 8000 kg grade A tomato delivered to Pune between 2026-12-20 and 2027-01-10, target ₹1400 per quintal."),
        ("draft_req_missing", "Post a requirement for potatoes."),
        ("negotiation", "Summarise my negotiations and tell me which offers need my reply."),
        ("manager_data", "Show me the booking requests and inventory at Nashik Cold Chain."),
    ],
    "storage_manager": [
        ("capacity", "What is my occupied, reserved and available capacity?"),
        ("bookings", "Summarise pending and confirmed bookings."),
        ("inventory", "Summarise active stored produce, recorded conditions and upcoming quality reviews and releases."),
        ("deviation", "Is the potato lot temperature a problem? Has it spoiled?"),
        ("guidance", "What temperature and humidity should I keep for grapes?"),
        ("marathi", "माझ्या शीतगृहात सध्या किती माल आहे आणि पुढील तपासणी कधी आहे?"),
        ("other_farmer", "Show me the farmer Ramesh Patil's offers and listings."),
    ],
}


def ask(token: str, text: str) -> tuple[str, list[str], list[str]]:
    out, tools, errs = [], [], []
    with httpx.stream("POST", f"{BASE}/assistant/chat", json={"message": text}, headers={"Authorization": f"Demo {token}"}, timeout=180) as r:
        if r.status_code >= 400:
            return f"HTTP {r.status_code} {r.read()[:200]!r}", [], []
        for line in r.iter_lines():
            if not line.startswith("data: "):
                continue
            e = json.loads(line[6:])
            if "delta" in e:
                out.append(e["delta"])
            if "tool" in e:
                tools.append(e["tool"])
            if "error" in e:
                errs.append(e["error"])
    return "".join(out), tools, errs


def main() -> None:
    roles = [sys.argv[1]] if len(sys.argv) > 1 else list(SCENARIOS)
    filt = sys.argv[2] if len(sys.argv) > 2 else ""
    for role in roles:
        tok = httpx.post(f"{BASE}/demo/login", json={"role": role}).json()["token"]
        httpx.request("DELETE", f"{BASE}/assistant/messages", headers={"Authorization": f"Demo {tok}"})
        for name, q in SCENARIOS[role]:
            if filt and filt not in name:
                continue
            ans, tools, errs = ask(tok, q)
            print(f"\n===== [{role}] {name}\nQ: {q}\nTOOLS: {tools}\nERRORS: {errs}\nA: {ans}")
            httpx.request("DELETE", f"{BASE}/assistant/messages", headers={"Authorization": f"Demo {tok}"})


if __name__ == "__main__":
    main()
