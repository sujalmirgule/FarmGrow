"""FarmGrow AI tools.

Security model:
- Each role gets its own tool list; the model cannot even see tools for other roles.
- Every data tool calls FarmGrow's own REST API in-process with the *caller's* Authorization header, so the
  same role checks, ownership filters and demo/real isolation as the UI apply. No tool queries other users' data directly.
- Tools are read-only. Draft tools only VALIDATE a proposed requirement/offer and return it for the user to confirm
  in the UI; the actual write happens only when the user presses Confirm (normal POST endpoint).
- Calculations (sell vs store, supply coverage, review dates) are done here deterministically, never by the model.
"""

import json
import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any, Awaitable, Callable

import httpx
from pydantic import ValidationError

from lib.calc import sell_vs_store
from models.schemas import OfferIn, RequirementIn, SellStoreIn

INSPECTION_EVERY_DAYS = 7  # same interval the daily job uses for inspection_due alerts
# Keeps sequential tool rounds comfortably below Groq's current 8k TPM tier once prompt, history and output are included.
MAX_ITEMS = 12
MAX_CHARS = 3500
UUID = re.compile(r"^[0-9a-fA-F-]{8,40}$")


@dataclass
class Ctx:
    auth: str
    role: str
    today: date
    tools_used: list[str] = field(default_factory=list)
    drafts: list[dict] = field(default_factory=list)


class ToolError(Exception):
    pass


# ---------------------------------------------------------------- internal API access
async def api(ctx: Ctx, method: str, path: str, params: dict | None = None) -> Any:
    from server import app  # lazy: avoids a circular import at startup

    clean = {k: v for k, v in (params or {}).items() if v not in (None, "")}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://farmgrow.internal", timeout=30) as c:
        r = await c.request(method, f"/api{path}", params=clean, headers={"Authorization": ctx.auth})
    if r.status_code >= 400:
        try:
            detail = r.json().get("detail")
        except Exception:
            detail = r.text[:200]
        raise ToolError(f"HTTP {r.status_code}: {detail}")
    return r.json() if r.content else None


def _id(v: Any, name: str) -> str:
    if not isinstance(v, str) or not UUID.match(v):
        raise ToolError(f"Invalid {name}; use an id returned by an earlier tool result")
    return v


def _int(v: Any, name: str) -> int | None:
    if v is None or v == "":
        return None
    try:
        return int(v)
    except (TypeError, ValueError):
        raise ToolError(f"{name} must be an integer id from the reference list")


def _strip(o: Any) -> Any:
    """Drop nulls/empties to keep tool results compact."""
    if isinstance(o, dict):
        return {k: _strip(v) for k, v in o.items() if v not in (None, [], {}, "")}
    if isinstance(o, list):
        return [_strip(x) for x in o]
    return o


def _cap(items: list, n: int = MAX_ITEMS) -> dict:
    return {"count": len(items), "items": items[:n], **({"truncated_to": n} if len(items) > n else {})}


# ---------------------------------------------------------------- shared tools
async def t_dashboard(ctx, **_):
    return await api(ctx, "GET", "/dashboard")


async def t_notifications(ctx, unread_only: bool = False, **_):
    d = await api(ctx, "GET", "/notifications")
    items = [n for n in d.get("items", []) if not unread_only or not n.get("read_at")]
    return {"unread": d.get("unread"), **_cap(items, 15)}


async def t_offers(ctx, status: str | None = None, **_):
    items = [{k: v for k, v in o.items() if k != "revisions"} for o in await api(ctx, "GET", "/offers")]
    if status:
        items = [o for o in items if o.get("status") == status]
    return {**_cap(items), "status_meanings": {
        "pending": "waiting for the other party's first response", "countered": "latest revision is a counter-proposal",
        "accepted": "agreed; a deal was recorded", "rejected": "declined", "withdrawn": "cancelled by sender", "expired": "lapsed"},
        "note": "can_respond=true means THIS user must respond next (accept/reject/counter). latest = current terms (qty in kg, price in ₹/quintal)."}


