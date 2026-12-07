# FarmGrow — Historical Technical Implementation Plan (v1)

This is an archived proposal. Its market-price sections are superseded: the active FarmGrow application does not expose market-price pages, APIs, AI tools, or admin entry. The role specifications in `docs/` define the current MVP scope.

Status: **PROPOSAL ONLY. No application code has been written.**
Region: Maharashtra, India · Languages: English + Marathi · Form factor: responsive web (mobile → desktop)

---

## 0. Decisions captured so far

| Topic | Decision |
|---|---|
| Frontend | React 19 + TypeScript (strict), Vite, Tailwind CSS v4, shadcn/ui, TanStack Query, react-router |
| Backend | Python 3 + FastAPI, REST, Pydantic v2 |
| Database | **PostgreSQL** + **SQLAlchemy 2.0 (async, asyncpg)** + **Alembic**. Not changed. |
| DB hosting | Dev/preview: PostgreSQL. Live: a hosted Postgres you provide (Neon / Supabase / AWS RDS), passed in as a `DATABASE_URL` secret |
| Sign-in | Email + password through Emergent-managed Clerk. Clerk handles sign-up, password hashing, reset and sessions, so you need no keys. Roles and permissions live in **our** Postgres. |
| AI Assistant | Emergent Universal LLM key, with answers grounded in tool calls to our own database |
| Market prices | Agmarknet (data.gov.in) plus admin-entered verified prices. Every price shows its source and last-updated date. |
| Notifications | Phase 1: in-app and email (Emergent-managed email). SMS/WhatsApp: optional later phase. |
| Demo data | Realistic, with `is_demo = true` on each record and a visible "Demo data" badge in the UI |

### Template note (no silent stack change)
The starter template in this workspace ships with MongoDB (motor). As part of Phase 0 I will **replace** that data layer with PostgreSQL + SQLAlchemy + Alembic, removing `lib/db.py` motor usage. MongoDB will not be used by FarmGrow.

---

## 1. Requirements analysis

### 1.1 Actors and goals
| Role | Primary goals |
|---|---|
| **Farmer** | Plan crops, declare expected harvests early, list harvests, respond to buyer requirements (alone or collectively), negotiate offers, find and book cold storage, decide sell vs store, get reminders, use the AI assistant in Marathi |
| **Trader / Buyer** | Post requirements (crop, grade, qty, window, place), discover matching supply (including future harvests), negotiate, accept collective pools |
| **Cold Storage Manager** | List facilities, chambers, capacity and pricing; approve or reject bookings; record intake and release; run inspections; respond to alerts |
| **Admin** | Verify traders and facilities, maintain crop reference data and verified prices, monitor activity, moderate, resolve disputes (record-keeping only), manage users and roles |

### 1.2 Business rules → technical enforcement
| # | Rule | How the system enforces it |
|---|---|---|
| R1 | Many farmers contribute to one buyer requirement | `collective_pools` (1 per requirement) → many `pool_contributions` (per farmer, own quantity) |
| R2 | Expression of interest ≠ commitment | Contribution state machine: `interested → invited_to_commit → committed → buyer_accepted → fulfilled`. Only an explicit farmer action moves a contribution to `committed`, and only `committed` and later count toward fill. No background job changes state automatically. |
| R3 | Storage bookings need manager approval | Booking starts `requested`. Only the facility's manager (or an admin) can move it to `approved` or `rejected`. Capacity is re-checked inside the approval transaction. |
| R4 | Capacity calculated consistently | One server-side **capacity service** is the only place the formula lives (§3.6). Listings, dashboards, approvals and alerts all call it. Row locks (`SELECT … FOR UPDATE` on the chamber) prevent double-booking. |
| R5 | AI must not invent prices, maturity or expiry dates | The AI gets data **only through tools** that read verified DB tables. The system prompt forbids stating unsourced figures. Answers render source chips. If a tool returns no data, the AI says "not available". |
| R6 | Storage recommendations use reliable crop reference data | `crop_reference_data` is versioned, has a required citation (source name, URL, publication), and needs admin verification. Only `status = verified` rows are shown or used. |
| R7 | Sell vs Store separates assumptions from estimates | Each input is stored as `{value, origin}` where origin is `user_entered`, `prefilled_market_price(source, date)` or `prefilled_facility_rate`. Outputs are labelled "Calculated estimate" and show the formula step by step. |
| R8 | FarmGrow coordinates; it does not guarantee payment or delivery | Deals are records of agreement only. A disclaimer appears on offers, deals and pools, and users must accept it in the terms. No escrow or payment flow. |
| R9 | Harvest reminders | A daily scheduled job notifies farmers at T-14, T-7 and T-2 days before `expected_harvest_from` |
| R10 | Reservations tracked separately from received inventory | `storage_bookings` (reservation) and `storage_lots` plus `storage_movements` (physical stock) are separate tables. A booking can be approved with 0 received. |
| R11 | Prices show source and last-updated date | `market_prices.source`, `price_date` and `fetched_at` are mandatory and shown in every price UI element |

