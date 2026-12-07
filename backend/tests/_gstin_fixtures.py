"""Shared helpers for Phase 6 GSTIN verification-boundary tests.

Real trader onboarding happens through Clerk, which test runs cannot drive. To exercise the
PUT/POST GSTIN endpoints without ever touching the seeded demo trader (demo_trader_1, a legacy
manually-verified exception that other criteria depend on), each test creates its OWN isolated
`tscheck-` trader directly in Postgres (own row, own id) and authenticates with a demo-style JWT
signed the same way lib.authz.demo_token() signs real demo sessions. Nothing here mocks the DB or
the app: it is the same running Postgres instance and the same /api HTTP surface the frontend uses.
"""

import os
import time
import uuid

import asyncpg
import jwt
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

DATABASE_URL = os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://")
DEMO_SECRET = os.environ.get("WEBHOOK_CRON_SECRET", "") + ":demo"


def make_demo_token(user_id: str) -> str:
    return jwt.encode({"sub": user_id, "demo": True, "exp": int(time.time()) + 3600}, DEMO_SECRET, algorithm="HS256")


async def create_tscheck_trader(business_suffix: str) -> dict:
    """Insert an isolated, onboarded trader (pending verification, no GSTIN yet) + return auth header."""
    conn = await asyncpg.connect(DATABASE_URL)
    try:
        uid = str(uuid.uuid4())
        clerk_id = f"tscheck_gstin_{business_suffix}_{uuid.uuid4().hex[:8]}"
        await conn.execute(
            """INSERT INTO users (id, clerk_user_id, email, full_name, phone, role, language, status,
                                   onboarded_at, is_demo, details, created_at, updated_at)
               VALUES ($1, $2, $3, $4, $5, 'trader', 'en', 'active', now(), true, '{}'::jsonb, now(), now())""",
            uid, clerk_id, f"TEST_{clerk_id}@example.test", f"TEST_{business_suffix}", "9999999999",
        )
        await conn.execute(
            """INSERT INTO trader_profiles (user_id, business_name, gstin, verification_status,
                                             gstin_format_valid, verification_attempts)
               VALUES ($1, $2, NULL, 'pending', false, 0)""",
            uid, f"tscheck-{business_suffix}",
        )
        return {"id": uid, "headers": {"Authorization": f"Demo {make_demo_token(uid)}"}}
    finally:
        await conn.close()


async def backdate_verification_check(uid: str, seconds_ago: int) -> None:
    """Push verification_checked_at into the past so a retry's 60s rate-limit window has elapsed,
    without a real sleep() in the test."""
    conn = await asyncpg.connect(DATABASE_URL)
    try:
        await conn.execute(
            "UPDATE trader_profiles SET verification_checked_at = now() - ($2 || ' seconds')::interval WHERE user_id = $1",
            uid, str(seconds_ago),
        )
    finally:
        await conn.close()


async def delete_tscheck_trader(uid: str) -> None:
    conn = await asyncpg.connect(DATABASE_URL)
    try:
        await conn.execute("DELETE FROM trader_profiles WHERE user_id = $1", uid)
        await conn.execute("DELETE FROM buyer_requirements WHERE trader_id = $1", uid)
        await conn.execute("DELETE FROM users WHERE id = $1", uid)
    finally:
        await conn.close()
