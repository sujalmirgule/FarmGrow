"""Legacy/manual exceptions are not mislabeled as API verification.

The seeded demo trader (demo_trader_1) is a manually-verified legacy exception: it must read as
`verified` with no provider result on record (no verification_provider, no
verification_checked_at from an API call) so the UI's administrative-exception disclosure is
truthful and distinct from the no-provider `pending`/`unable_to_verify` states. Read-only: this
test never writes to the seeded trader.
"""
import httpx

from .conftest import api_url


def test_legacy_demo_trader_is_verified_without_a_provider_result():
    r = httpx.post(api_url("/demo/login"), json={"role": "trader"}, timeout=30)
    assert r.status_code == 200, r.text
    token = r.json()["token"]

    me = httpx.get(api_url("/me"), headers={"Authorization": f"Demo {token}"}, timeout=30)
    assert me.status_code == 200, me.text
    body = me.json()

    assert body["role"] == "trader"
    assert body["trader_verification"] == "verified"
    # Legacy exception: no automated provider ever produced this result.
    assert body.get("trader_verification_provider") is None
    assert body.get("trader_verification_checked_at") is None