### 1.3 Non-functional
- **i18n**: every UI string in en/mr resource files. DB reference names have `name_en` and `name_mr`. Notifications are stored as template key + params and rendered in the user's language.
- **Units**: quantities stored canonically in **kg** (`NUMERIC(14,2)`), shown as quintal for trade and tonne for storage. Money in INR `NUMERIC(14,2)`. This avoids quintal/tonne mix-ups.
- **Time**: stored in UTC. "Today" and reminders use `Asia/Kolkata`.
- **Accessibility**: WCAG 2.1 AA, keyboard navigation, 44px touch targets, high-contrast palette, Devanagari-friendly typography.
- **Low bandwidth**: paginated lists, light pages, no heavy media in Phase 1.

---

## 2. Architecture

```
┌──────────────────── Browser (mobile / tablet / desktop) ────────────────────┐
│ React + TS + Vite · Tailwind + shadcn/ui · TanStack Query · react-i18next     │
│ Clerk React SDK (sign-in UI) · role-based route guards (UI only)              │
└──────────────────────────────┬───────────────────────────────────────────────┘
                               │ HTTPS  /api/*  (Bearer = Clerk session token)
┌──────────────────────────────▼───────────────────────────────────────────────┐
│ FastAPI (async)                                                              │
│  ├─ auth: verify Clerk JWT → load user + role from Postgres (current_member) │
│  ├─ routers/ (one per module, §4)                                            │
│  ├─ services/ (domain logic: capacity, matching, pools, sell_store, ai)      │
│  ├─ repositories via SQLAlchemy 2.0 AsyncSession                              │
│  ├─ jobs/ (cron webhooks: reminders, alerts, price ingestion, expiry)        │
│  └─ integrations/ (agmarknet, email, llm)                                    │
└───────┬─────────────────────┬────────────────────┬───────────────────────────┘
        │                     │                    │
   PostgreSQL           Emergent LLM key      Emergent email (Resend)
 (Alembic migrations)   (tool-calling)        data.gov.in Agmarknet API
```

### Backend layout
```
backend/
  server.py              app + api_router (/api) + include_router last
  core/config.py         env settings (DATABASE_URL, …)
  core/db.py             async engine, sessionmaker, get_session dependency
  core/auth.py           Clerk verify + current_member + require_role
  models/                SQLAlchemy ORM models (one file per domain)
  schemas/               Pydantic v2 request/response models
  routers/               auth, users, reference, farmer, harvest, requirements,
                         matching, offers, collective, storage, bookings,
                         inventory, prices, sell_store, ai, notifications, admin, jobs
  services/              capacity.py, matching.py, pools.py, sell_store.py,
                         notifications.py, ai_tools.py, agmarknet.py
  alembic/ + alembic.ini migrations
  seed/                  Maharashtra districts, APMC markets, crops (en/mr), demo data
```

### Frontend layout
```
frontend/src/
  i18n/{en,mr}/*.json    namespaced translations
  lib/api.ts             typed fetch (existing) + Clerk token attach
  types/                 TS interfaces mirroring every Pydantic schema
  layouts/               AppShell (sidebar on desktop, bottom nav on mobile)
  pages/farmer/*  pages/trader/*  pages/storage/*  pages/admin/*  pages/shared/*
  components/            domain components (PriceTag with source, CapacityBar, …)
```

