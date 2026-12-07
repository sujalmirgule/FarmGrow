"""Pre-scaffolded pytest fixtures for the FastAPI backend.

Tests hit the live uvicorn process managed by supervisor (not an in-process ASGI app), so
the app under test is the same one the frontend and Playwright see. Do NOT re-create this
file — add app-specific fixtures below the marker at the bottom.
"""

import os

import httpx
import pytest
import pytest_asyncio

BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:8001")
API_URL = f"{BACKEND_URL}/api"


def api_url(path: str = "") -> str:
    """Absolute URL for an /api route: api_url("/status") -> http://localhost:8001/api/status."""
    return f"{API_URL}{path}"


@pytest.fixture(scope="session")
def backend_url() -> str:
    return BACKEND_URL


@pytest.fixture
def client():
    """Sync httpx client rooted at /api — the default for endpoint tests.

    Example:
        def test_status(client):
            assert client.get("/status").status_code == 200
    """
    with httpx.Client(base_url=API_URL, timeout=30.0) as c:
        yield c


@pytest_asyncio.fixture
async def aclient():
    """Async variant, for tests that also await motor/backend helpers directly."""
    async with httpx.AsyncClient(base_url=API_URL, timeout=30.0) as c:
        yield c


# --- app-specific fixtures below this line ---
<<<<<<< HEAD

def demo_login(role: str) -> dict:
    """Fresh demo session header for a given role. Returns {"Authorization": "Demo <token>"}."""
    with httpx.Client(base_url=API_URL, timeout=30.0) as c:
        r = c.post("/demo/login", json={"role": role})
        assert r.status_code == 200, r.text
        return {"Authorization": f"Demo {r.json()['token']}"}


@pytest.fixture
def farmer_headers():
    return demo_login("farmer")


@pytest.fixture
def trader_headers():
    return demo_login("trader")


@pytest.fixture
def manager_headers():
    return demo_login("storage_manager")


@pytest.fixture
def admin_headers():
    return demo_login("admin")
=======
#
# FarmGrow memory-mode isolated identity harness.
#
# The real app (server.py) authenticates every /api/* workspace route via
# lib.workspace_store.context, which calls the ORIGINAL Clerk instance over
# the network. Those original keys are known-invalid (see memory/SPEC.md /
# test_credentials.md) and MUST NOT be worked around in the running app.
#
# For criteria that require authenticated, cross-role application behaviour
# (harvest/offers, collective supply, storage, directory/reviews, assistant),
# these fixtures build a SEPARATE in-process ASGI app (httpx ASGITransport,
# never the live uvicorn server, never a real Mongo/Postgres) and override the
# `context` FastAPI dependency so each request impersonates a user object this
# test created a moment earlier in its own STATE dict. This is MOCKED IDENTITY
# ONLY: it proves business-rule/authorization behaviour, not real Clerk login
# or a live browser session. Every test using these fixtures must say so in
# its own assertions/docstring.
import importlib
import sys

import httpx


@pytest.fixture
def isolated_workspace():
    """In-process ASGI app (imported once per test process) + its own private,
    process-local STATE dict + a per-test context override hook.

    This is a separate Python process/import from the live uvicorn server — the
    STATE dict here is never the running app's memory. Each test creates only
    `tscheck-<role>-<uuid>` users, so residue across tests sharing this import
    stays isolated by id namespace (same discipline as the rest of the suite).

    Returns a namespace with:
      - app, STATE, uid, now, day: the live module objects (own process memory)
      - client: async factory `client(user)` -> httpx.AsyncClient impersonating `user`
      - make_user(role, **overrides): inserts + returns a tscheck- user dict into STATE
    """
    server = importlib.import_module("server")
    store = importlib.import_module("lib.workspace_store")

    app = server.app
    STATE = store.STATE
    context = store.context

    counter = {"n": 0}

    def make_user(role, **overrides):
        counter["n"] += 1
        _id = f"tscheck-{role}-{store.uid()}"
        user = {
            "id": _id, "email": f"tscheck-{role}-{_id[-8:]}@example.test",
            "full_name": f"TEST_{role.title()} {_id[-6:]}", "phone": "9000000001",
            "role": role, "language": "en", "status": "active", "district_id": 1,
            "onboarded": True,
            "trader_verification": "pending" if role == "trader" else None,
            "trader_verification_note": None, "is_demo": False, "details": {},
            "created_at": store.now(),
        }
        user.update(overrides)
        STATE["users"][_id] = user
        return user

    class _Ctx:
        current = None

    async def override_context():
        if _Ctx.current is None:
            raise httpx.HTTPError("no actor set for isolated_workspace test")
        return STATE, _Ctx.current

    app.dependency_overrides[context] = override_context

    def client(user):
        _Ctx.current = user
        return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://isolated/api")

    class NS:
        pass

    ns = NS()
    ns.app, ns.STATE, ns.uid, ns.now, ns.day = app, STATE, store.uid, store.now, store.day
    ns.make_user = make_user
    ns.client = client
    yield ns
    app.dependency_overrides.pop(context, None)
>>>>>>> Sanjay
