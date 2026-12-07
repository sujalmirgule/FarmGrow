"""Environment tracking remediation: no real `.env` is git-tracked, `.gitignore` excludes
env files, and no secret values are surfaced in API/browser-reachable output.
"""

import subprocess

import httpx

from tests.conftest import BACKEND_URL


def _git_tracked_files():
    result = subprocess.run(
        ["git", "ls-files"], cwd="/app", capture_output=True, text=True, timeout=30
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.splitlines()


def test_no_real_env_file_is_git_tracked():
    tracked = _git_tracked_files()
    real_env_files = [
        f for f in tracked
        if (f.endswith(".env") or f == "backend/.env" or f == "frontend/.env")
        and not f.endswith(".env.example")
    ]
    assert real_env_files == [], f"real .env file(s) are git-tracked: {real_env_files}"


def test_gitignore_excludes_env_files():
    with open("/app/.gitignore") as fh:
        content = fh.read()
    assert ".env" in content
    assert "backend/.env" in content or ".env" in content
    assert "frontend/.env" in content or ".env" in content


def test_no_secret_values_in_api_output():
    with httpx.Client(base_url=BACKEND_URL, timeout=30.0) as c:
        root = c.get("/api/")
        config = c.get("/api/clerk/config")
    combined_text = root.text + config.text
    # Only the publishable key (meant to be public) should appear; no secret/private key material.
    lowered = combined_text.lower()
    for forbidden in ("secret_key", "sk_test_", "sk_live_", "database_url", "postgresql+asyncpg"):
        assert forbidden not in lowered, f"secret-looking value {forbidden!r} leaked in API output"
