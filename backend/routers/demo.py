"""One-click demo access for mentors: signs in as a seeded DEMO user (no password/OTP).
Demo users are flagged is_demo and can only interact with demo records (see guard_demo)."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from lib.authz import demo_token
from lib.db import get_session
from models.orm import User

router = APIRouter()
DEMO_ACCOUNTS = {"farmer": "demo_farmer_1", "trader": "demo_trader_1", "storage_manager": "demo_manager_1", "admin": "demo_admin_1"}


class DemoLoginIn(BaseModel):
    role: Literal["farmer", "trader", "storage_manager", "admin"]


class DemoLoginOut(BaseModel):
    token: str
    role: str
    full_name: str | None


@router.post("/demo/login", response_model=DemoLoginOut)
async def demo_login(body: DemoLoginIn, s: AsyncSession = Depends(get_session)):
    u = (await s.execute(select(User).where(User.clerk_user_id == DEMO_ACCOUNTS[body.role], User.is_demo.is_(True)))).scalar_one_or_none()
    if not u:
        raise HTTPException(503, "Demo data is not seeded. Run: python seed.py")
    return DemoLoginOut(token=demo_token(u.id), role=u.role, full_name=u.full_name)


def same_world(col, member: User):
    """Browse filter: demo accounts see only demo records, real accounts only real ones (admins see both)."""
    from sqlalchemy import true
    return true() if member.role == "admin" else col.is_(bool(member.is_demo))


def guard_demo(member: User, target_is_demo: bool) -> None:
    """Demo accounts must never touch real users' records, and real users never touch demo records."""
    if bool(member.is_demo) != bool(target_is_demo):
        raise HTTPException(403, "Demo accounts and real accounts cannot interact with each other's records")
