"""CORS is restricted: the preview/configured origin gets an explicit allow-origin echo,
an unrelated foreign origin gets no permissive allow-origin response.
"""

import httpx

from tests.conftest import BACKEND_URL

PREVIEW_ORIGIN = "https://crop-connect-187--4e1f5c79.preview.emergentagent.com"
FOREIGN_ORIGIN = "https://evil-attacker-example.com"


def test_allowed_origin_gets_explicit_cors_header():
    with httpx.Client(base_url=BACKEND_URL, timeout=30.0) as c:
        r = c.get("/api/", headers={"Origin": PREVIEW_ORIGIN})
    assert r.status_code == 200
    assert r.headers.get("access-control-allow-origin") == PREVIEW_ORIGIN, (
        f"expected echoed preview origin, got: {r.headers.get('access-control-allow-origin')!r}"
    )


def test_foreign_origin_gets_no_permissive_cors_header():
    with httpx.Client(base_url=BACKEND_URL, timeout=30.0) as c:
        r = c.get("/api/", headers={"Origin": FOREIGN_ORIGIN})
    assert r.status_code == 200
    allow_origin = r.headers.get("access-control-allow-origin")
    assert allow_origin not in (FOREIGN_ORIGIN, "*"), (
        f"foreign origin must not receive a permissive allow-origin header, got: {allow_origin!r}"
    )