### Key technical choices
- **Async SQLAlchemy 2.0** with typed `Mapped[]` columns, UUID primary keys, Postgres enums through `sqlalchemy.Enum` (native) and `JSONB` for score breakdowns and calculator inputs.
- **Alembic** autogenerate plus manual review. Every schema change is a migration, and the app does no runtime `create_all`.
- **State machines** in service functions with an allowed-transition table. Each transition writes an `audit_logs` row.
- **Scheduled work** runs on the platform cron (`.emergent/crons.yml`) calling `/api/jobs/*` endpoints protected by a bearer secret. There is no in-process scheduler. Jobs are idempotent.
- **Matching** is deterministic and rule-based (not AI), so it can be explained and tested.

---

## 3. Database design (PostgreSQL)

Conventions: `id UUID PK`, `created_at / updated_at timestamptz`, soft delete via `status` where relevant, `is_demo BOOLEAN DEFAULT false` on user-visible business tables. FK = foreign key.

### 3.1 Identity and profiles
| Table | Key columns | Notes |
|---|---|---|
| `users` | id, clerk_user_id (unique), email, full_name, phone, role (`farmer`,`trader`,`storage_manager`,`admin`), preferred_language (`en`,`mr`), status (`active`,`pending_verification`,`suspended`), district_id FK, env, onboarded_at | Role is chosen at onboarding (farmer, trader or manager). Admin comes only from `ADMIN_EMAIL` or promotion by another admin. |
| `farmer_profiles` | user_id PK/FK, village, taluka, district_id, total_land_acres, fpo_name | No Aadhaar stored |
| `trader_profiles` | user_id PK/FK, business_name, gstin, apmc_license_no, verification_status, verified_by, verified_at | Can post requirements only when verified (configurable) |
| `farm_plots` | id, farmer_id FK, name, area_acres, village, district_id, irrigation_type | |

### 3.2 Reference data (seeded and admin-maintained)
| Table | Key columns |
|---|---|
| `districts` | id, code, name_en, name_mr, state (`MH`) — the 36 Maharashtra districts |
| `markets` | id, name_en, name_mr, district_id, agmarknet_market_name — the APMC mandis |
| `crops` | id, name_en, name_mr, category, agmarknet_commodity_name, default_trade_unit |
| `crop_varieties` | id, crop_id, name_en, name_mr |
| `crop_reference_data` | id, crop_id, variety_id NULL, crop_duration_days_min/max, maturity_indicators_en/mr, storage_temp_c_min/max, storage_rh_min/max, storage_life_days_min/max, chilling_sensitive, ethylene_sensitive, notes_en/mr, **source_name, source_url, source_citation (required)**, version, status (`draft`,`verified`,`retired`), verified_by, verified_at |

### 3.3 Planning and supply
| Table | Key columns | Relationships |
|---|---|---|
| `crop_plans` | id, farmer_id, plot_id, crop_id, variety_id, area_acres, sowing_date, status (`planned`,`sown`,`harvested`,`abandoned`) | farmer 1—N plans |
| `harvest_declarations` | id, farmer_id, crop_plan_id NULL, crop_id, variety_id, expected_qty_kg, expected_harvest_from, expected_harvest_to, expected_grade, status (`declared`,`ready`,`harvested`,`listed`,`cancelled`), visible_to_buyers bool | Dates are **farmer-entered**. A reference window from `crop_reference_data` is shown next to them, labelled as guidance. |
| `harvest_listings` | id, farmer_id, declaration_id NULL, crop_id, variety_id, grade, total_qty_kg, asking_price_inr_per_qtl NULL, negotiable, available_from, available_to, district_id, pickup_location, status (`draft`,`active`,`partially_committed`,`sold_out`,`withdrawn`,`expired`) | Available qty is **derived**: total − committed (deals + pool commitments) |

