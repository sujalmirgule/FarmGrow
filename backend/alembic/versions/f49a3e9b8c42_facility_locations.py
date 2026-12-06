"""Persist exact facility location data.

Revision ID: f49a3e9b8c42
Revises: e893a0d4e5b7
"""
from alembic import op
import sqlalchemy as sa

revision = "f49a3e9b8c42"
down_revision = "e893a0d4e5b7"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.add_column("storage_facilities", sa.Column("state", sa.String(80), nullable=False, server_default="Maharashtra"))
    op.add_column("storage_facilities", sa.Column("city", sa.String(120)))
    op.add_column("storage_facilities", sa.Column("village", sa.String(120)))
    op.add_column("storage_facilities", sa.Column("pincode", sa.String(6)))
    op.add_column("storage_facilities", sa.Column("latitude", sa.Numeric(9, 6)))
    op.add_column("storage_facilities", sa.Column("longitude", sa.Numeric(9, 6)))
    op.add_column("storage_facilities", sa.Column("google_maps_url", sa.String(1000)))

def downgrade() -> None:
    for name in ("google_maps_url", "longitude", "latitude", "pincode", "village", "city", "state"): op.drop_column("storage_facilities", name)