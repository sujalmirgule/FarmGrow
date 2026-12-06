"""Cloudinary media is secure and persistent, and projects to other roles.

A farmer requests a scoped upload signature (no API secret ever leaves the server), uploads
a small real PNG straight to Cloudinary using only that signature, registers the resulting
asset against a listing, and the same secure_url is then visible both to the owning farmer
and to a trader browsing listings (same-world projection, not a stock substitute). The asset
is then deleted by its owner and the Cloudinary-side object is confirmed gone; a different
user may not delete someone else's asset.
"""

import os
import time
import uuid

import cloudinary
import cloudinary.api
import httpx
import pytest

from tests.conftest import api_url

FIXTURE_PNG = os.path.join(os.path.dirname(__file__), "fixtures", "tscheck_pixel.png")


def _cloudinary_direct_upload(sig: dict) -> dict:
    """Mimics the browser: POST straight to Cloudinary using only the signed params the
    signing endpoint returned (cloud_name/api_key/signature/timestamp/folder) -- never a secret."""
    url = f"https://api.cloudinary.com/v1_1/{sig['cloud_name']}/image/upload"
    with open(FIXTURE_PNG, "rb") as fh:
        files = {"file": ("tscheck_pixel.png", fh, "image/png")}
        data = {
            "api_key": sig["api_key"],
            "timestamp": sig["timestamp"],
            "signature": sig["signature"],
            "folder": sig["folder"],
            "allowed_formats": ",".join(sig["allowed_formats"]),
            "max_file_size": sig["max_bytes"],
        }
        r = httpx.post(url, files=files, data=data, timeout=30.0)
    assert r.status_code == 200, f"Cloudinary upload failed: {r.text}"
    return r.json()


@pytest.fixture
def farmer_listing(farmer_headers):
    body = {
        "crop_id": 1, "variety": f"tscheck-media-{uuid.uuid4().hex[:6]}", "grade": "A",
        "total_qty_kg": 500, "asking_price_per_qtl": 1500, "negotiable": True,
        "available_from": "2026-12-20", "available_to": "2027-01-10",
        "district_id": 1, "pickup_location": "tscheck farm gate",
    }
    with httpx.Client(base_url=api_url(), timeout=30.0, headers=farmer_headers) as c:
        r = c.post("/listings", json=body)
        assert r.status_code == 200, r.text
        return r.json()


def test_upload_lifecycle_and_cross_role_projection(farmer_headers, trader_headers, farmer_listing):
    listing_id = farmer_listing["id"]
    with httpx.Client(base_url=api_url(), timeout=30.0, headers=farmer_headers) as c:
        # 1. Signature request never returns the API secret.
        r = c.post("/media/upload-signature", json={"entity_type": "listing", "entity_id": listing_id})
        assert r.status_code == 200, r.text
        sig = r.json()
        assert "api_secret" not in sig and "secret" not in str(sig).lower()
        assert sig["cloud_name"] and sig["api_key"] and sig["signature"]

        # 2. Real upload directly to Cloudinary using only the signed params.
        uploaded = _cloudinary_direct_upload(sig)
        assert uploaded["secure_url"].startswith("https://res.cloudinary.com/")

        # 3. Register the asset -> persisted in Postgres via MediaAsset.
        register_body = {
            "entity_type": "listing", "entity_id": listing_id, "public_id": uploaded["public_id"],
            "secure_url": uploaded["secure_url"], "format": uploaded["format"], "bytes": uploaded["bytes"],
            "width": uploaded.get("width"), "height": uploaded.get("height"), "version": uploaded["version"],
            "signature": uploaded["signature"],
        }
        r = c.post("/media", json=register_body)
        assert r.status_code == 200, r.text
        media = r.json()
        asset_id = media["id"]
        assert media["secure_url"] == uploaded["secure_url"]

        # 4. Owner sees it on their own listing.
        r = c.get("/listings/mine")
        assert r.status_code == 200
        mine = next(l for l in r.json() if l["id"] == listing_id)
        assert any(im["secure_url"] == uploaded["secure_url"] for im in mine["images"])

    # 5. A trader browsing listings sees the EXACT same asset URL projected (not a stock photo).
    with httpx.Client(base_url=api_url(), timeout=30.0, headers=trader_headers) as c:
        r = c.get("/listings")
        assert r.status_code == 200, r.text
        seen = next((l for l in r.json() if l["id"] == listing_id), None)
        assert seen is not None, "trader could not see the farmer's listing at all"
        assert any(im["secure_url"] == uploaded["secure_url"] for im in seen["images"]), \
            "trader-facing listing projection did not include the uploaded image URL"

    # 6. A different user cannot delete someone else's asset.
    with httpx.Client(base_url=api_url(), timeout=30.0, headers=trader_headers) as c:
        r = c.delete(f"/media/{asset_id}")
        assert r.status_code == 404, r.text  # scoped to owner_id; not found for anyone else

    # 7. Owner deletes their own asset; it is gone both in Postgres and on the Cloudinary side.
    with httpx.Client(base_url=api_url(), timeout=30.0, headers=farmer_headers) as c:
        r = c.delete(f"/media/{asset_id}")
        assert r.status_code == 200, r.text
        r = c.get("/listings/mine")
        mine = next(l for l in r.json() if l["id"] == listing_id)
        assert not any(im["secure_url"] == uploaded["secure_url"] for im in mine["images"])

    cloudinary.config(
        cloud_name=os.environ.get("CLOUDINARY_CLOUD_NAME"), api_key=os.environ.get("CLOUDINARY_API_KEY"),
        api_secret=os.environ.get("CLOUDINARY_API_SECRET"), secure=True,
    )
    for _ in range(3):
        try:
            cloudinary.api.resource(uploaded["public_id"])
            time.sleep(1)
        except Exception:
            break
    else:
        pytest.fail("Cloudinary asset still exists after delete-media call")


def test_invalid_type_and_oversize_are_rejected_by_registration(farmer_headers, farmer_listing):
    """Server-side guard: an unsupported format or an over-5MB byte count is rejected before trusting it."""
    listing_id = farmer_listing["id"]
    with httpx.Client(base_url=api_url(), timeout=30.0, headers=farmer_headers) as c:
        r = c.post("/media/upload-signature", json={"entity_type": "listing", "entity_id": listing_id})
        sig = r.json()
        assert set(sig["allowed_formats"]) == {"jpg", "jpeg", "png", "webp"}
        assert sig["max_bytes"] == 5 * 1024 * 1024

        bad_format_body = {
            "entity_type": "listing", "entity_id": listing_id, "public_id": f"farmgrow/x/listing/{listing_id}/bad",
            "secure_url": "https://res.cloudinary.com/demo/image/upload/v1/bad.gif", "format": "gif",
            "bytes": 1000, "version": 1, "signature": "a" * 20,
        }
        r = c.post("/media", json=bad_format_body)
        assert r.status_code == 422, r.text

        oversize_body = {**bad_format_body, "format": "png", "bytes": 6 * 1024 * 1024}
        r = c.post("/media", json=oversize_body)
        assert r.status_code == 422, r.text