async def t_offer(ctx, offer_id: str, **_):
    return await api(ctx, "GET", f"/offers/{_id(offer_id, 'offer_id')}")


async def t_deals(ctx, **_):
    items = await api(ctx, "GET", "/deals")
    return {**_cap(items), "note": "Deals are agreed orders. FarmGrow records them; it does not process payments or track vehicles."}


async def t_crop_reference(ctx, crop_id: int, **_):
    cid = _int(crop_id, "crop_id")
    g = await api(ctx, "GET", f"/crops/{cid}/guidance")
    if not g:
        return {"status": "no_verified_reference", "crop_id": cid,
                "instruction": "No verified agricultural reference exists for this crop. Do not state durations, temperatures or storage life; suggest a local KVK / agriculture officer."}
    return {"status": "verified_reference", **g,
            "note": "Values come from the cited verified source. Storage life is a range that depends on condition at intake and storage conditions; it is not an expiry date."}


async def t_prices(ctx, crop_id: int | None = None, **_):
    items = await api(ctx, "GET", "/prices", {"crop_id": _int(crop_id, "crop_id")})
    return {**_cap(items, 12), "rule": "Quote prices only with their source, market, price date and demo label. No forecasting."}


async def t_storage_facilities(ctx, district_id: int | None = None, start: str | None = None, end: str | None = None,
                               min_available_kg: float | None = None, **_):
    items = await api(ctx, "GET", "/storage/facilities", {"district_id": _int(district_id, "district_id"), "start": start,
                                                          "end": end, "min_available_kg": min_available_kg})
    return {**_cap(items), "note": "Available capacity = total minus confirmed bookings and produce physically in storage, for the given dates. Booking requests need manager approval."}


async def t_my_storage(ctx, **_):
    return {"bookings": _cap(await api(ctx, "GET", "/storage/bookings/mine")), "lots_in_storage": _cap(await api(ctx, "GET", "/storage/lots/mine")),
            "note": "Booking status 'requested' is not yet confirmed. Lots are produce physically received. Storage-life dates are estimates from verified references, not spoilage facts."}


async def t_sell_vs_store(ctx, **args):
    try:
        res = sell_vs_store(SellStoreIn(**args))
    except ValidationError as e:
        raise ToolError(f"Missing or invalid inputs: {e.errors(include_url=False)}")
    return res.model_dump(mode="json")


# ---------------------------------------------------------------- farmer tools
async def t_my_plans(ctx, **_):
    items = await api(ctx, "GET", "/declarations/mine")
    for d in items:
        try:
            d["days_until_expected_harvest"] = (date.fromisoformat(d["expected_from"]) - ctx.today).days
        except (KeyError, ValueError, TypeError):
            pass
    return {**_cap(items), "note": "Expected harvest dates were entered by the farmer; FarmGrow does not predict maturity."}


async def t_my_listings(ctx, **_):
    return _cap(await api(ctx, "GET", "/listings/mine"))


async def t_buyer_requirements(ctx, crop_id: int | None = None, collective: bool | None = None, **_):
    items = await api(ctx, "GET", "/requirements", {"crop_id": _int(crop_id, "crop_id"), "collective": collective})
    return {**_cap(items), "note": "Only open requirements with a future delivery window from verified traders."}


MATCH_LEGEND = {"dates": "25 overlap / 10 within 7 days / 0", "location": "20 same district / 5 other",
                "quantity": "20 if enough, else proportional", "price": "15 at/below target, 8 within 10% or no price, 0 above",
                "grade": "10 match or not required / 0", "variety": "10 match or not required / 3", "max_total": 100, "shown_if": "score >= 30"}


async def t_buyers_for_listing(ctx, listing_id: str, **_):
    items = await api(ctx, "GET", f"/listings/{_id(listing_id, 'listing_id')}/matches")
    return {**_cap(items), "score_legend": MATCH_LEGEND}


