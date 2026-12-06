"""SQLAlchemy ORM models for FarmGrow. Quantities are stored in kg, money in INR.
Every schema change goes through an Alembic migration (backend/alembic)."""

import uuid
from datetime import date, datetime, timezone

from sqlalchemy import (
    JSON, Boolean, CheckConstraint, Date, DateTime, ForeignKey, Integer, Numeric, String, Text,
    UniqueConstraint, func,
)
from sqlalchemy.orm import Mapped, mapped_column

from lib.db import Base


def _uuid() -> str:
    return str(uuid.uuid4())


Qty = Numeric(14, 2, asdecimal=False)
Money = Numeric(14, 2, asdecimal=False)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=lambda: datetime.now(timezone.utc)
    )


# ---------------------------------------------------------------- reference data
class District(Base):
    __tablename__ = "districts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(10), unique=True)
    name_en: Mapped[str] = mapped_column(String(80))
    name_mr: Mapped[str] = mapped_column(String(80))


class Market(Base):
    __tablename__ = "markets"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name_en: Mapped[str] = mapped_column(String(120))
    name_mr: Mapped[str] = mapped_column(String(120))
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"), index=True)


class Crop(Base):
    __tablename__ = "crops"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True)
    name_en: Mapped[str] = mapped_column(String(80))
    name_mr: Mapped[str] = mapped_column(String(80))
    category: Mapped[str] = mapped_column(String(40))


