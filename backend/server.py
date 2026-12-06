import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import APIRouter, FastAPI
from starlette.middleware.cors import CORSMiddleware

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

from clerk_auth import clerk_router  # noqa: E402
from lib.db import engine  # noqa: E402
from routers import admin, assistant, calc, demo, harvest, jobs, media, me, offers, pools, reference, requirements, storage  # noqa: E402


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Schema is managed by Alembic (`alembic upgrade head`), never create_all at runtime.
    yield
    await engine.dispose()


app = FastAPI(title="FarmGrow API", lifespan=lifespan)
api_router = APIRouter(prefix="/api")


@api_router.get("/")
async def root():
    return {"message": "FarmGrow API", "status": "ok"}


for module in (assistant, calc, demo, me, reference, harvest, requirements, offers, pools, storage, media, admin, jobs):
    api_router.include_router(module.router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")

app.include_router(clerk_router)  # /api/clerk/config and /api/__clerk/*
app.include_router(api_router)