async def t_pools(ctx, **_):
    pools = await api(ctx, "GET", "/pools/mine")
    return _cap([_pool_summary(ctx, p) for p in pools])


async def t_pool(ctx, pool_id: str, **_):
    return _pool_summary(ctx, await api(ctx, "GET", f"/pools/{_id(pool_id, 'pool_id')}"), full=True)


def _pool_summary(ctx: Ctx, p: dict, full: bool = False) -> dict:
    target = p.get("target_qty_kg") or 0
    committed = p.get("committed_qty_kg") or 0
    by_status: dict[str, float] = {}
    for c in p.get("contributions") or []:
        by_status[c["status"]] = by_status.get(c["status"], 0) + c["qty_kg"]
    deadline = p.get("commit_deadline")
    days_left = (date.fromisoformat(deadline) - ctx.today).days if deadline else None
    warnings = []
    if committed < target and days_left is not None and days_left <= 7:
        warnings.append(f"Only {committed:.0f} of {target:.0f} kg committed with {days_left} day(s) to the commit deadline.")
    if (by_status.get("interested", 0) + by_status.get("invited", 0) + committed) < target:
        warnings.append("Even counting every interested farmer, supply is below the target.")
    out = {
        "pool_id": p["id"], "status": p["status"], "commit_deadline": deadline, "days_to_deadline": days_left,
        "requirement": {k: (p.get("requirement") or {}).get(k) for k in ("id", "crop_id", "grade", "delivery_district_id", "delivery_from", "delivery_to", "target_price_per_qtl", "trader_name")},
        "supply": {
            "target_kg": target, "committed_or_confirmed_kg": committed,
            "interested_or_invited_kg_NOT_confirmed": p.get("interested_qty_kg") or 0,
            "remaining_demand_kg": max(0.0, target - committed), "coverage_pct": round(100 * committed / target, 1) if target else None,
            "kg_by_contribution_status": by_status, "contributors": p.get("contributor_count"),
        },
        "warnings": warnings,
        "rule": "Only committed/confirmed quantities count as supply. Interested or invited farmers are NOT confirmed supply.",
    }
    if ctx.role == "trader" or full:
        out["contributions"] = [{k: c.get(k) for k in ("id", "farmer_name", "farmer_district_id", "qty_kg", "status", "committed_at")} for c in p.get("contributions") or []]
    if p.get("my_contribution"):
        out["my_contribution"] = {k: p["my_contribution"].get(k) for k in ("id", "qty_kg", "status")}
    return out


# ---------------------------------------------------------------- trader tools
async def t_my_requirements(ctx, **_):
    return _cap(await api(ctx, "GET", "/requirements/mine"))


async def t_requirement(ctx, requirement_id: str, **_):
    return await api(ctx, "GET", f"/requirements/{_id(requirement_id, 'requirement_id')}")


async def t_supply_for_requirement(ctx, requirement_id: str, **_):
    items = await api(ctx, "GET", f"/requirements/{_id(requirement_id, 'requirement_id')}/matches")
    listed = sum(m["qty_kg"] for m in items if m["kind"] == "listing")
    expected = sum(m["qty_kg"] for m in items if m["kind"] == "declaration")
    req = await api(ctx, "GET", f"/requirements/{requirement_id}")
    need = req.get("required_qty_kg") or 0
    return {**_cap(items), "score_legend": MATCH_LEGEND,
            "totals": {"required_kg": need, "available_listed_kg": listed, "expected_from_harvest_plans_kg_not_yet_harvested": expected,
                       "listed_coverage_pct": round(100 * listed / need, 1) if need else None,
                       "shortfall_if_all_listed_secured_kg": max(0.0, need - listed)},
            "note": "kind=listing is harvested produce offered now; kind=declaration is an expected (not yet harvested) crop plan. Neither is committed supply until an offer is accepted."}


