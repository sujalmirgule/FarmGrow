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
<<<<<<< HEAD
from lib.db import engine  # noqa: E402
from routers import admin, assistant, calc, harvest, jobs, media, me, offers, pools, reference, requirements, storage  # noqa: E402
=======
# Real authentication in both modes. No database import or connection in memory mode.
MEMORY_MODE = os.environ.get("FARMGROW_DATA_MODE", "memory") != "postgresql"
if MEMORY_MODE:
    from routers import workspace, workspace_ai
else:
    from lib.db import engine
    from routers import admin, assistant, calc, harvest, jobs, me, offers, pools, reference, requirements, storage
>>>>>>> Sanjay


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Schema is managed by Alembic (`alembic upgrade head`), never create_all at runtime.
    yield
    if not MEMORY_MODE:
        await engine.dispose()


app = FastAPI(title="FarmGrow API", lifespan=lifespan)
api_router = APIRouter(prefix="/api")


@api_router.get("/")
async def root():
    return {"message": "FarmGrow API", "status": "ok", "data_mode": "memory" if MEMORY_MODE else "postgresql"}


<<<<<<< HEAD
for module in (assistant, calc, me, reference, harvest, requirements, offers, pools, storage, media, admin, jobs):
=======
modules = (workspace, workspace_ai) if MEMORY_MODE else (assistant, calc, me, reference, harvest, requirements, offers, pools, storage, admin, jobs)
for module in modules:
>>>>>>> Sanjay
    api_router.include_router(module.router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=[origin.strip() for origin in os.environ.get("CORS_ORIGINS", "").split(",") if origin.strip() and origin.strip() != "*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")

app.include_router(clerk_router)  # /api/clerk/config and /api/__clerk/*
app.include_router(api_router)
