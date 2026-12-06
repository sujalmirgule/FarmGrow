"""Pydantic v2 request/response schemas. Each *Out model has a hand-written TS mirror in
frontend/src/types/api.ts — change both in the same edit."""

from datetime import date, datetime
from urllib.parse import urlparse
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


Grade = Literal["A", "B", "C", "FAQ"]


# ---------------------------------------------------------------- me / onboarding
class MeOut(ORM):
    id: str
    email: str | None
    full_name: str | None
    phone: str | None
    role: str | None
    language: str
    status: str
    district_id: int | None
    onboarded: bool
    trader_verification: str | None = None  # pending | verified | rejected (traders only)
    trader_verification_note: str | None = None
    trader_gstin_format_valid: bool | None = None
    trader_verification_provider: str | None = None
    trader_verification_checked_at: datetime | None = None
    trader_gstin: str | None = None
    is_demo: bool = False
    details: dict[str, str | float | list[str] | None] = {}


class OnboardingIn(BaseModel):
    role: Literal["farmer", "trader", "storage_manager"]
    full_name: str = Field(min_length=2, max_length=120)
    phone: str = Field(pattern=r"^[6-9]\d{9}$")
    district_id: int
    language: Literal["en", "mr"] = "en"
    village: str | None = Field(default=None, max_length=120)
    taluka: str | None = Field(default=None, max_length=120)
    land_acres: float | None = Field(default=None, gt=0, le=10000)
    fpo_name: str | None = Field(default=None, max_length=160)
    business_name: str | None = Field(default=None, max_length=160)
    gstin: str | None = Field(default=None, min_length=15, max_length=15)
    apmc_license_no: str | None = Field(default=None, max_length=60)
    details: dict[str, str | float | list[str] | None] = {}

    @model_validator(mode="after")
    def _trader_needs_business(self):
        if self.role == "trader" and (not (self.business_name and self.business_name.strip()) or not self.gstin):
            raise ValueError("business_name and gstin are required for traders")
        return self


class MePatch(BaseModel):
    language: Literal["en", "mr"] | None = None
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    phone: str | None = Field(default=None, pattern=r"^[6-9]\d{9}$")
    details: dict[str, str | float | list[str] | None] | None = None


class TraderGstinIn(BaseModel):
    gstin: str = Field(min_length=15, max_length=15)


# ---------------------------------------------------------------- reference
class DistrictOut(ORM):
    id: int
    code: str
    name_en: str
    name_mr: str


class MarketOut(ORM):
    id: int
    name_en: str
    name_mr: str
    district_id: int


class CropOut(ORM):
    id: int
    code: str
    name_en: str
    name_mr: str
    category: str


class ReferenceOut(BaseModel):
    districts: list[DistrictOut]
    markets: list[MarketOut]
    crops: list[CropOut]


class CropReferenceOut(ORM):
    id: str
    crop_id: int
    variety: str | None
    crop_duration_days_min: int | None
    crop_duration_days_max: int | None
    maturity_indicators_en: str | None
    maturity_indicators_mr: str | None
    handling_notes: str | None
    storage_temp_c_min: float | None
    storage_temp_c_max: float | None
    storage_rh_min: int | None
    storage_rh_max: int | None
    storage_life_days_min: int | None
    storage_life_days_max: int | None
    source_name: str
    source_url: str | None
    source_citation: str
    reliability: str
    last_reviewed_at: date | None
    status: str
    version: int
    verified_at: datetime | None