class CropReference(Base, TimestampMixin):
    """Crop-specific reference data. Only status='verified' rows are shown or used."""
    __tablename__ = "crop_reference_data"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    crop_id: Mapped[int] = mapped_column(ForeignKey("crops.id"), index=True)
    variety: Mapped[str | None] = mapped_column(String(80), index=True)
    crop_duration_days_min: Mapped[int | None] = mapped_column(Integer)
    crop_duration_days_max: Mapped[int | None] = mapped_column(Integer)
    maturity_indicators_en: Mapped[str | None] = mapped_column(Text)
    maturity_indicators_mr: Mapped[str | None] = mapped_column(Text)
    handling_notes: Mapped[str | None] = mapped_column(Text)
    storage_temp_c_min: Mapped[float | None] = mapped_column(Numeric(5, 1, asdecimal=False))
    storage_temp_c_max: Mapped[float | None] = mapped_column(Numeric(5, 1, asdecimal=False))
    storage_rh_min: Mapped[int | None] = mapped_column(Integer)
    storage_rh_max: Mapped[int | None] = mapped_column(Integer)
    storage_life_days_min: Mapped[int | None] = mapped_column(Integer)
    storage_life_days_max: Mapped[int | None] = mapped_column(Integer)
    source_name: Mapped[str] = mapped_column(String(200))
    source_url: Mapped[str | None] = mapped_column(String(500))
    source_citation: Mapped[str] = mapped_column(Text)
    reliability: Mapped[str] = mapped_column(String(40), default="draft")
    last_reviewed_at: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), default="draft", index=True)  # draft | verified | retired
    version: Mapped[int] = mapped_column(Integer, default=1)
    verified_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class MarketPrice(Base):
    __tablename__ = "market_prices"
    __table_args__ = (UniqueConstraint("crop_id", "market_id", "variety", "price_date", "source", name="uq_price"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    crop_id: Mapped[int] = mapped_column(ForeignKey("crops.id"), index=True)
    market_id: Mapped[int] = mapped_column(ForeignKey("markets.id"), index=True)
    variety: Mapped[str] = mapped_column(String(80), default="")
    price_date: Mapped[date] = mapped_column(Date, index=True)
    min_price: Mapped[float] = mapped_column(Money)
    max_price: Mapped[float] = mapped_column(Money)
    modal_price: Mapped[float] = mapped_column(Money)
    source: Mapped[str] = mapped_column(String(20))  # agmarknet | admin_entered | demo
    source_ref: Mapped[str | None] = mapped_column(String(300))
    entered_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    last_updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# ---------------------------------------------------------------- identity
class User(Base, TimestampMixin):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    clerk_user_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    email: Mapped[str | None] = mapped_column(String(254))
    full_name: Mapped[str | None] = mapped_column(String(120))
    phone: Mapped[str | None] = mapped_column(String(20))
    role: Mapped[str | None] = mapped_column(String(20), index=True)  # farmer|trader|storage_manager|admin
    language: Mapped[str] = mapped_column(String(2), default="en")
    status: Mapped[str] = mapped_column(String(20), default="active")  # active | suspended
    district_id: Mapped[int | None] = mapped_column(ForeignKey("districts.id"))
    env: Mapped[str | None] = mapped_column(String(10))
    onboarded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    # Role-specific signup details (pincode, address, main crops, business/storage type, capacity...)
    details: Mapped[dict | None] = mapped_column(JSON, default=dict)


class AssistantMessage(Base, TimestampMixin):
    __tablename__ = "assistant_messages"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    role: Mapped[str] = mapped_column(String(10))  # user | assistant
    content: Mapped[str] = mapped_column(Text)
    # {"tools": [names used], "drafts": [{kind, payload, summary, status, result_id}]}
    meta: Mapped[dict | None] = mapped_column(JSON, default=dict)


class FarmerProfile(Base):
    __tablename__ = "farmer_profiles"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    village: Mapped[str | None] = mapped_column(String(120))
    taluka: Mapped[str | None] = mapped_column(String(120))
    land_acres: Mapped[float | None] = mapped_column(Numeric(8, 2, asdecimal=False))
    fpo_name: Mapped[str | None] = mapped_column(String(160))


class TraderProfile(Base):
    __tablename__ = "trader_profiles"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    business_name: Mapped[str] = mapped_column(String(160))
    gstin: Mapped[str | None] = mapped_column(String(15))
    apmc_license_no: Mapped[str | None] = mapped_column(String(60))
    verification_status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    gstin_format_valid: Mapped[bool] = mapped_column(Boolean, default=False)
    verification_provider: Mapped[str | None] = mapped_column(String(60))
    verification_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verification_response: Mapped[dict | None] = mapped_column(JSON)
    verification_attempts: Mapped[int] = mapped_column(Integer, default=0)
    verification_note: Mapped[str | None] = mapped_column(Text)
    verified_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


# ---------------------------------------------------------------- supply
class HarvestDeclaration(Base, TimestampMixin):
    __tablename__ = "harvest_declarations"
    __table_args__ = (
        CheckConstraint("expected_qty_kg > 0", name="ck_decl_qty"),
        CheckConstraint("expected_to >= expected_from", name="ck_decl_dates"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    farmer_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    crop_id: Mapped[int] = mapped_column(ForeignKey("crops.id"), index=True)
    variety: Mapped[str | None] = mapped_column(String(80))
    sowing_date: Mapped[date | None] = mapped_column(Date)
    area_acres: Mapped[float | None] = mapped_column(Numeric(8, 2, asdecimal=False))
    expected_qty_kg: Mapped[float] = mapped_column(Qty)
    expected_from: Mapped[date] = mapped_column(Date, index=True)
    expected_to: Mapped[date] = mapped_column(Date)
    expected_grade: Mapped[str | None] = mapped_column(String(10))
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"))
    status: Mapped[str] = mapped_column(String(20), default="declared", index=True)  # declared|harvested|listed|cancelled
    visible_to_buyers: Mapped[bool] = mapped_column(Boolean, default=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)


class MediaAsset(Base, TimestampMixin):
    """Cloudinary-backed image metadata. The provider secret never leaves the backend."""
    __tablename__ = "media_assets"
    __table_args__ = (UniqueConstraint("entity_type", "entity_id", "public_id", name="uq_media_asset"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    entity_type: Mapped[str] = mapped_column(String(20), index=True)  # declaration | listing | facility
    entity_id: Mapped[str] = mapped_column(String(36), index=True)
    public_id: Mapped[str] = mapped_column(String(400), unique=True)
    secure_url: Mapped[str] = mapped_column(String(1000))
    format: Mapped[str] = mapped_column(String(12))
    bytes: Mapped[int] = mapped_column(Integer)
    width: Mapped[int | None] = mapped_column(Integer)
    height: Mapped[int | None] = mapped_column(Integer)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)


class HarvestListing(Base, TimestampMixin):
    __tablename__ = "harvest_listings"
    __table_args__ = (
        CheckConstraint("total_qty_kg > 0", name="ck_listing_qty"),
        CheckConstraint("committed_qty_kg >= 0 AND committed_qty_kg <= total_qty_kg", name="ck_listing_committed"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    farmer_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    declaration_id: Mapped[str | None] = mapped_column(ForeignKey("harvest_declarations.id"))
    crop_id: Mapped[int] = mapped_column(ForeignKey("crops.id"), index=True)
    variety: Mapped[str | None] = mapped_column(String(80))
    grade: Mapped[str | None] = mapped_column(String(10))
    total_qty_kg: Mapped[float] = mapped_column(Qty)
    committed_qty_kg: Mapped[float] = mapped_column(Qty, default=0)
    asking_price_per_qtl: Mapped[float | None] = mapped_column(Money)
    negotiable: Mapped[bool] = mapped_column(Boolean, default=True)
    available_from: Mapped[date] = mapped_column(Date)
    available_to: Mapped[date | None] = mapped_column(Date)
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"), index=True)
    pickup_location: Mapped[str | None] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(20), default="active", index=True)  # active|sold_out|withdrawn
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)


# ---------------------------------------------------------------- demand
class BuyerRequirement(Base, TimestampMixin):
    __tablename__ = "buyer_requirements"
    __table_args__ = (
        CheckConstraint("required_qty_kg > 0", name="ck_req_qty"),
        CheckConstraint("delivery_to >= delivery_from", name="ck_req_dates"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    trader_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    crop_id: Mapped[int] = mapped_column(ForeignKey("crops.id"), index=True)
    variety: Mapped[str | None] = mapped_column(String(80))
    grade: Mapped[str | None] = mapped_column(String(10))
    required_qty_kg: Mapped[float] = mapped_column(Qty)
    min_contribution_kg: Mapped[float | None] = mapped_column(Qty)
    target_price_per_qtl: Mapped[float | None] = mapped_column(Money)
    price_negotiable: Mapped[bool] = mapped_column(Boolean, default=True)
    delivery_district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"))
    delivery_from: Mapped[date] = mapped_column(Date)
    delivery_to: Mapped[date] = mapped_column(Date)
    allow_collective: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="open", index=True)  # open|fulfilled|closed|cancelled
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)


class Offer(Base, TimestampMixin):
    __tablename__ = "offers"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    listing_id: Mapped[str] = mapped_column(ForeignKey("harvest_listings.id"), index=True)
    requirement_id: Mapped[str | None] = mapped_column(ForeignKey("buyer_requirements.id"), index=True)
    farmer_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    trader_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    crop_id: Mapped[int] = mapped_column(ForeignKey("crops.id"))
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    # pending | countered | accepted | rejected | withdrawn | expired
    current_revision: Mapped[int] = mapped_column(Integer, default=1)
    last_actor_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)


class OfferRevision(Base):
    __tablename__ = "offer_revisions"
    __table_args__ = (UniqueConstraint("offer_id", "revision_no", name="uq_offer_rev"),
                      CheckConstraint("qty_kg > 0 AND price_per_qtl > 0", name="ck_rev_vals"))
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    offer_id: Mapped[str] = mapped_column(ForeignKey("offers.id", ondelete="CASCADE"), index=True)
    revision_no: Mapped[int] = mapped_column(Integer)
    proposed_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    qty_kg: Mapped[float] = mapped_column(Qty)
    price_per_qtl: Mapped[float] = mapped_column(Money)
    delivery_date: Mapped[date | None] = mapped_column(Date)
    message: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Deal(Base, TimestampMixin):
    """A recorded agreement between two parties. FarmGrow does not guarantee payment or delivery."""
    __tablename__ = "deals"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    source_type: Mapped[str] = mapped_column(String(10))  # offer | pool
    offer_id: Mapped[str | None] = mapped_column(ForeignKey("offers.id"), unique=True)
    contribution_id: Mapped[str | None] = mapped_column(ForeignKey("pool_contributions.id"), unique=True)
    requirement_id: Mapped[str | None] = mapped_column(ForeignKey("buyer_requirements.id"), index=True)
    listing_id: Mapped[str | None] = mapped_column(ForeignKey("harvest_listings.id"))
    farmer_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    trader_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    crop_id: Mapped[int] = mapped_column(ForeignKey("crops.id"))
    qty_kg: Mapped[float] = mapped_column(Qty)
    price_per_qtl: Mapped[float] = mapped_column(Money)
    delivery_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), default="confirmed")  # confirmed|completed|cancelled


# ---------------------------------------------------------------- collective supply
class CollectivePool(Base, TimestampMixin):
    __tablename__ = "collective_pools"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    requirement_id: Mapped[str] = mapped_column(ForeignKey("buyer_requirements.id"), unique=True)
    target_qty_kg: Mapped[float] = mapped_column(Qty)
    min_contribution_kg: Mapped[float | None] = mapped_column(Qty)
    commit_deadline: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), default="forming")
    # forming | target_reached | buyer_confirmed | cancelled


