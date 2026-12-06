# FarmGrow — living spec

Maharashtra harvest-coordination marketplace (English + Marathi). FastAPI + PostgreSQL (SQLAlchemy async,
Alembic migrations in backend/alembic) + React/TS/Vite/Tailwind/shadcn. All endpoints under /api. The secure
`DATABASE_URL` may use a standard `postgres://` or `postgresql://` scheme, including `sslmode` and `channel_binding`; backend/lib/db.py normalizes it to asyncpg-compatible settings.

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
notifications, assistant_messages. Market-price feeds and pages are removed from the active application.

## Key flows
- Farmer: declare harvest plan, list harvest, browse buyer requirements, respond with an offer (must link one of
  their own active listings of the same crop — the offer dialog offers "Create a {crop} listing" inline when none),
  join collective orders, accept/reject/counter offers, request cold-storage booking, Sell vs Store calculator
  (POST /api/calc/sell-vs-store, deterministic lib/calc.py, shared with the AI), AI assistant (see below), profile.
- Trader: post requirements (optionally collective), find harvest (listings + upcoming declarations), send offers,
  negotiate, orders/deals, collective pools on own requirements, messages = notifications, business profile.
- Storage manager: facilities & pricing, approve/reject bookings, intake/release lots, inspections, alerts.
  Capacity = confirmed bookings + actual inventory (lib/capacity.py).
- Admin: verify traders/facilities, users, crop reference data.
- Daily cron (.emergent/crons.yml → POST /api/cron/daily): harvest reminders, storage alerts, offer expiry.

## Seed
`cd backend && python seed.py` — reference data + demo world (5 farmers, 3 traders, 2 facilities, listings,
requirements, collective pool, offers/negotiations, booking request, notifications), idempotent.

## AI assistant (routers/assistant.py + lib/ai_tools.py)
- POST /api/assistant/chat (SSE: delta / tool / done{message_id} / error), gpt-5.4 via Emergent LLM key with function calling.
- Role-specific read-only tools (farmer / trader / storage_manager; admin has none). Each tool calls FarmGrow's own REST API
  in-process with the caller's Authorization header → same RBAC, ownership and demo/real isolation as the UI.
- Deterministic server-side numbers: sell vs store, pool supply (committed vs interested vs remaining), requirement coverage,
  booking totals, inventory totals, next quality review (last inspection/intake + 7 days), release due dates.
- Draft tools (draft_buyer_requirement, draft_offer) only validate and return a draft → UI card → user presses Confirm →
  normal POST /requirements or /offers; PATCH /api/assistant/messages/{id}/drafts/{idx} records submitted/discarded.
- assistant_messages.meta = {tools: [...], drafts: [...]}.
- Crop references: only status=verified are used. All 9 seeded USDA-HB66 references are intentionally still DRAFT
  (owner decision) → AI and storage alerts report "no verified reference".
- Temperatures/RH are manual entries (no sensors). reading_out_of_range alerts compare against the chamber setpoint.
- Tests: tests/test_ai_tools.py (20 deterministic), tests/ai_scenarios.py (live LLM scenario runner).
- Demo storage activity seeded via API: python seed_storage_demo.py (idempotent).
