"""Small shared helpers for routers."""

from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.orm import Crop, User


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


async def names_for(s: AsyncSession, ids: set[str]) -> dict[str, User]:
    ids = {i for i in ids if i}
    if not ids:
        return {}
    rows = (await s.execute(select(User).where(User.id.in_(ids)))).scalars().all()
    return {u.id: u for u in rows}


async def crop_name(s: AsyncSession, crop_id: int, lang: str = "en") -> str:
    c = await s.get(Crop, crop_id)
    if not c:
        return str(crop_id)
    return c.name_mr if lang == "mr" else c.name_en


async def ensure_crop(s: AsyncSession, crop_id: int) -> Crop:
    c = await s.get(Crop, crop_id)
    if not c:
        raise HTTPException(422, "Unknown crop")
    return c


def not_found() -> HTTPException:
    return HTTPException(404, "Not found")