async def t_find_listings(ctx, crop_id: int | None = None, district_id: int | None = None, min_qty_kg: float | None = None,
                          available_by: str | None = None, grade: str | None = None, **_):
    items = await api(ctx, "GET", "/listings", {"crop_id": _int(crop_id, "crop_id"), "district_id": _int(district_id, "district_id")})
    if min_qty_kg:
        items = [x for x in items if (x.get("available_qty_kg") or 0) >= float(min_qty_kg)]
    if available_by:
        items = [x for x in items if x.get("available_from", "9999") <= available_by]
    if grade:
        items = [x for x in items if (x.get("grade") or "").upper() == grade.upper()]
    return {**_cap(items), "total_available_kg": sum(x.get("available_qty_kg") or 0 for x in items),
            "note": "For scored matching against a requirement use match_supply_for_requirement."}


async def t_upcoming_harvests(ctx, crop_id: int | None = None, district_id: int | None = None, **_):
    items = await api(ctx, "GET", "/declarations/upcoming", {"crop_id": _int(crop_id, "crop_id"), "district_id": _int(district_id, "district_id")})
    return {**_cap(items), "note": "Expected harvests entered by farmers — not yet available and not committed."}


async def t_procurement(ctx, **_):
    offers = await api(ctx, "GET", "/offers")
    deals = await api(ctx, "GET", "/deals")
    pools = await api(ctx, "GET", "/pools/mine")
    reqs = await api(ctx, "GET", "/requirements/mine")
    soon = ctx.today + timedelta(days=14)
    counts: dict[str, int] = {}
    for o in offers:
        counts[o["status"]] = counts.get(o["status"], 0) + 1
    upcoming = [d for d in deals if d.get("delivery_date") and ctx.today.isoformat() <= d["delivery_date"] <= soon.isoformat()]
    overdue = [d for d in deals if d.get("delivery_date") and d["delivery_date"] < ctx.today.isoformat() and d.get("status") not in ("completed", "cancelled")]
    req_summ = []
    for r in reqs:
        if r.get("status") != "open":
            continue
        contracted = sum(d["qty_kg"] for d in deals if d.get("requirement_id") == r["id"] and d.get("status") != "cancelled")
        req_summ.append({"requirement_id": r["id"], "crop_id": r["crop_id"], "required_kg": r["required_qty_kg"], "contracted_kg": contracted,
                         "remaining_kg": max(0.0, r["required_qty_kg"] - contracted), "delivery_from": r["delivery_from"], "delivery_to": r["delivery_to"],
                         "warning": "Delivery window starts within 14 days and demand is not fully contracted." if r["delivery_from"] <= soon.isoformat() and contracted < r["required_qty_kg"] else None})
    return _strip({"offers_by_status": counts, "offers_awaiting_my_response": [o["id"] for o in offers if o.get("can_respond")],
                   "deals_total": len(deals), "deliveries_next_14_days": upcoming, "deliveries_past_due_not_completed": overdue,
                   "open_requirements": req_summ, "collective_pools": [_pool_summary(ctx, p) for p in pools]})


# ---------------------------------------------------------------- manager tools
async def t_capacity(ctx, **_):
    d = await api(ctx, "GET", "/manager/dashboard")
    return {**d, "note": "Occupied = produce physically in storage; reserved = approved bookings not yet received. Requested bookings do not reduce capacity until approved."}


async def t_bookings(ctx, status: str | None = None, **_):
    items = await api(ctx, "GET", "/manager/bookings", {"status": status})
    totals: dict[str, dict] = {}
    for b in items:
        e = totals.setdefault(b["status"], {"count": 0, "booked_kg": 0.0})
        e["count"] += 1
        e["booked_kg"] += b.get("qty_kg") or 0
    return {**_cap(items), "totals_by_status": totals, "status_meanings": {
        "requested": "awaiting manager decision — NOT confirmed, does not reserve capacity", "approved": "confirmed reservation, produce not yet received",
        "active": "produce received and in storage", "completed": "fully released", "rejected": "declined", "cancelled": "cancelled by requester"}}