class CropReferenceIn(BaseModel):
    crop_id: int
    variety: str | None = Field(default=None, max_length=80)
    crop_duration_days_min: int | None = Field(default=None, gt=0, le=2000)
    crop_duration_days_max: int | None = Field(default=None, gt=0, le=2000)
    maturity_indicators_en: str | None = None
    maturity_indicators_mr: str | None = None
    handling_notes: str | None = Field(default=None, max_length=4000)
    storage_temp_c_min: float | None = Field(default=None, ge=-30, le=40)
    storage_temp_c_max: float | None = Field(default=None, ge=-30, le=40)
    storage_rh_min: int | None = Field(default=None, ge=0, le=100)
    storage_rh_max: int | None = Field(default=None, ge=0, le=100)
    storage_life_days_min: int | None = Field(default=None, gt=0, le=1000)
    storage_life_days_max: int | None = Field(default=None, gt=0, le=1000)
    source_name: str = Field(min_length=3, max_length=200)
    source_url: str | None = Field(default=None, max_length=500)
    source_citation: str = Field(min_length=5)
    reliability: str = Field(default="admin_review_required", max_length=40)
    last_reviewed_at: date | None = None


# ---------------------------------------------------------------- harvest
class MediaOut(ORM):
    id: str
    entity_type: str
    entity_id: str
    secure_url: str
    format: str
    bytes: int
    width: int | None
    height: int | None
    created_at: datetime


class DeclarationIn(BaseModel):
    crop_id: int
    variety: str | None = Field(default=None, max_length=80)
    sowing_date: date | None = None
    area_acres: float | None = Field(default=None, gt=0, le=10000)
    expected_qty_kg: float = Field(gt=0, le=10_000_000)
    expected_from: date
    expected_to: date
    expected_grade: Grade | None = None
    district_id: int
    visible_to_buyers: bool = True

    @model_validator(mode="after")
    def _dates(self):
        if self.expected_to < self.expected_from:
            raise ValueError("expected_to must be on or after expected_from")
        return self


class DeclarationStatusIn(BaseModel):
    status: Literal["harvested", "cancelled"]


class MaturityEstimateOut(BaseModel):
    available: bool
    estimated_from: date | None = None
    estimated_to: date | None = None
    explanation: str
    source_name: str | None = None
    source_url: str | None = None
    source_citation: str | None = None
    reliability: str | None = None
    last_reviewed_at: date | None = None


class DeclarationOut(ORM):
    id: str
    farmer_id: str
    farmer_name: str | None = None
    crop_id: int
    variety: str | None
    sowing_date: date | None
    area_acres: float | None
    expected_qty_kg: float
    expected_from: date
    expected_to: date
    expected_grade: str | None
    district_id: int
    status: str
    visible_to_buyers: bool
    is_demo: bool
    created_at: datetime
    images: list[MediaOut] = []


class ListingIn(BaseModel):
    crop_id: int
    declaration_id: str | None = None
    variety: str | None = Field(default=None, max_length=80)
    grade: Grade | None = None
    total_qty_kg: float = Field(gt=0, le=10_000_000)
    asking_price_per_qtl: float | None = Field(default=None, gt=0, le=1_000_000)
    negotiable: bool = True
    available_from: date
    available_to: date | None = None
    district_id: int
    pickup_location: str | None = Field(default=None, max_length=200)

    @model_validator(mode="after")
    def _dates(self):
        if self.available_to and self.available_to < self.available_from:
            raise ValueError("available_to must be on or after available_from")
        return self


class ListingOut(ORM):
    id: str
    farmer_id: str
    farmer_name: str | None = None
    declaration_id: str | None
    crop_id: int
    variety: str | None
    grade: str | None
    total_qty_kg: float
    committed_qty_kg: float
    available_qty_kg: float = 0
    asking_price_per_qtl: float | None
    negotiable: bool
    available_from: date
    available_to: date | None
    district_id: int
    pickup_location: str | None
    status: str
    is_demo: bool
    created_at: datetime
    images: list[MediaOut] = []


