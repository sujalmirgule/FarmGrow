# FarmGrow — living spec

Maharashtra harvest-coordination marketplace (English + Marathi). FastAPI + PostgreSQL (SQLAlchemy async,
Alembic migrations in backend/alembic) + React/TS/Vite/Tailwind/shadcn. All endpoints under /api.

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
  (all inputs user-entered; future price labelled as assumption), AI assistant (/api/assistant/chat, SSE, gpt-5.4,
  never gives prices/expiry), profile.
- Trader: post requirements (optionally collective), find harvest (listings + upcoming declarations), send offers,
  negotiate, orders/deals, collective pools on own requirements, messages = notifications, business profile.
- Storage manager: facilities & pricing, approve/reject bookings, intake/release lots, inspections, alerts.
  Capacity = confirmed bookings + actual inventory (lib/capacity.py).
- Admin: verify traders/facilities, users, crop reference data, prices.
- Daily cron (.emergent/crons.yml → POST /api/cron/daily): harvest reminders, storage alerts, offer expiry.

## Seed
`cd backend && python seed.py` — reference data + demo world (5 farmers, 3 traders, 2 facilities, listings,
requirements, collective pool, offers/negotiations, booking request, notifications), idempotent.
