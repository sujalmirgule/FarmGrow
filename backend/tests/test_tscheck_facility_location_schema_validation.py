"""tscheck: facility location schema and backend validation are present.

The matrix asks for complete address components, a valid 6-digit PIN, paired valid
latitude/longitude and a Google-Maps-domain share URL on facility create/update, with the stored
output direction-ready (coordinates present on FacilityOut/BookingOut).

Live HTTP coverage is blocked: POST/PATCH /api/manager/facilities require require_role("storage_manager")
and the auth dependency short-circuits with 401 "Not signed in" before body validation ever runs (and
there is no real storage_manager account - the DB has zero users and the demo login that used to let us
reach this role is removed, see test_tscheck_demo_mode_removed.py). Confirmed below with a live 401 so this
isn't an assumption.

So this file validates the actual Pydantic schema (FacilityIn/FacilityPatch) directly - the same classes
the live endpoint uses for its body parameter - for every rule the matrix calls out. This is a schema unit
test, not an app/DB mock: it imports no ORM/DB code and makes no fabricated claim about the live endpoint.
"""

import httpx
import pytest
from pydantic import ValidationError

from models.schemas import FacilityIn, FacilityOut, FacilityPatch

VALID = dict(
    name="TSCHECK Cold Store",
    address="Plot 12, MIDC Road, Near water tank",
    state="Maharashtra",
    city="Nashik",
    village="Ozar",
    pincode="422206",
    latitude=20.0059,
    longitude=73.7925,
    google_maps_url="https://www.google.com/maps/dir/?api=1&destination=20.0059,73.7925&travelmode=driving",
    district_id=1,
    rate_per_tonne_month=1500,
    chambers=[{"name": "Chamber A", "capacity_kg": 10000}],
)


def test_valid_facility_payload_accepted_and_direction_ready():
    facility = FacilityIn(**VALID)
    assert facility.latitude == 20.0059 and facility.longitude == 73.7925
    assert facility.pincode == "422206"
    # FacilityOut (the stored/returned shape) carries the same direction-ready fields.
    assert {"latitude", "longitude", "google_maps_url", "pincode", "city", "village", "state"} <= set(
        FacilityOut.model_fields.keys()
    )


@pytest.mark.parametrize(
    "overrides,missing_or_bad_field",
    [
        ({"city": ""}, "city"),
        ({"village": ""}, "village"),
        ({"pincode": "1234"}, "pincode (too short)"),
        ({"pincode": "12345a"}, "pincode (non-digit)"),
        ({"pincode": "1234567"}, "pincode (too long)"),
        ({"latitude": 95.0}, "latitude out of range"),
        ({"longitude": -200.0}, "longitude out of range"),
        ({"google_maps_url": "https://example.com/not-maps"}, "google_maps_url wrong domain"),
        ({"google_maps_url": "short"}, "google_maps_url too short"),
    ],
)
def test_malformed_location_values_rejected(overrides, missing_or_bad_field):
    payload = {**VALID, **overrides}
    with pytest.raises(ValidationError):
        FacilityIn(**payload)


def test_missing_required_address_component_rejected():
    payload = {k: v for k, v in VALID.items() if k != "pincode"}
    with pytest.raises(ValidationError):
        FacilityIn(**payload)


def test_patch_requires_lat_and_lon_paired():
    with pytest.raises(ValidationError):
        FacilityPatch(latitude=20.5)
    with pytest.raises(ValidationError):
        FacilityPatch(longitude=73.5)
    # both together, or neither, is fine
    FacilityPatch(latitude=20.5, longitude=73.5)
    FacilityPatch(description="ok")


def test_patch_google_maps_url_domain_enforced():
    with pytest.raises(ValidationError):
        FacilityPatch(google_maps_url="https://bing.com/maps")
    FacilityPatch(google_maps_url="https://maps.app.goo.gl/abc123")


def test_live_endpoint_is_auth_gated_before_body_is_even_reachable(client: httpx.Client):
    """Cross-check: confirms why this criterion cannot be exercised end-to-end right now (no real
    storage_manager account exists) rather than silently skipping it."""
    r = client.post("/manager/facilities", json={"name": "x"})
    assert r.status_code == 401, r.text
