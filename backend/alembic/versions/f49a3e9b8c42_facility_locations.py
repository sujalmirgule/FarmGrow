<<<<<<< HEAD
"""Persist exact manager-entered facility locations.
=======
"""Persist exact facility location data.
>>>>>>> Sanjay

Revision ID: f49a3e9b8c42
Revises: e893a0d4e5b7
"""
<<<<<<< HEAD
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "f49a3e9b8c42"
down_revision: Union[str, Sequence[str], None] = "e893a0d4e5b7"
=======
from alembic import op
import sqlalchemy as sa

revision = "f49a3e9b8c42"
down_revision = "e893a0d4e5b7"
>>>>>>> Sanjay
branch_labels = None
depends_on = None

def upgrade() -> None:
<<<<<<< HEAD
    op.add_column("storage_facilities", sa.Column("state", sa.String(length=80), nullable=False, server_default="Maharashtra"))
    op.add_column("storage_facilities", sa.Column("city", sa.String(length=120), nullable=True))
    op.add_column("storage_facilities", sa.Column("village", sa.String(length=120), nullable=True))
    op.add_column("storage_facilities", sa.Column("pincode", sa.String(length=6), nullable=True))
    op.add_column("storage_facilities", sa.Column("latitude", sa.Numeric(9, 6), nullable=True))
    op.add_column("storage_facilities", sa.Column("longitude", sa.Numeric(9, 6), nullable=True))
    op.add_column("storage_facilities", sa.Column("google_maps_url", sa.String(length=1000), nullable=True))

def downgrade() -> None:
    for name in ("google_maps_url", "longitude", "latitude", "pincode", "village", "city", "state"):
        op.drop_column("storage_facilities", name)
=======
    op.add_column("storage_facilities", sa.Column("state", sa.String(80), nullable=False, server_default="Maharashtra"))
    op.add_column("storage_facilities", sa.Column("city", sa.String(120)))
    op.add_column("storage_facilities", sa.Column("village", sa.String(120)))
    op.add_column("storage_facilities", sa.Column("pincode", sa.String(6)))
    op.add_column("storage_facilities", sa.Column("latitude", sa.Numeric(9, 6)))
    op.add_column("storage_facilities", sa.Column("longitude", sa.Numeric(9, 6)))
    op.add_column("storage_facilities", sa.Column("google_maps_url", sa.String(1000)))

def downgrade() -> None:
    for name in ("google_maps_url", "longitude", "latitude", "pincode", "village", "city", "state"): op.drop_column("storage_facilities", name)
>>>>>>> Sanjay
