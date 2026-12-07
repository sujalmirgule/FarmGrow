# FarmGrow — living specification

<<<<<<< HEAD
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
=======
## Current direction and restrictions
The user superseded the earlier hackathon demonstration. FarmGrow is now an authenticated harvest-to-market application, not a room-based demo. Preserve the Sanjay branch, existing branding, pages and reusable marketplace logic. No GitHub push, publish/deploy, Neon access, database migrations, seeds, initialization or destructive operations are authorized.
>>>>>>> Sanjay

## Original authentication reconnection (2026-12-07)
- User chose **Reconnect original accounts**, not a new Clerk application. Do not call clerk_init or create another account pool.
- Platform CLERK_* fields were missing and read-only. Original instance credentials were collected as ORIGINAL_CLERK_PUBLISHABLE_KEY and ORIGINAL_CLERK_SECRET_KEY through secure cards after integration research.
- Earlier credentials were invalid (401), and the user initially skipped correction. The user later supplied corrected original keys at 03:59UTC: read-only Clerk check200, matching development-key types and enabled=true. Real Clerk signup/sign-in widgets now render. Original instance visible name is FarmGrow Local; no new account pool was created.
- Real signup with a new reserved development test-email verified successfully but exposed an additional frontend bug: AuthTokenBridge called queryClient.clear() at identity change, evicting clerk-config and unmounting ClerkProvider during the redirect. Patch now preserves public config/reference/runtime queries, cancels/removes only private caches, and gates/remounts private screen state by user ID. Tier1 passed after fix: types, API/config/unauth boundaries, REAL QA sign-in+email verification→onboarding→farmer dashboard→page refresh, zero browser/network errors. Independent testing-agent confirmation pending. QA account documented in test_credentials.md; never use or modify owner's account for tests. An additional new-signup attempt hit Clerk CAPTCHA and was left intact; do not bypass it or claim it passed.
- Existing Clerk integration now reads the original keys preferentially; rejects malformed config, verifies JWT RS256/expiry/issuer, and requires primary email verification. Provider outage/config failure leaves public landing visible and sign-in shows an honest blocked state.
- Admin allowlist set to the user's specified `sujalmirgule00@gmail.com` through ADMIN_EMAIL in backend environment. Only an actual verified Clerk email can activate admin; onboarding cannot select admin and admin promotion API cannot grant it.

## Architecture and storage
- FastAPI api_router under /api; React19/TypeScript/TanStack Query/Vite/Tailwind/shadcn. Existing BrowserRouter in main.tsx.
- Default FARMGROW_DATA_MODE=memory. server.py imports routers/workspace.py and workspace_ai.py; neither imports SQLAlchemy ORM/lib.db. Root/reference/runtime available without DB or authentication.
- `lib/workspace_store.py` holds one EMPTY process-memory store, shared by authenticated users, with ownership checks. No room code, token minting, personas, expiry timer, sample marketplace records or reset endpoint. Single worker required. No unknown database touched.
- This is still a **storage limitation**: business profiles, records, messages, photos and admin approvals are lost on process restart. External Clerk accounts are separate. Runtime notice/UI explicitly disclose it. Do not call it durable or production-ready.
- Original PostgreSQL adapters, ORM and Alembic history remain for future reconnection; no migration was run. Legacy `is_demo` schema fields are retained for API/migration compatibility, always false in current mode. Dormant SQL browse paths exclude historical sample rows. No demo authentication accepts them.
- Original demo-only seed scripts, login helper, room adapter, frontend controls, sample-price page and obsolete room tests removed; reusable photo, voice, forms and marketplace code retained in place/newly named adapters.
- 36 Maharashtra districts and 20 crop names are vocabulary, NOT marketplace seed records. No live price/restaurant/sensor integration claimed.

## Roles and account flow
- Clerk email/password screens → role-specific /onboarding → role dashboard. Role choice before signup is a convenience only; server validates farmer/trader/storage_manager whitelist.
- Mobile validation is Indian 10-digit profile contact; it is NOT phone OTP/login. Email verification/password handling belong to original Clerk instance. No private identity-document collection.
- Farmer fields: name/mobile/location, crop list, optional village/taluka/farm area/FPO. Trader: name/mobile/business/city/address/category/crops. Storage manager: name/mobile/facility/location/capacity/supported crops.
- Traders require admin verification for demands/offers; facilities require admin approval to appear in discovery. Existing app behavior preserved.
- Protected routes reject absent/forged/old Demo credentials; no frontend storage header bypass. React Query caches clear on Clerk identity changes and logout.