# ---------------------------------------------------------------- requirements & matching
class RequirementIn(BaseModel):
    crop_id: int
    variety: str | None = Field(default=None, max_length=80)
    grade: Grade | None = None
    required_qty_kg: float = Field(gt=0, le=50_000_000)
    min_contribution_kg: float | None = Field(default=None, gt=0)
    target_price_per_qtl: float | None = Field(default=None, gt=0, le=1_000_000)
    price_negotiable: bool = True
    delivery_district_id: int
    delivery_from: date
    delivery_to: date
    allow_collective: bool = False
    notes: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def _checks(self):
        if self.delivery_to < self.delivery_from:
            raise ValueError("delivery_to must be on or after delivery_from")
        if self.allow_collective and not self.target_price_per_qtl:
            raise ValueError("Collective supply requires a target price per quintal")
        if self.min_contribution_kg and self.min_contribution_kg > self.required_qty_kg:
            raise ValueError("min_contribution_kg cannot exceed required_qty_kg")
        return self


class RequirementOut(ORM):
    id: str
    trader_id: str
    trader_name: str | None = None
    crop_id: int
    variety: str | None
    grade: str | None
    required_qty_kg: float
    min_contribution_kg: float | None
    target_price_per_qtl: float | None
    price_negotiable: bool
    delivery_district_id: int
    delivery_from: date
    delivery_to: date
    allow_collective: bool
    notes: str | None
    status: str
    is_demo: bool
    created_at: datetime
    contracted_qty_kg: float = 0  # deals from direct offers + confirmed pool deals
    pool_committed_qty_kg: float = 0
    pool_interested_qty_kg: float = 0
    pool_id: str | None = None


class MatchOut(BaseModel):
    kind: Literal["listing", "declaration", "requirement"]
    id: str
    crop_id: int
    counterparty_name: str | None
    district_id: int
    qty_kg: float
    price_per_qtl: float | None
    date_from: date
    date_to: date | None
    grade: str | None
    variety: str | None
    score: int
    breakdown: dict[str, int]
    is_demo: bool
    images: list[MediaOut] = []


# ---------------------------------------------------------------- offers & deals
class OfferIn(BaseModel):
    listing_id: str
    requirement_id: str | None = None
    qty_kg: float = Field(gt=0)
    price_per_qtl: float = Field(gt=0, le=1_000_000)
    delivery_date: date | None = None
    message: str | None = Field(default=None, max_length=1000)


class CounterIn(BaseModel):
    qty_kg: float = Field(gt=0)
    price_per_qtl: float = Field(gt=0, le=1_000_000)
    delivery_date: date | None = None
    message: str | None = Field(default=None, max_length=1000)


class RevisionOut(ORM):
    id: str
    revision_no: int
    proposed_by: str
    qty_kg: float
    price_per_qtl: float
    delivery_date: date | None
    message: str | None
    created_at: datetime


class OfferOut(ORM):
    id: str
    listing_id: str
    requirement_id: str | None
    farmer_id: str
    trader_id: str
    farmer_name: str | None = None
    trader_name: str | None = None
    crop_id: int
    status: str
    current_revision: int
    last_actor_id: str
    expires_at: datetime | None
    created_at: datetime
    updated_at: datetime
    latest: RevisionOut | None = None
    revisions: list[RevisionOut] = []
    can_respond: bool = False
    listing_images: list[MediaOut] = []


class DealOut(ORM):
    id: str
    source_type: str
    offer_id: str | None
    contribution_id: str | None
    requirement_id: str | None
    listing_id: str | None
    farmer_id: str
    trader_id: str
    farmer_name: str | None = None
    trader_name: str | None = None
    farmer_phone: str | None = None
    trader_phone: str | None = None
    crop_id: int
    qty_kg: float
    price_per_qtl: float
    delivery_date: date | None
    status: str
    created_at: datetime


# ---------------------------------------------------------------- collective supply
class InterestIn(BaseModel):
    qty_kg: float = Field(gt=0)
    note: str | None = Field(default=None, max_length=500)


class CommitIn(BaseModel):
    listing_id: str
    qty_kg: float = Field(gt=0)
    acknowledge: bool

    @model_validator(mode="after")
    def _ack(self):
        if not self.acknowledge:
            raise ValueError("You must acknowledge the commitment terms")
        return self