async def t_active_storage(ctx, **_):
    lots = await api(ctx, "GET", "/manager/lots")
    by_crop: dict[int, float] = {}
    for x in lots:
        by_crop[x["crop_id"]] = by_crop.get(x["crop_id"], 0) + (x.get("current_qty_kg") or 0)
    return {**_cap(lots), "total_current_qty_kg": sum(by_crop.values()), "current_qty_kg_by_crop_id": by_crop, "data_sources": {
        "recorded_temp_c / recorded_rh": "manual entry by staff at intake (FarmGrow has no sensor integration)",
        "storage_life": "ESTIMATE derived from the verified crop reference and intake date — not an observation of spoilage"}}


async def t_alerts(ctx, **_):
    return {**_cap(await api(ctx, "GET", "/manager/alerts")), "alert_meanings": {
        "reading_out_of_range": "a MANUALLY recorded temperature is outside the CHAMBER's configured setpoint range (set by the manager), not a crop reference",
        "inspection_due": f"no inspection recorded for {INSPECTION_EVERY_DAYS}+ days",
        "storage_window_ending": "the ESTIMATED storage window from a verified reference ends within 7 days — inspect, do not assume spoilage",
        "booking_ending": "booking end date within 3 days — plan release"}}


async def t_storage_schedule(ctx, **_):
    lots = await api(ctx, "GET", "/manager/lots")
    bookings = {b["id"]: b for b in await api(ctx, "GET", "/manager/bookings")}
    rows = []
    chambers = {}
    for f in await api(ctx, "GET", "/manager/facilities"):
        for ch in f.get("chambers") or []:
            chambers[ch["id"]] = ch
    for lot in lots:
        last = lot.get("last_inspected_on") or lot["received_on"]
        review = date.fromisoformat(last) + timedelta(days=INSPECTION_EVERY_DAYS)
        b = bookings.get(lot["booking_id"], {})
        end = b.get("end_date")
        life = lot.get("storage_life") or {}
        rows.append(_strip({
            "lot_code": lot["lot_code"], "crop_id": lot["crop_id"], "owner": lot.get("owner_name"), "chamber": lot.get("chamber_name"),
            "current_qty_kg": lot["current_qty_kg"], "received_on": lot["received_on"],
            "last_inspection_or_intake": last, "next_quality_review_date": review.isoformat(),
            "quality_review_overdue": review < ctx.today,
            "booking_end_date": end, "days_until_release_due": (date.fromisoformat(end) - ctx.today).days if end else None,
            "condition_status": life.get("status"), "latest_condition_manual": life.get("latest_condition"),
            "recorded_temp_c_manual": lot.get("recorded_temp_c"), "recorded_rh_manual": lot.get("recorded_rh"),
            "chamber_setpoint_c": [chambers.get(lot["chamber_id"], {}).get("temp_c_min"), chambers.get(lot["chamber_id"], {}).get("temp_c_max")],
            "reference_temp_c": [life.get("reference_temp_c_min"), life.get("reference_temp_c_max")],
            "reference_rh_pct": [life.get("reference_rh_min"), life.get("reference_rh_max")],
            "estimated_storage_window_end": [life.get("earliest_end"), life.get("latest_end")],
            "reference_source": life.get("source_name"),
        }))
    return {**_cap(rows), "rules": {
        "next_quality_review_date": f"last inspection (or intake) + {INSPECTION_EVERY_DAYS} days — FarmGrow's review interval",
        "condition_status": "outside_reference_conditions means the latest MANUALLY recorded temp/RH or condition is outside the verified reference range",
        "estimated_storage_window_end": "ESTIMATE only. Never say produce has spoiled based on this; recommend an inspection instead."}}


