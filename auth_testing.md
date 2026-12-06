# Auth testing (Emergent-managed Clerk, web)
See auth skill references/clerk/testing.md. Summary:
- Clerk bot protection blocks headless sign-up/password sign-in. Create users + session tokens via Clerk Backend API with CLERK_SECRET_KEY from the backend process env (never print it, always send a User-Agent).
- UI sign-in: POST /v1/sign_in_tokens {user_id} -> open /sign-in?__clerk_ticket=<token>.
- +clerk_test emails get verification code 424242.
- Roles live in Postgres table `users.role` (farmer|trader|storage_manager|admin). Make a test admin by `UPDATE users SET role='admin', onboarded_at=now() WHERE email=...` (psql: PGPASSWORD=farmgrow_dev psql -h localhost -U farmgrow farmgrow).
- Smoke script: cd /app/backend && python tests/smoke_flow.py (runs full happy path with 4 Clerk test users).