### 3.4 Demand, matching, offers
| Table | Key columns |
|---|---|
| `buyer_requirements` | id, trader_id, crop_id, variety_id NULL, grade, required_qty_kg, min_contribution_kg, target_price_inr_per_qtl NULL, price_negotiable, delivery_district_id, delivery_market_id NULL, delivery_from, delivery_to, allow_collective bool, status (`open`,`filling`,`fully_committed`,`closed`,`cancelled`,`expired`), expires_at |
| `matches` | id, requirement_id, listing_id NULL, declaration_id NULL, score, score_breakdown JSONB (crop, variety, grade, distance, date-overlap, qty), status (`suggested`,`dismissed`,`acted`), computed_at — unique(requirement, listing/declaration) |
| `offers` | id, requirement_id NULL, listing_id NULL, farmer_id, trader_id, crop_id, status (`pending`,`countered`,`accepted`,`rejected`,`withdrawn`,`expired`), current_revision_no, last_actor_id, expires_at |
| `offer_revisions` | id, offer_id, revision_no, proposed_by, qty_kg, price_inr_per_qtl, delivery_date, terms_text, message, created_at — **immutable negotiation history** |
| `deals` | id, source_type (`offer`,`pool`), offer_id NULL, pool_id NULL, farmer_id, trader_id, crop_id, qty_kg, price_inr_per_qtl, delivery_date, status (`confirmed`,`in_fulfilment`,`completed`,`cancelled`,`disputed`), disclaimer_accepted_at |

An offer is accepted only when the counter-party accepts the **latest** revision. Acceptance creates a `deal` and reduces the listing's available quantity in the same transaction.

### 3.5 Collective supply
| Table | Key columns |
|---|---|
| `collective_pools` | id, requirement_id (unique), target_qty_kg, min_contribution_kg, commit_deadline, status (`forming`,`target_reached`,`locked`,`buyer_confirmed`,`completed`,`cancelled`) |
| `pool_contributions` | id, pool_id, farmer_id, listing_id NULL, declaration_id NULL, qty_kg, status (`interested`,`invited_to_commit`,`committed`,`buyer_accepted`,`fulfilled`,`withdrawn`,`declined`,`rejected_by_buyer`), interested_at, committed_at, commitment_ack_text — unique(pool, farmer) |
| `pool_events` | id, pool_id, contribution_id NULL, actor_id, event, payload JSONB, at |

**Pool rules**
- Interest and commitment are separate. The fill bar shows **Committed** (solid) and **Interested** (hatched) separately.
- The trader invites interested farmers to commit. Each farmer confirms with an explicit checkbox and acknowledgement. Commitment is blocked if it would push committed qty past target (+ configurable tolerance, default 0%). This runs under a row lock on the pool.
- When committed qty reaches the target, the pool becomes `target_reached` and the trader confirms. Confirmation creates one `deal` per contribution, so each farmer has their own price, qty and record.
- A farmer can withdraw before `buyer_confirmed`. After that, withdrawal is recorded as cancelling the deal.

### 3.6 Cold storage
| Table | Key columns |
|---|---|
| `storage_facilities` | id, manager_id FK users, name, address, district_id, lat, lng, facility_type (`cold`,`ambient`,`controlled_atmosphere`), certifications, contact_phone, status (`pending_approval`,`approved`,`suspended`) |
| `storage_chambers` | id, facility_id, name, capacity_kg, temp_c_min/max, rh_min/max, status (`active`,`maintenance`) |
| `storage_rates` | id, facility_id, chamber_id NULL, crop_id NULL, rate_inr_per_tonne_per_month, min_duration_days, handling_inr_per_tonne, effective_from, effective_to |
| `storage_bookings` | id, facility_id, chamber_id, requester_id (farmer or trader), crop_id, qty_kg, start_date, end_date, rate_snapshot JSONB, estimated_cost_inr, status (`requested`,`approved`,`rejected`,`cancelled`,`active`,`completed`,`no_show`), decision_note, decided_by, decided_at |
| `storage_lots` | id, booking_id, chamber_id, crop_id, lot_code, received_qty_kg, current_qty_kg, received_at, intake_condition, reference_data_id (version used), expected_storage_life_end (computed from **verified** reference data, labelled with source), status (`in_storage`,`partially_released`,`released`) |
| `storage_movements` | id, lot_id, type (`inbound`,`outbound`,`adjustment`,`loss`), qty_kg, at, recorded_by, note |
| `inspections` | id, facility_id, chamber_id NULL, lot_id NULL, scheduled_for, completed_at, recorded_by, temp_c, rh, condition (`good`,`watch`,`poor`), notes, status (`scheduled`,`done`,`missed`) |
| `storage_alerts` | id, facility_id, lot_id NULL, booking_id NULL, type (`storage_life_nearing`,`inspection_due`,`inspection_overdue`,`booking_end_nearing`,`capacity_high`,`reading_out_of_range`), severity, due_at, resolved_at, resolved_by — unique(type, lot/booking, due_at) for idempotency |