# ---------------------------------------------------------------- drafts (validation only, never writes)
async def t_draft_requirement(ctx, **args):
    me = await api(ctx, "GET", "/me")
    if me.get("trader_verification") != "verified":
        raise ToolError("This trader account is not verified by an admin yet, so requirements cannot be posted.")
    try:
        r = RequirementIn(**args)
    except ValidationError as e:
        raise ToolError(f"Missing or invalid fields: {e.errors(include_url=False)}")
    if r.delivery_to < r.delivery_from or r.delivery_from < ctx.today:
        raise ToolError("Delivery window must start today or later and end on/after its start date.")
    payload = r.model_dump(mode="json")
    summary = [f"crop_id={r.crop_id}", f"{r.required_qty_kg:.0f} kg", f"delivery {r.delivery_from} → {r.delivery_to}",
               f"district_id={r.delivery_district_id}"]
    ctx.drafts.append({"kind": "requirement", "payload": payload, "summary": summary, "status": "pending"})
    return {"draft_created": True, "submitted": False, "payload": payload,
            "instruction": "Tell the user to review the draft card and press Confirm to post it. Nothing has been saved."}


async def t_draft_offer(ctx, **args):
    try:
        o = OfferIn(**args)
    except ValidationError as e:
        raise ToolError(f"Missing or invalid fields: {e.errors(include_url=False)}")
    if ctx.role == "farmer":
        if not o.requirement_id:
            raise ToolError("A farmer offer must reference the buyer requirement_id it responds to.")
        mine = {x["id"]: x for x in await api(ctx, "GET", "/listings/mine")}
        listing = mine.get(o.listing_id)
        if not listing or listing.get("status") != "active":
            raise ToolError("listing_id must be one of this farmer's own ACTIVE listings (see get_my_listings).")
        req = await api(ctx, "GET", f"/requirements/{_id(o.requirement_id, 'requirement_id')}")
        if req["crop_id"] != listing["crop_id"]:
            raise ToolError("The listing crop does not match the requirement crop.")
    else:
        listing = await api(ctx, "GET", f"/listings/{_id(o.listing_id, 'listing_id')}")
        if listing.get("status") != "active":
            raise ToolError("That listing is no longer active.")
    if o.qty_kg > (listing.get("available_qty_kg") or 0):
        raise ToolError(f"Quantity exceeds the listing's available {listing.get('available_qty_kg')} kg.")
    payload = o.model_dump(mode="json")
    summary = [f"listing {listing.get('id', '')[:8]} (crop_id={listing['crop_id']})", f"{o.qty_kg:.0f} kg @ ₹{o.price_per_qtl:.0f}/qtl"]
    ctx.drafts.append({"kind": "offer", "payload": payload, "summary": summary, "status": "pending"})
    return {"draft_created": True, "submitted": False, "payload": payload,
            "instruction": "Tell the user to review the draft card and press Confirm to send it. Nothing has been sent."}


# ---------------------------------------------------------------- registry
def _p(props: dict, required: list[str] | None = None) -> dict:
    return {"type": "object", "properties": props, "required": required or []}


CROP = {"type": "integer", "description": "crop id from the reference list in the system prompt"}
DIST = {"type": "integer", "description": "district id from the reference list"}
DATE = {"type": "string", "description": "YYYY-MM-DD"}
SELLSTORE = _p({
    "qty_qtl": {"type": "number"}, "price_now_per_qtl": {"type": "number"},
    "assumed_future_price_per_qtl": {"type": "number", "description": "the USER's own assumption; ask for it, never invent"},
    "storage_months": {"type": "number"}, "storage_rate_per_qtl_month": {"type": "number"},
    "storage_rate_per_tonne_month": {"type": "number", "description": "use instead of per-qtl rate when taken from a facility"},
    "transport_cost": {"type": "number"}, "handling_cost": {"type": "number"}, "wastage_pct": {"type": "number"},
}, ["qty_qtl", "price_now_per_qtl", "assumed_future_price_per_qtl", "storage_months"])

