"""Shared PostgreSQL handle (SQLAlchemy 2.0 async). Import engine/SessionLocal/get_session/Base from here."""

import os
from collections.abc import AsyncIterator
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

load_dotenv(Path(__file__).parent.parent / ".env")


def _async_database_url(url: str) -> str:
    """Accept standard PostgreSQL URLs while always using the asyncpg driver."""
    if url.startswith("postgres://"):
        url = f"postgresql+asyncpg://{url.removeprefix('postgres://')}"
    elif url.startswith("postgresql://"):
        url = f"postgresql+asyncpg://{url.removeprefix('postgresql://')}"

    parsed = urlsplit(url)
    query = parse_qsl(parsed.query, keep_blank_values=True)
    query = [(key, value) for key, value in query if key != "channel_binding"]
    if any(key == "sslmode" for key, _ in query):
        has_ssl = any(key == "ssl" for key, _ in query)
        query = [(key if key != "sslmode" or has_ssl else "ssl", value) for key, value in query if key != "sslmode" or not has_ssl]
    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, urlencode(query), parsed.fragment))


DATABASE_URL = _async_database_url(os.environ["DATABASE_URL"])

engine = create_async_engine(DATABASE_URL, pool_pre_ping=True, pool_size=10, max_overflow=10)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session