**Capacity formula (single source of truth in `services/capacity.py`):**
```
For chamber c and each day d in [start, end):
  occupied(d)  = Σ current_qty_kg of lots in c with status in_storage/partially_released
                 (projected: lots whose booking end_date > d)
  reserved(d)  = Σ over APPROVED bookings in c overlapping d of
                 max(0, booking.qty_kg − Σ received_qty_kg for that booking)
  committed(d) = occupied(d) + reserved(d)
available(c, start, end) = capacity_kg − max_d committed(d)
pending_demand(c, range) = Σ qty of REQUESTED bookings overlapping range  (shown, never deducted)
```
Approval runs `SELECT … FOR UPDATE` on the chamber, recomputes `available`, and rejects with 409 if `qty > available`. Dashboards show **Capacity / Occupied / Reserved / Available / Pending requests** as separate numbers.

### 3.7 Prices and Sell vs Store
| Table | Key columns |
|---|---|
| `market_prices` | id, crop_id, variety_text, market_id, price_date, min/max/modal_inr_per_qtl, source (`agmarknet`,`admin_verified`,`demo`), source_ref, fetched_at, entered_by NULL, verified_by NULL — unique(crop, market, variety_text, price_date, source) |
| `price_ingestion_runs` | id, started_at, finished_at, status, records_upserted, error_text |
| `sell_store_scenarios` | id, user_id, crop_id, qty_kg, inputs JSONB (each `{value, unit, origin, source?, as_of?}`), results JSONB, calc_version, created_at |

**Sell vs Store calculation (deterministic, shown step by step):**
```
Sell now   = qty_qtl × current_price − (transport_now + commission% × gross + handling)
Store then = qty_qtl × (1 − loss%) × expected_future_price            ← expected price is ALWAYS user-entered
             − storage_rate × tonnes × months − handling_in/out − transport_later
             − commission% × gross_later − interest_cost (optional: opportunity cost on sell-now value)
Difference = Store then − Sell now ; Break-even future price = solved analytically
```
The UI shows inputs grouped as "Your assumptions" vs "Pre-filled from data (source, date)" and outputs as "Calculated estimate". There is no prediction of future prices.

### 3.8 Notifications, AI, audit
| Table | Key columns |
|---|---|
| `notifications` | id, user_id, type, template_key, params JSONB, link_path, read_at, email_status (`not_applicable`,`queued`,`sent`,`failed`), created_at |
| `notification_preferences` | user_id, type, in_app bool, email bool |
| `ai_conversations` | id, user_id, language, title, created_at |
| `ai_messages` | id, conversation_id, role, content, tool_calls JSONB, citations JSONB, created_at |
| `audit_logs` | id, actor_id, action, entity_type, entity_id, before JSONB, after JSONB, at |

### 3.9 Relationship summary (ER outline)
```
users 1─1 farmer_profiles | trader_profiles ;  users(manager) 1─N storage_facilities 1─N storage_chambers
farmer 1─N farm_plots 1─N crop_plans 1─N harvest_declarations 0..1─N harvest_listings
trader 1─N buyer_requirements 1─0..1 collective_pools 1─N pool_contributions N─1 farmer
buyer_requirements 1─N matches N─1 (listing | declaration)
offers 1─N offer_revisions ; offers 1─0..1 deals ; pool_contributions 1─0..1 deals
storage_bookings 1─N storage_lots 1─N storage_movements ; lots/chambers 1─N inspections, storage_alerts
crops 1─N crop_varieties, crop_reference_data, market_prices ; districts 1─N markets, facilities, users
```

---