Tool = tuple[str, str, dict, Callable[..., Awaitable[Any]], tuple[str, ...]]
F, T, M = "farmer", "trader", "storage_manager"
TOOLS: list[Tool] = [
    ("get_my_dashboard", "Counts of the user's active items (listings, offers, matches, bookings).", _p({}), t_dashboard, (F, T)),
    ("get_my_notifications", "The user's recent notifications and pending-action alerts.", _p({"unread_only": {"type": "boolean"}}), t_notifications, (F, T, M)),
    ("get_my_offers", "Offers/negotiations the user is party to, with latest terms and whose turn it is.", _p({"status": {"type": "string", "enum": ["pending", "countered", "accepted", "rejected", "withdrawn", "expired"]}}), t_offers, (F, T)),
    ("get_offer_details", "Full negotiation history of one offer.", _p({"offer_id": {"type": "string"}}, ["offer_id"]), t_offer, (F, T)),
    ("get_my_deals", "Agreed orders/deals with delivery dates.", _p({}), t_deals, (F, T)),
    ("get_crop_reference", "VERIFIED agronomic reference for a crop: crop duration, maturity indicators, storage temperature/humidity, storage life range, source.", _p({"crop_id": CROP}, ["crop_id"]), t_crop_reference, (F, T, M)),
    ("get_market_prices", "Source-labelled market prices (Agmarknet/admin-entered/demo).", _p({"crop_id": CROP}), t_prices, (F, T)),
    ("find_storage_facilities", "Approved cold-storage facilities with available capacity for dates.", _p({"district_id": DIST, "start": DATE, "end": DATE, "min_available_kg": {"type": "number"}}), t_storage_facilities, (F, T)),
    ("get_my_storage", "The user's own storage booking requests and produce in storage.", _p({}), t_my_storage, (F, T)),
    ("calculate_sell_vs_store", "Deterministic sell-now vs store-and-sell-later estimate. All inputs must come from the user or their records.", SELLSTORE, t_sell_vs_store, (F,)),
    ("get_my_harvest_plans", "The farmer's crop plans / harvest declarations with expected dates and days remaining.", _p({}), t_my_plans, (F,)),
    ("get_my_listings", "The farmer's harvest listings (available produce).", _p({}), t_my_listings, (F,)),
    ("find_buyer_requirements", "Open buyer requirements from verified traders.", _p({"crop_id": CROP, "collective": {"type": "boolean"}}), t_buyer_requirements, (F,)),
    ("match_buyers_for_listing", "Ranked buyer requirements for one of the farmer's listings, with score breakdown.", _p({"listing_id": {"type": "string"}}, ["listing_id"]), t_buyers_for_listing, (F,)),
    ("get_collective_orders", "Collective supply pools (farmer: joined + open to join; trader: own), with committed vs interested supply.", _p({}), t_pools, (F, T)),
    ("get_collective_order", "One collective pool in detail.", _p({"pool_id": {"type": "string"}}, ["pool_id"]), t_pool, (F, T)),
    ("draft_offer", "VALIDATE and prepare an offer for the user to confirm (does NOT send). Farmer: requirement_id + own listing_id. Trader: listing_id (+ optional own requirement_id).",
     _p({"listing_id": {"type": "string"}, "requirement_id": {"type": "string"}, "qty_kg": {"type": "number"}, "price_per_qtl": {"type": "number"},
         "delivery_date": DATE, "message": {"type": "string"}}, ["listing_id", "qty_kg", "price_per_qtl"]), t_draft_offer, (F, T)),
    ("get_my_requirements", "The trader's own buyer requirements.", _p({}), t_my_requirements, (T,)),
    ("get_requirement", "One buyer requirement.", _p({"requirement_id": {"type": "string"}}, ["requirement_id"]), t_requirement, (T,)),
    ("match_supply_for_requirement", "Ranked farmer listings and expected harvests for one of the trader's requirements, with score breakdown and totals.", _p({"requirement_id": {"type": "string"}}, ["requirement_id"]), t_supply_for_requirement, (T,)),
    ("find_harvest_listings", "Browse active farmer harvest listings with filters.", _p({"crop_id": CROP, "district_id": DIST, "min_qty_kg": {"type": "number"}, "available_by": DATE, "grade": {"type": "string"}}), t_find_listings, (T,)),
    ("find_upcoming_harvests", "Expected (not yet harvested) crop plans farmers shared with buyers.", _p({"crop_id": CROP, "district_id": DIST}), t_upcoming_harvests, (T,)),
    ("get_procurement_summary", "Deterministic summary: offers by status, offers awaiting response, deliveries in next 14 days / past due, contracted vs remaining per requirement, pool coverage and warnings.", _p({}), t_procurement, (T,)),
    ("draft_buyer_requirement", "VALIDATE and prepare a new buyer requirement for the trader to confirm (does NOT post). Ask for any missing required field first.",
     _p({"crop_id": CROP, "variety": {"type": "string"}, "grade": {"type": "string", "enum": ["A", "B", "C", "FAQ"]}, "required_qty_kg": {"type": "number"},
         "min_contribution_kg": {"type": "number"}, "target_price_per_qtl": {"type": "number"}, "price_negotiable": {"type": "boolean"},
         "delivery_district_id": DIST, "delivery_from": DATE, "delivery_to": DATE, "allow_collective": {"type": "boolean"}, "notes": {"type": "string"}},
        ["crop_id", "required_qty_kg", "delivery_district_id", "delivery_from", "delivery_to"]), t_draft_requirement, (T,)),
    ("get_capacity_summary", "Manager's facilities with total, reserved, occupied and available capacity, pending bookings, active lots, open alerts.", _p({}), t_capacity, (M,)),
    ("get_booking_requests", "Bookings at the manager's facilities.", _p({"status": {"type": "string", "enum": ["requested", "approved", "active", "rejected", "completed", "cancelled"]}}), t_bookings, (M,)),
    ("get_active_storage", "Produce lots currently in the manager's facilities with recorded conditions and estimated storage window.", _p({}), t_active_storage, (M,)),
    ("get_storage_alerts", "Open storage alerts (inspection due, readings out of range, window ending, booking ending).", _p({}), t_alerts, (M,)),
    ("get_storage_schedule", "Deterministic per-lot schedule: next quality review date, overdue reviews, release due dates, condition vs verified reference.", _p({}), t_storage_schedule, (M,)),
]