## Connected workflows
- Harvest plans → actual quantity/availability/photo listing; one listing conversion per plan; owner edits blocked while commitments/open offers exist. Trader search supports crop, district, quantity, grade, availability and text.
- Trader requirements support target price and optional min/max price. Matching uses crop/quality; no fictional match results.
- Offers retain revisions; max3 counters; only opposite party accepts/rejects; quantities reserved on acceptance exactly once. Farmer dispatches, trader confirms received; both see deal status and can review completed interactions.
- Collective: interest ≠ commitment; trader invites, farmer explicitly commits owned matching harvest, aggregate/remaining quantities consistent; buyer confirms individual deals. No overcommit.
- Storage: pending/changes_proposed do not reserve/occupy. Approved reserves; actual intake occupies; release frees physical stock; completion blocked until released. Manager can propose dates/quantity/reason; farmer explicitly agrees, manager then approves. Manual inspections report condition/temperature/chamber-setpoint/humidity-vs-verified-guide deviations. No sensor readings fabricated.
- In-app notifications and conversation messages (offer/booking/business connection) are restricted to counterparties. Automatic refetch every3 seconds is polling, not guaranteed WebSocket delivery. No scheduled email/SMS/reminder jobs enabled in memory mode.
- Business directory is EMPTY until actual Trader/Buyer owners publish a restaurant/institution/retailer/wholesaler profile, description, location, crops and photos. Labels: owner-entered, not independently verified. Owner receives/accepts/rejects requests and confirms completed interaction; admin does NOT impersonate the recipient.
- Reviews: only authorized completed-interaction participants, one per author/transaction, no self-review; average/count computed from actual reviews, with author/date/interaction shown.

<<<<<<< HEAD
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
=======
## Images
Existing browser selection/compression/preview reused for harvest, facility, business and profile photos. Up to3 JPEG/PNG/WebP images, max8MB source, resized1000px JPEG and max700k base64 characters/image. Server checks image signature/type/size; canvas removes EXIF/location metadata. Images are transmitted and stored with owned records in server memory, not durable Cloudinary/object storage. No Cloudinary configuration was found. No arbitrary URLs or generated photos are presented as user uploads.

## AI and voice
- GROQ_API_KEY remains server-only. Groq openai/gpt-oss-120b chat, whisper-large-v3 transcription. No raw audio retained. Original-account end-to-end verification is now possible with the corrected development instance and documented QA identities.
- Context contains authorized listings/plans/requirements/offers/pools/deals/storage/alerts, verified references and own latest deterministic Sell vs Store result; private contact data/photos excluded. No inferred missing prices/ratings/capacity.
- Assistant explains calculator results produced by lib/calc.py; does not invent calculations or guarantee price/profit/shelf life/food safety. Explicit source required for numeric crop-storage advice; no reference means unavailable guidance, not fabricated values.
- English/Marathi/Hindi; microphone permission, max60-second recording, Groq transcript → editable text → explicit Send → optional device speechSynthesis. Installed voice availability/permissions vary; text fallback and clear errors. No fake microphone animation.
- Latest task: fix ONLY spoken-response playback in existing VoiceControls.tsx + Assistant integration in Extras.tsx. No auth/backend/dashboard/storage changes. User chose text + device-voice setup help if selected language has no installed/exposed voice; no alternate-language fallback or paid voice API.
- Reproduced with REAL QA login and MOCKED delayed device voices/chat fixture: initial getVoices empty caused permanent missed autoplay even after voiceschanged; returning to saved chat disabled Read response despite visible reply. New patch listens for voiceschanged with bounded wait; retains utterances; emits sentence-sized ordered chunks without rewriting/translating response text; per-response message IDs trigger repeated identical replies. Latest history remains manually readable but never autoplays on navigation.
- Playback controls: Read response/replay, Pause/Resume (cancel+resume at reported word boundary; devices without boundaries repeat current short sentence), Stop; generation guards prevent stale callbacks/overlap. Checkbox persists local preference, OFF cancels current/pending autoplay; ON affects future replies. User Send gesture attempts silent engine priming; autoplay-denied/voice-missing/errors are nonblocking and direct user to Read response or device settings. Starting a recording/new question, changing language, clearing chat or leaving page cancels playback. No TTS network/API integration added; original Groq transcription unchanged.
- This playback patch is awaiting tier1 and independent testing. Headless/browser-API simulations cannot establish actual physical speaker output or installed Marathi availability; final report must distinguish real Groq/transcription calls, mocked device voice lifecycle, and actual-device limitations.
- Admin can add cited crop-reference drafts and verify them. Only verified rows appear in guidance/AI. No unverified numerical agricultural advice seeded.

## Verification and handoff
- Tier1 passed: frontend typecheck; runtime/reference/health; absent-auth401 and removed-login404; empty state/no SQL import; public landing, registration role controls, protected redirect and mobile layout with no browser errors.
- Testing-agent report `/app/test_reports/iteration_4.json`: no application bugs found; isolated backend checks cover harvest/photo/negotiation/deal/reviews, collective supply, storage proposals/capacity/intake/release, business recipient requests/messages/reviews, calculator and references. **MOCKED identity**, not live registration. Live Groq English/Marathi chat and WAV transcription succeeded (provider429 initially, passed on retry). Three public browser checks passed; original-account role E2E and actual microphone/playback remain BLOCKED. Obsolete demo-only browser checks were removed after this report. Further testing must not run old DB suites or contact Neon.
- Backend business-contract tests may override the identity dependency **only inside an isolated test process**, never in the running app, and MUST be reported as MOCKED identity, not real registration/browser verification. No test users/provider writes authorized while keys are invalid.
- Public landing/auth blocked state and unauth boundaries can be tested in the real running browser. Preserve honesty in final report: no complete submission-ready claim without actual authenticated end-to-end evidence.
- Auth follow-up report iteration_6.json independently passed REAL QA login/onboarding/dashboard refresh/logout/relogin and farmer-admin403 boundaries,5 browser checks and20 backend assertions. No auth changes are in scope for the current voice-only task. Prior iteration4/5 blocked-auth notes above are historical, not current blockers.
>>>>>>> Sanjay