class PoolContribution(Base, TimestampMixin):
    """Interest and commitment are separate states; only an explicit farmer action commits."""
    __tablename__ = "pool_contributions"
    __table_args__ = (UniqueConstraint("pool_id", "farmer_id", name="uq_pool_farmer"),
                      CheckConstraint("qty_kg > 0", name="ck_contrib_qty"))
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    pool_id: Mapped[str] = mapped_column(ForeignKey("collective_pools.id", ondelete="CASCADE"), index=True)
    farmer_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    listing_id: Mapped[str | None] = mapped_column(ForeignKey("harvest_listings.id"))
    qty_kg: Mapped[float] = mapped_column(Qty)
    status: Mapped[str] = mapped_column(String(20), default="interested", index=True)
    # interested | invited | committed | confirmed | withdrawn | declined
    interested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    committed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    note: Mapped[str | None] = mapped_column(Text)


# ---------------------------------------------------------------- cold storage
class StorageFacility(Base, TimestampMixin):
    __tablename__ = "storage_facilities"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    manager_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(160))
    address: Mapped[str] = mapped_column(String(300))
    state: Mapped[str] = mapped_column(String(80), default="Maharashtra")
    city: Mapped[str] = mapped_column(String(120))
    village: Mapped[str] = mapped_column(String(120))
    pincode: Mapped[str] = mapped_column(String(6))
    latitude: Mapped[float] = mapped_column(Numeric(9, 6, asdecimal=False))
    longitude: Mapped[float] = mapped_column(Numeric(9, 6, asdecimal=False))
    google_maps_url: Mapped[str] = mapped_column(String(1000))
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"), index=True)
    facility_type: Mapped[str] = mapped_column(String(30), default="cold")  # cold|ambient|controlled_atmosphere
    contact_phone: Mapped[str | None] = mapped_column(String(20))
    description: Mapped[str | None] = mapped_column(Text)
    rate_per_tonne_month: Mapped[float] = mapped_column(Money)
    min_duration_days: Mapped[int] = mapped_column(Integer, default=30)
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)  # pending|approved|rejected|suspended
    review_note: Mapped[str | None] = mapped_column(Text)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)


