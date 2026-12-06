# FarmGrow — living spec

Maharashtra harvest-coordination marketplace (English + Marathi). FastAPI + PostgreSQL (SQLAlchemy async,
Alembic migrations in backend/alembic; PostgreSQL is supervised in preview) + React/TS/Vite/Tailwind/shadcn. All endpoints under /api.

## Public website (Phase 1)
- `/` is an editorial, responsive FarmGrow public site. It retains real Clerk sign-up/sign-in links, existing language and public-price integrations, and isolated role demo sessions for farmer, trader and cold-storage manager.
- The Voice AI area is explicitly a visual, non-submitting concept preview; the existing in-app assistant remains the current functional assistant.

## Evidence and reminders (Phase 4)
- Crop guidance and maturity estimates only use `verified` crop-reference records. Each version keeps crop/variety, citation, handling notes, reliability label and last-reviewed date; crops without a supported verified Indian-extension source return an explicit unavailable result.
- The daily Asia/Kolkata cron sends T-30, T-7, T-2 and harvest-day reminders, records storage review/release alerts, and notifies both facility manager and booking requester. A storage-window alert is an inspection recommendation, never an automatic spoilage decision. Admins can simulate the same persisted job through `/api/admin/jobs/test-daily`.

## Trader GSTIN verification boundary (Phase 6)
- Trader onboarding requires a GSTIN and validates its India GSTIN structure/checksum. A valid checksum remains `pending`; it is never treated as registration verification.
- No authorized GST provider is configured. The rate-limited retry endpoint records an `unable_to_verify` exception with provider-neutral metadata and informs admins only for exceptions. A future authorized GSP/ASP must replace this boundary before any automatic `verified` or `inactive` state is produced.

## Roles & access
- farmer, trader (must be admin-verified before posting requirements / sending offers), storage_manager, admin.
- Real login: Clerk email + password → /onboarding (role-specific fields; extra fields stored in users.details JSON).
- Demo login: POST /api/demo/login → HS256 token for a seeded `is_demo` user; header `Authorization: Demo <token>`.
  lib/authz.current_member resolves either. Demo and real data are isolated: browse queries use
  routers/demo.same_world(); cross-world actions (offer on listing, pool interest, storage booking) blocked by guard_demo (403).
  Records created by demo users get is_demo=True.

## Main data
users(+details), farmer_profiles, trader_profiles, crops/districts/markets, crop storage references,
harvest_declarations, harvest_listings, buyer_requirements, offers + offer_revisions, deals,
collective_pools + pool_contributions, storage_facilities/chambers/bookings/lots/movements/alerts,
market_prices (source-labelled), notifications, assistant_messages.

## Key flows
- Farmer: declare harvest plan, list harvest, browse buyer requirements, respond with an offer (must link one of
  their own active listings of the same crop — the offer dialog offers "Create a {crop} listing" inline when none),
  join collective orders, accept/reject/counter offers, request cold-storage booking, Sell vs Store calculator
  (POST /api/calc/sell-vs-store, deterministic lib/calc.py, shared with the AI), AI assistant (see below), profile.
- Trader: post requirements (optionally collective), find harvest (listings + upcoming declarations), send offers,
  negotiate, orders/deals, collective pools on own requirements, messages = notifications, business profile.
- Storage manager: facilities & pricing, approve/reject bookings, intake/release lots, inspections, alerts.
  Capacity = confirmed bookings + actual inventory (lib/capacity.py).
- Admin: verify traders/facilities, users, crop reference data, prices.
- Daily cron (.emergent/crons.yml → POST /api/cron/daily): harvest reminders, storage alerts, offer expiry.

## Seed
`cd backend && python seed.py` — reference data + demo world (5 farmers, 3 traders, 2 facilities, listings,
requirements, collective pool, offers/negotiations, booking request, notifications), idempotent.

## AI assistant (routers/assistant.py + lib/ai_tools.py)
- Persistent floating text assistant for farmers, traders and storage managers; POST `/api/assistant/chat` streams SSE (`delta` / `tool` / `done{message_id}` / `error`) through Groq `openai/gpt-oss-20b` using `GROQ_API_KEY`. Voice is intentionally disabled; users have a Marathi/English text fallback at all times.
- Role-specific read-only tools (farmer / trader / storage_manager; admin has none). Each tool calls FarmGrow's own REST API
  in-process with the caller's Authorization header → same RBAC, ownership and demo/real isolation as the UI.
- Deterministic server-side numbers: sell vs store, pool supply (committed vs interested vs remaining), requirement coverage,
  booking totals, inventory totals, next quality review (last inspection/intake + 7 days), release due dates.
- Draft tools (draft_buyer_requirement, draft_offer) only validate and return a draft → UI card → user presses Confirm →
  normal POST /requirements or /offers; PATCH /api/assistant/messages/{id}/drafts/{idx} records submitted/discarded.
- assistant_messages.meta = {tools: [...], drafts: [...]}.
- Crop references: only `status=verified` entries are used. Cited Indian-extension records are seeded for the supported
  Onion/Bhima Super, Onion/Bhima Shakti and Potato/Kufri Chipsona-3 cases; unsupported crop/variety questions must return unavailable.
- Temperatures/RH are manual entries (no sensors). reading_out_of_range alerts compare against the chamber setpoint.
- Tests: tests/test_ai_tools.py (20 deterministic), tests/ai_scenarios.py (live LLM scenario runner).
- Demo storage activity seeded via API: python seed_storage_demo.py (idempotent).