## 4. API modules (REST, all under `/api`)

| Module | Representative endpoints | Who |
|---|---|---|
| **auth / me** | `GET /clerk/config`, `GET /me`, `POST /me/onboarding` (role and profile), `PATCH /me` (language etc.) | all |
| **users (admin)** | `GET /admin/users`, `PATCH /admin/users/{id}/role`, `PATCH /admin/users/{id}/status` | admin |
| **reference** | `GET /districts`, `GET /markets`, `GET /crops`, `GET /crops/{id}/reference` (verified only) ; admin CRUD `/admin/crop-reference`, `POST /admin/crop-reference/{id}/verify` | read: all · write: admin |
| **farm planning** | `CRUD /farmer/plots`, `CRUD /farmer/crop-plans` | farmer (own) |
| **harvest declarations** | `CRUD /harvest-declarations`, `GET /harvest-declarations/upcoming` (trader view of visible ones) | farmer (own) · trader read |
| **listings** | `CRUD /listings`, `GET /listings?crop=&district=&from=` | farmer write own · all read active |
| **buyer requirements** | `CRUD /requirements`, `GET /requirements?crop=&district=` | trader write own · farmer read open |
| **matching** | `GET /requirements/{id}/matches`, `GET /listings/{id}/matches`, `POST /matches/{id}/dismiss` | owner of requirement or listing |
| **offers** | `POST /offers`, `GET /offers?role=`, `GET /offers/{id}`, `POST /offers/{id}/counter`, `/accept`, `/reject`, `/withdraw` | parties only |
| **deals** | `GET /deals`, `GET /deals/{id}`, `PATCH /deals/{id}/status` | parties only |
| **collective supply** | `POST /requirements/{id}/pool`, `GET /pools/{id}`, `POST /pools/{id}/interest`, `POST /pools/{id}/invite` (trader), `POST /contributions/{id}/commit` (farmer), `/withdraw`, `POST /pools/{id}/confirm` (trader), `POST /contributions/{id}/reject` | trader owner / contributing farmer |
| **storage discovery** | `GET /storage/facilities?district=&crop=&temp=&qty=&from=&to=` (returns live availability), `GET /storage/facilities/{id}` | all |
| **storage management** | `CRUD /manager/facilities`, `CRUD /manager/facilities/{id}/chambers`, `CRUD /manager/rates`, `GET /manager/dashboard` | manager (own facilities) |
| **bookings** | `POST /storage/bookings`, `GET /storage/bookings` (mine), `POST /storage/bookings/{id}/cancel` ; manager: `GET /manager/bookings?status=`, `POST /manager/bookings/{id}/approve`, `/reject` | requester / facility manager |
| **inventory** | `POST /manager/bookings/{id}/intake` (creates lot), `POST /manager/lots/{id}/movements`, `GET /manager/lots` | manager |
| **inspections and alerts** | `CRUD /manager/inspections`, `POST /manager/inspections/{id}/complete`, `GET /manager/alerts`, `POST /manager/alerts/{id}/resolve` | manager |
| **market prices** | `GET /prices?crop=&market=&district=` (always returns source and date), `GET /prices/latest?crop=` ; admin `POST /admin/prices`, `POST /admin/prices/import-run` | read all · write admin |
| **sell vs store** | `POST /sell-store/calculate` (stateless), `POST /sell-store/scenarios`, `GET /sell-store/scenarios` | farmer / trader |
| **AI assistant** | `POST /ai/conversations`, `GET /ai/conversations`, `POST /ai/conversations/{id}/messages` | signed-in users |
| **notifications** | `GET /notifications`, `POST /notifications/{id}/read`, `POST /notifications/read-all`, `GET/PUT /notifications/preferences` | own |
| **admin** | `GET /admin/overview` (KPIs), `POST /admin/traders/{id}/verify`, `POST /admin/facilities/{id}/approve`, `GET /admin/audit-logs` | admin |
| **jobs (cron)** | `POST /jobs/harvest-reminders`, `/storage-alerts`, `/expire-stale` (offers, requirements, listings), `/ingest-prices`, `/recompute-matches` | cron bearer secret only |