class StorageChamber(Base, TimestampMixin):
    __tablename__ = "storage_chambers"
    __table_args__ = (CheckConstraint("capacity_kg > 0", name="ck_chamber_cap"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    facility_id: Mapped[str] = mapped_column(ForeignKey("storage_facilities.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(80))
    capacity_kg: Mapped[float] = mapped_column(Qty)
    temp_c_min: Mapped[float | None] = mapped_column(Numeric(5, 1, asdecimal=False))
    temp_c_max: Mapped[float | None] = mapped_column(Numeric(5, 1, asdecimal=False))
    status: Mapped[str] = mapped_column(String(20), default="active")  # active | maintenance


class StorageBooking(Base, TimestampMixin):
    __tablename__ = "storage_bookings"
    __table_args__ = (CheckConstraint("qty_kg > 0", name="ck_booking_qty"),
                      CheckConstraint("end_date > start_date", name="ck_booking_dates"))
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    facility_id: Mapped[str] = mapped_column(ForeignKey("storage_facilities.id"), index=True)
    chamber_id: Mapped[str] = mapped_column(ForeignKey("storage_chambers.id"), index=True)
    requester_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    crop_id: Mapped[int] = mapped_column(ForeignKey("crops.id"))
    qty_kg: Mapped[float] = mapped_column(Qty)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    rate_per_tonne_month: Mapped[float] = mapped_column(Money)
    estimated_cost: Mapped[float] = mapped_column(Money)
    status: Mapped[str] = mapped_column(String(20), default="requested", index=True)
    # requested | approved | rejected | cancelled | active | completed
    requester_note: Mapped[str | None] = mapped_column(Text)
    decision_note: Mapped[str | None] = mapped_column(Text)
    decided_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)


class StorageLot(Base, TimestampMixin):
    """Physically received inventory (separate from the reservation in storage_bookings)."""
    __tablename__ = "storage_lots"
    __table_args__ = (CheckConstraint("current_qty_kg >= 0 AND current_qty_kg <= received_qty_kg", name="ck_lot_qty"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    booking_id: Mapped[str] = mapped_column(ForeignKey("storage_bookings.id"), index=True)
    chamber_id: Mapped[str] = mapped_column(ForeignKey("storage_chambers.id"), index=True)
    crop_id: Mapped[int] = mapped_column(ForeignKey("crops.id"))
    lot_code: Mapped[str] = mapped_column(String(40))
    received_qty_kg: Mapped[float] = mapped_column(Qty)
    current_qty_kg: Mapped[float] = mapped_column(Qty)
    received_on: Mapped[date] = mapped_column(Date)
    intake_condition: Mapped[str] = mapped_column(String(20), default="good")  # good|fair|poor
    recorded_temp_c: Mapped[float | None] = mapped_column(Numeric(5, 1, asdecimal=False))
    recorded_rh: Mapped[int | None] = mapped_column(Integer)
    reference_id: Mapped[str | None] = mapped_column(ForeignKey("crop_reference_data.id"))
    status: Mapped[str] = mapped_column(String(20), default="in_storage", index=True)
    # in_storage | partially_released | released
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)


class StorageMovement(Base):
    __tablename__ = "storage_movements"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    lot_id: Mapped[str] = mapped_column(ForeignKey("storage_lots.id", ondelete="CASCADE"), index=True)
    type: Mapped[str] = mapped_column(String(20))  # inbound | outbound | loss
    qty_kg: Mapped[float] = mapped_column(Qty)
    recorded_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Inspection(Base):
    __tablename__ = "inspections"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    lot_id: Mapped[str] = mapped_column(ForeignKey("storage_lots.id", ondelete="CASCADE"), index=True)
    inspected_on: Mapped[date] = mapped_column(Date)
    temp_c: Mapped[float | None] = mapped_column(Numeric(5, 1, asdecimal=False))
    rh: Mapped[int | None] = mapped_column(Integer)
    condition: Mapped[str] = mapped_column(String(20))  # good | watch | poor
    notes: Mapped[str | None] = mapped_column(Text)
    recorded_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class StorageAlert(Base):
    __tablename__ = "storage_alerts"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    facility_id: Mapped[str] = mapped_column(ForeignKey("storage_facilities.id", ondelete="CASCADE"), index=True)
    lot_id: Mapped[str | None] = mapped_column(ForeignKey("storage_lots.id", ondelete="CASCADE"))
    booking_id: Mapped[str | None] = mapped_column(ForeignKey("storage_bookings.id", ondelete="CASCADE"))
    type: Mapped[str] = mapped_column(String(40))
    # storage_life_nearing | inspection_due | booking_end_nearing | reading_out_of_range
    severity: Mapped[str] = mapped_column(String(10), default="warning")  # info | warning | critical
    params: Mapped[dict] = mapped_column(JSON, default=dict)
    dedupe_key: Mapped[str] = mapped_column(String(200), unique=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# ---------------------------------------------------------------- notifications & audit
class Notification(Base):
    __tablename__ = "notifications"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    type: Mapped[str] = mapped_column(String(40))
    params: Mapped[dict] = mapped_column(JSON, default=dict)
    link_path: Mapped[str | None] = mapped_column(String(200))
    dedupe_key: Mapped[str | None] = mapped_column(String(200), unique=True)
    email_status: Mapped[str] = mapped_column(String(20), default="not_applicable")
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    actor_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(60))
    entity_type: Mapped[str] = mapped_column(String(40))
    entity_id: Mapped[str] = mapped_column(String(36))
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