class ContributionOut(ORM):
    id: str
    pool_id: str
    farmer_id: str
    farmer_name: str | None = None
    farmer_district_id: int | None = None
    listing_id: str | None
    qty_kg: float
    status: str
    interested_at: datetime
    committed_at: datetime | None
    note: str | None


class PoolOut(ORM):
    id: str
    requirement_id: str
    target_qty_kg: float
    min_contribution_kg: float | None
    commit_deadline: date | None
    status: str
    committed_qty_kg: float = 0
    interested_qty_kg: float = 0
    contributor_count: int = 0
    requirement: RequirementOut | None = None
    contributions: list[ContributionOut] = []  # trader sees all; farmers see only their own
    my_contribution: ContributionOut | None = None


# ---------------------------------------------------------------- storage
class ChamberIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    capacity_kg: float = Field(gt=0, le=100_000_000)
    temp_c_min: float | None = Field(default=None, ge=-30, le=40)
    temp_c_max: float | None = Field(default=None, ge=-30, le=40)


class FacilityIn(BaseModel):
    name: str = Field(min_length=3, max_length=160)
    address: str = Field(min_length=5, max_length=300)
    state: str = Field(default="Maharashtra", min_length=2, max_length=80)
    city: str = Field(min_length=2, max_length=120)
    village: str = Field(min_length=2, max_length=120)
    pincode: str = Field(pattern=r"^\d{6}$")
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    google_maps_url: str = Field(min_length=10, max_length=1000)
    district_id: int
    facility_type: Literal["cold", "ambient", "controlled_atmosphere"] = "cold"
    contact_phone: str | None = Field(default=None, pattern=r"^[6-9]\d{9}$")
    description: str | None = Field(default=None, max_length=2000)
    rate_per_tonne_month: float = Field(gt=0, le=1_000_000)
    min_duration_days: int = Field(default=30, ge=1, le=365)
    chambers: list[ChamberIn] = Field(min_length=1, max_length=50)

    @model_validator(mode="after")
    def _location(self):
        host = (urlparse(self.google_maps_url).hostname or "").lower()
        if host not in {"www.google.com", "google.com", "maps.app.goo.gl", "goo.gl"}:
            raise ValueError("google_maps_url must be a Google Maps share link")
        return self