Standards: pagination `?page=&page_size=`, error body `{detail, code}`, 409 for state or capacity conflicts, 404 for "not yours" (no existence leak), optimistic concurrency via `updated_at` on edits.

---

## 5. Security approach
- **Authentication**: Clerk session JWT verified server-side on every request (JWKS). No tokens in localStorage handled by our code. No passwords stored by FarmGrow.
- **Authorization** (server-side only; UI hiding is cosmetic):
  - `require_role(...)` dependency per router.
  - **Ownership scoping inside every query** (farmer sees own plots, declarations and offers; manager sees only own facilities' bookings and lots; offer and deal visible only to its two parties; pool visible to its trader and contributors, with public summary only).
  - Role and owner fields are never accepted from request bodies.
  - Admin only via `ADMIN_EMAIL` (verified email) or promotion by an existing admin. Never a seeded admin password.
  - Trader verification and facility approval gate the sensitive actions (posting requirements, receiving bookings).
- **Data protection**: phone numbers of counter-parties revealed only after a deal or approved booking. Minimal PII. No Aadhaar or bank data.
- **Integrity**: state transitions validated server-side, DB transactions plus row locks for capacity and pool fill, check constraints (qty > 0, dates ordered), unique constraints for idempotency.
- **Audit**: `audit_logs` for approvals, commitments, role changes and reference-data verification.
- **Abuse controls**: rate limits on AI messages, offers and email-triggering actions. Input validation via Pydantic. Output escaping in email templates.
- **AI safety**: tool-only data access scoped to the caller. Prompt-injection-resistant system prompt. No AI-written records. An AI disclaimer is shown.
- **Secrets**: `DATABASE_URL`, `CLERK_*`, LLM, email and `DATA_GOV_IN_API_KEY` are kept in environment and secrets, never sent to the frontend.

---

## 6. Integrations
| Integration | Purpose | Setup |
|---|---|---|
| Emergent-managed **Clerk** | Email + password sign-in | No keys needed. You tell me the first admin email(s). |
| **Emergent LLM key** | AI assistant (e.g. GPT / Claude / Gemini, with tool calling) | No keys needed. Usage is charged to your balance. |
| Emergent-managed **email** | Email notifications (sender `hey@emergentagent.com`, display name "FarmGrow") | No keys needed |
| **Agmarknet via data.gov.in** | Daily mandi prices (Maharashtra filter) | A **free data.gov.in API key** from you (collected in a secure card). Until then, prices are labelled demo plus admin-entered. |
| **Hosted PostgreSQL** | Production database | Your Neon / Supabase / RDS connection string before go-live |
| Platform **cron** | Reminders, alerts, price ingestion, expiry | No setup |
| Later: SMS / WhatsApp | Optional alerts | Your provider account (MSG91 / Gupshup / Twilio) |
| Later: Maps | Distance-based search | Phase 1 uses district-level proximity plus straight-line distance from stored lat/lng, with no map provider |

New dependencies: backend `sqlalchemy[asyncio]`, `asyncpg`, `alembic`, `psycopg[binary]` (for Alembic), `pyjwt` (already present). Frontend `react-i18next`, `i18next`, `@clerk/clerk-react`, a Devanagari-capable font (e.g. `@fontsource/noto-sans-devanagari` or `mukta`).

---

## 7. Risks and mitigations
| Risk | Impact | Mitigation |
|---|---|---|
| **Postgres hosting**: the platform's built-in deployment provisions MongoDB, not Postgres. The dev-environment Postgres is installed in the pod and may need re-installing after environment restarts. | Go-live is blocked without an external DB | You provide a hosted Postgres (Neon free tier works) for live. Optionally use a Neon dev branch for preview too, for stability. A startup script re-provisions the local dev DB if it is missing. |
| Agmarknet API reliability and coverage (gaps, delays, inconsistent commodity and market names, rate limits) | Missing or stale prices | Daily ingestion with retries, name-mapping tables, "last updated" always visible, admin-verified fill-ins, no extrapolation |
| Crop reference data quality (storage life, maturity) | Wrong guidance harms farmers | Seed only from cited sources (e.g. ICAR / NHB / Maharashtra agri dept / FAO post-harvest guides) as `draft`. Admin must verify before display. Show the citation in the UI. |
| AI hallucination | Trust and legal risk | Tool-grounded answers, citations, "not available" fallback, no free-form numbers, logging for review |
| Pool over-commitment and race conditions | Broken trust | Row locks, constraint checks, explicit commit step |
| Capacity double-booking | Operational failure | Single capacity service, lock on approval, reserved vs received separation |
| Marathi translation quality | Usability | Professional review of `mr` strings. Reference data has separate `name_mr`. Devanagari font testing. |
| Low digital literacy and mobile-only users | Adoption | Mobile-first flows, plain language, icons with labels. Later: phone-OTP login and WhatsApp (needs SMS provider). |
| Email-only login excludes farmers without email | Adoption | Noted. Phone OTP on web needs a custom provider in a later phase. Phase 1: an FPO or helper can assist. |
| Scope size (14 modules) | Timeline | Phased delivery. Each phase ships a working end-to-end slice. |
| Legal positioning (marketplace liability, APMC rules, DPDP Act 2023) | Compliance | Clear terms and disclaimers, consent capture, data minimisation. Recommend legal review before public launch. |

---

## 8. Phased implementation plan

| Phase | Scope | Exit criteria |
|---|---|---|
| **P0 — Foundation** | Postgres + SQLAlchemy + Alembic wiring (Mongo removed), Clerk email-password login, onboarding with role choice, roles and admin via `ADMIN_EMAIL`, i18n (en/mr) shell with language toggle, design system, responsive AppShell, 4 role dashboards (shells), reference seed (36 districts, key APMCs, ~25 crops in en/mr), demo data flagging | User signs up, picks role, lands on own dashboard in EN or MR. Migrations run clean. |
| **P1 — Farmer supply** | Plots, crop plans, harvest declarations (with verified reference window shown separately), harvest listings, in-app notifications and bell, daily harvest-reminder cron | Farmer declares a harvest and gets a T-7 reminder notification |
| **P2 — Demand, matching, offers** | Buyer requirements, rule-based matching with score explanation, offers with counter-offer history, deals, disclaimers | Trader posts requirement → sees matches → negotiates → deal recorded |
| **P3 — Collective Supply** | Pools, interest vs commitment flow, invitations, fill bar (committed vs interested), buyer confirmation → per-farmer deals, withdrawals | 3 farmers fill one requirement. Interest never counted as commitment. |
| **P4 — Cold storage** | Facility onboarding plus admin approval, chambers, rates, discovery with live availability, booking request → manager approval, capacity engine, intake / lots / movements, inspections, alerts cron, manager dashboard | Booking approved within capacity, a rejected over-capacity attempt returns 409, reserved and received shown separately |
| **P5 — Prices and Sell vs Store** | Agmarknet ingestion cron, admin price entry and verification, price views with source and date, Sell vs Store calculator with transparent breakdown and saved scenarios | Every price shows source and date. Calculator labels assumptions vs estimates. |
| **P6 — AI and email** | AI assistant (EN/MR) with DB tools (prices, reference data, my listings, calculator), citations UI; email notifications with preferences | AI answers "what's onion price in Lasalgaon" from DB with source, or says not available |
| **P7 — Admin and hardening** | Admin console (verifications, reference data, prices, users, audit), accessibility pass, performance, test suites, hosted-Postgres cut-over, deployment | Full regression green, deployed with hosted DB |

Suggested first build milestone after approval: **P0 + P1 + P2** as the first reviewable release, then P3 → P7 in order (P4 can run before P3 if storage is the priority).

---

## 9. Decisions needed before implementation
1. Approve this plan (or list changes).
2. **First admin email(s)** to put in `ADMIN_EMAIL`.
3. Confirm the local Postgres in the dev environment for preview, or provide a hosted dev database now.
4. Should traders need admin verification before posting requirements? (Proposed: yes. Facilities: yes.)
5. Pool over-subscription tolerance (proposed 0%) and whether an FPO can act as pool coordinator (proposed: later phase).
6. Can storage be booked by farmers only, or by traders too? (Proposed: both.)
7. Your data.gov.in API key, any time before P5.
