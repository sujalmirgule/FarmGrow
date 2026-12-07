"""Authorization: the role lives in Postgres (never in the token or request body).
Every route depends on current_member / require_role; ownership is scoped inside each query."""

import os
from datetime import datetime, timezone

import requests
from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from clerk_auth import require_user, _secret_key, _publishable_key
from lib.db import get_session
from models.orm import TraderProfile, User

ROLES = ["admin", "storage_manager", "trader", "farmer"]
SELF_SERVE_ROLES = {"farmer", "trader", "storage_manager"}
ENV = "live" if _publishable_key().startswith("pk_live_") else "preview"


def _clerk_profile(clerk_user_id: str) -> dict:
    """One Clerk lookup on first sign-in only: primary email, name, and verified-admin check."""
    r = requests.get(
        f"https://api.clerk.com/v1/users/{clerk_user_id}", timeout=10,
        headers={"Authorization": f"Bearer {_secret_key()}", "User-Agent": "emergent-app"},
    )
    r.raise_for_status()
    data = r.json()
    admins = {e.strip().lower() for e in os.environ.get("ADMIN_EMAIL", "").split(",") if e.strip()}
    emails = data.get("email_addresses") or []
    primary = next((e for e in emails if e.get("id") == data.get("primary_email_address_id")), emails[0] if emails else None)
    is_admin = any(
        e["email_address"].lower() in admins and (e.get("verification") or {}).get("status") == "verified"
        for e in emails
    )
    name = " ".join(p for p in [data.get("first_name"), data.get("last_name")] if p) or None
    return {"email": primary["email_address"] if primary else None, "name": name, "is_admin": is_admin}


async def current_member(request: Request, s: AsyncSession = Depends(get_session)) -> User:
    user = require_user(request)
    uid = user["user_id"]
    member = (await s.execute(select(User).where(User.clerk_user_id == uid))).scalar_one_or_none()
    if member is None:
        info = await run_in_threadpool(_clerk_profile, uid)
        member = User(
            clerk_user_id=uid, email=info["email"], full_name=info["name"], env=ENV,
            role="admin" if info["is_admin"] else None,
            onboarded_at=datetime.now(timezone.utc) if info["is_admin"] else None,
        )
        s.add(member)
        try:
            await s.commit()
        except IntegrityError:  # concurrent first request created it
            await s.rollback()
            member = (await s.execute(select(User).where(User.clerk_user_id == uid))).scalar_one()
    if member.status == "suspended":
        raise HTTPException(403, "Your account is suspended. Contact FarmGrow support.")
    if member.is_demo:
        raise HTTPException(403, "This legacy account cannot access the application")
    return member


def require_role(*roles: str):
    async def check(member: User = Depends(current_member)) -> User:
        if member.role not in roles or member.onboarded_at is None:
            raise HTTPException(403, "Not allowed")
        return member
    return check


async def require_verified_trader(
    member: User = Depends(require_role("trader")), s: AsyncSession = Depends(get_session)
) -> User:
    prof = await s.get(TraderProfile, member.id)
    if not prof or prof.verification_status != "verified":
        raise HTTPException(403, "Your trader account is awaiting admin verification")
    return member