def tools_for(role: str) -> list[dict]:
    return [{"type": "function", "function": {"name": n, "description": d, "parameters": p}} for n, d, p, _, roles in TOOLS if role in roles]


def _fit(res: Any) -> str:
    """Serialize within MAX_CHARS while staying valid JSON: drop whole list items (never cut mid-record)."""
    dump = lambda o: json.dumps(o, default=str, ensure_ascii=False)  # noqa: E731
    text = dump(res)
    if len(text) <= MAX_CHARS:
        return text
    if isinstance(res, dict) and isinstance(res.get("items"), list):
        items = res["items"]
        while items and len(text) > MAX_CHARS:
            items = items[: max(0, len(items) * 3 // 4)] if len(items) > 1 else []
            text = dump({**res, "items": items, "truncated_to": len(items),
                         "truncation_note": "Only the first items are shown; ask the user to narrow the request (e.g. by status or crop)."})
        if len(text) <= MAX_CHARS:
            return text
    return dump({"error": "Result too large to show; ask the user to narrow the request (e.g. by status or crop)."})


async def dispatch(ctx: Ctx, name: str, args: dict) -> str:
    entry = next((t for t in TOOLS if t[0] == name), None)
    if not entry or ctx.role not in entry[4]:
        return json.dumps({"error": f"Tool {name} is not available for role {ctx.role}"})
    ctx.tools_used.append(name)
    try:
        return _fit(_strip(await entry[3](ctx, **(args or {}))))
    except ToolError as e:
        return json.dumps({"error": str(e)})
    except TypeError as e:
        return json.dumps({"error": f"Bad arguments: {e}"})