class FacilityPatch(BaseModel):
    description: str | None = Field(default=None, max_length=2000)
    contact_phone: str | None = Field(default=None, pattern=r"^[6-9]\d{9}$")
    rate_per_tonne_month: float | None = Field(default=None, gt=0, le=1_000_000)
    min_duration_days: int | None = Field(default=None, ge=1, le=365)
    address: str | None = Field(default=None, min_length=5, max_length=300)
    state: str | None = Field(default=None, min_length=2, max_length=80)
    city: str | None = Field(default=None, min_length=2, max_length=120)
    village: str | None = Field(default=None, min_length=2, max_length=120)
    pincode: str | None = Field(default=None, pattern=r"^\d{6}$")
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    google_maps_url: str | None = Field(default=None, min_length=10, max_length=1000)

    @model_validator(mode="after")
    def _coordinates_together(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("latitude and longitude must be updated together")
        if self.google_maps_url:
            host = (urlparse(self.google_maps_url).hostname or "").lower()
            if host not in {"www.google.com", "google.com", "maps.app.goo.gl", "goo.gl"}:
                raise ValueError("google_maps_url must be a Google Maps share link")
        return self


class CapacityOut(BaseModel):
    capacity_kg: float
    occupied_kg: float
    reserved_kg: float
    available_kg: float
    pending_kg: float


class ChamberOut(ORM):
    id: str
    facility_id: str
    name: str
    capacity_kg: float
    temp_c_min: float | None
    temp_c_max: float | None
    status: str
    capacity: CapacityOut | None = None


class FacilityOut(ORM):
    id: str
    manager_id: str
    manager_name: str | None = None
    name: str
    address: str
    state: str
    city: str
    village: str
    pincode: str
    latitude: float
    longitude: float
    google_maps_url: str
    district_id: int
    facility_type: str
    contact_phone: str | None
    description: str | None
    rate_per_tonne_month: float
    min_duration_days: int
    status: str
    review_note: str | None
    is_demo: bool
    created_at: datetime
    capacity: CapacityOut | None = None
    chambers: list[ChamberOut] = []
    images: list[MediaOut] = []


class BookingIn(BaseModel):
    facility_id: str
    chamber_id: str
    crop_id: int
    qty_kg: float = Field(gt=0, le=100_000_000)
    start_date: date
    end_date: date
    requester_note: str | None = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def _dates(self):
        if self.end_date <= self.start_date:
            raise ValueError("end_date must be after start_date")
        return self


class DecisionIn(BaseModel):
    note: str | None = Field(default=None, max_length=1000)


class BookingOut(ORM):
    id: str
    facility_id: str
    facility_name: str | None = None
    facility_address: str | None = None
    facility_contact_phone: str | None = None
    facility_latitude: float | None = None
    facility_longitude: float | None = None
    facility_google_maps_url: str | None = None
    chamber_id: str
    chamber_name: str | None = None
    requester_id: str
    requester_name: str | None = None
    requester_phone: str | None = None
    crop_id: int
    qty_kg: float
    received_qty_kg: float = 0
    start_date: date
    end_date: date
    rate_per_tonne_month: float
    estimated_cost: float
    status: str
    requester_note: str | None
    decision_note: str | None
    decided_at: datetime | None
    is_demo: bool
    created_at: datetime


class IntakeIn(BaseModel):
    qty_kg: float = Field(gt=0)
    received_on: date
    intake_condition: Literal["good", "fair", "poor"] = "good"
    recorded_temp_c: float | None = Field(default=None, ge=-30, le=50)
    recorded_rh: int | None = Field(default=None, ge=0, le=100)


class ReleaseIn(BaseModel):
    qty_kg: float = Field(gt=0)
    type: Literal["outbound", "loss"] = "outbound"
    note: str | None = Field(default=None, max_length=500)


class InspectionIn(BaseModel):
    inspected_on: date
    temp_c: float | None = Field(default=None, ge=-30, le=50)
    rh: int | None = Field(default=None, ge=0, le=100)
    condition: Literal["good", "watch", "poor"]
    notes: str | None = Field(default=None, max_length=1000)


class StorageLifeOut(BaseModel):
    status: Literal["within_reference_conditions", "outside_reference_conditions", "no_verified_reference"]
    earliest_end: date | None = None
    latest_end: date | None = None
    reference_temp_c_min: float | None = None
    reference_temp_c_max: float | None = None
    reference_rh_min: int | None = None
    reference_rh_max: int | None = None
    source_name: str | None = None
    source_citation: str | None = None
    latest_condition: str | None = None


class LotOut(ORM):
    id: str
    booking_id: str
    chamber_id: str
    chamber_name: str | None = None
    facility_id: str | None = None
    crop_id: int
    lot_code: str
    received_qty_kg: float
    current_qty_kg: float
    received_on: date
    intake_condition: str
    recorded_temp_c: float | None
    recorded_rh: int | None
    status: str
    owner_name: str | None = None
    last_inspected_on: date | None = None
    storage_life: StorageLifeOut | None = None
    is_demo: bool


class AlertOut(ORM):
    id: str
    facility_id: str
    lot_id: str | None
    booking_id: str | None
    type: str
    severity: str
    params: dict
    resolved_at: datetime | None
    created_at: datetime


class ManagerDashboardOut(BaseModel):
    facilities: list[FacilityOut]
    pending_bookings: int
    active_lots: int
    open_alerts: int


# ---------------------------------------------------------------- prices
class PriceOut(ORM):
    id: str
    crop_id: int
    market_id: int
    variety: str
    price_date: date
    min_price: float
    max_price: float
    modal_price: float
    source: str
    source_ref: str | None
    last_updated_at: datetime


class PriceIn(BaseModel):
    crop_id: int
    market_id: int
    variety: str = Field(default="", max_length=80)
    price_date: date
    min_price: float = Field(gt=0, le=1_000_000)
    max_price: float = Field(gt=0, le=1_000_000)
    modal_price: float = Field(gt=0, le=1_000_000)
    source_ref: str = Field(min_length=3, max_length=300)

    @model_validator(mode="after")
    def _order(self):
        if not (self.min_price <= self.modal_price <= self.max_price):
            raise ValueError("Prices must satisfy min <= modal <= max")
        return self


# ---------------------------------------------------------------- notifications / admin / dashboard
class NotificationOut(ORM):
    id: str
    type: str
    params: dict
    link_path: str | None
    read_at: datetime | None
    created_at: datetime


class NotificationListOut(BaseModel):
    items: list[NotificationOut]
    unread: int


class AdminUserOut(ORM):
    id: str
    email: str | None
    full_name: str | None
    phone: str | None
    role: str | None
    status: str
    district_id: int | None
    created_at: datetime
    trader_verification: str | None = None
    business_name: str | None = None
    gstin: str | None = None
    apmc_license_no: str | None = None
    trader_gstin_format_valid: bool | None = None
    trader_verification_provider: str | None = None
    trader_verification_checked_at: datetime | None = None


class RoleIn(BaseModel):
    role: Literal["farmer", "trader", "storage_manager", "admin"]


class UserStatusIn(BaseModel):
    status: Literal["active", "suspended"]


class AdminOverviewOut(BaseModel):
    users_by_role: dict[str, int]
    pending_traders: int
    pending_facilities: int
    open_requirements: int
    active_listings: int
    deals: int
    draft_references: int


class DashboardOut(BaseModel):
    counts: dict[str, float]


class OkOut(BaseModel):
    ok: bool = True


# ---------------------------------------------------------------- assistant
class AssistantIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


class AssistantDraft(BaseModel):
    kind: Literal["requirement", "offer"]
    payload: dict
    summary: list[str]
    status: Literal["pending", "submitted", "discarded"] = "pending"
    result_id: str | None = None


class AssistantMeta(BaseModel):
    tools: list[str] = []
    drafts: list[AssistantDraft] = []


class AssistantMessageOut(ORM):
    id: str
    role: str
    content: str
    created_at: datetime
    meta: AssistantMeta | None = None


class DraftStatusIn(BaseModel):
    status: Literal["submitted", "discarded"]
    result_id: str | None = Field(default=None, max_length=64)


# ---------------------------------------------------------------- calculators
class SellStoreIn(BaseModel):
    qty_qtl: float = Field(gt=0, le=1_000_000)
    price_now_per_qtl: float = Field(ge=0, le=1_000_000)
    assumed_future_price_per_qtl: float = Field(ge=0, le=1_000_000)
    storage_months: float = Field(ge=0, le=24)
    storage_rate_per_qtl_month: float | None = Field(default=None, ge=0, le=100_000)
    storage_rate_per_tonne_month: float | None = Field(default=None, ge=0, le=1_000_000)
    transport_cost: float = Field(default=0, ge=0)
    handling_cost: float = Field(default=0, ge=0)
    wastage_pct: float = Field(default=0, ge=0, le=100)


class SellStoreOut(BaseModel):
    inputs: SellStoreIn
    sell_now_gross: float
    sell_now_net: float
    stored_qty_after_wastage_qtl: float
    wastage_qty_qtl: float
    store_gross: float
    storage_cost: float
    store_net: float
    difference: float  # store_net - sell_now_net (positive = storing estimated better)
    breakeven_future_price_per_qtl: float | None
    verdict: Literal["store_estimated_better", "sell_now_estimated_better", "equal"]
    labels: list[str]
