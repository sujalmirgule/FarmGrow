"""Crop reference governance fields.

Revision ID: c372e7a8b6d1
Revises: b648cf18d7f2
"""
<<<<<<< HEAD
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "c372e7a8b6d1"
down_revision: Union[str, Sequence[str], None] = "b648cf18d7f2"
=======
from alembic import op
import sqlalchemy as sa

revision = "c372e7a8b6d1"
down_revision = "b648cf18d7f2"
>>>>>>> Sanjay
branch_labels = None
depends_on = None

def upgrade() -> None:
<<<<<<< HEAD
    op.add_column("crop_reference_data", sa.Column("variety", sa.String(length=80), nullable=True))
    op.add_column("crop_reference_data", sa.Column("handling_notes", sa.Text(), nullable=True))
    op.add_column("crop_reference_data", sa.Column("reliability", sa.String(length=40), nullable=False, server_default="draft"))
    op.add_column("crop_reference_data", sa.Column("last_reviewed_at", sa.Date(), nullable=True))
=======
    op.add_column("crop_reference_data", sa.Column("variety", sa.String(80)))
    op.add_column("crop_reference_data", sa.Column("handling_notes", sa.Text))
    op.add_column("crop_reference_data", sa.Column("reliability", sa.String(40), nullable=False, server_default="draft"))
    op.add_column("crop_reference_data", sa.Column("last_reviewed_at", sa.Date))
>>>>>>> Sanjay
    op.create_index("ix_crop_reference_data_variety", "crop_reference_data", ["variety"])

def downgrade() -> None:
    op.drop_index("ix_crop_reference_data_variety", table_name="crop_reference_data")
    op.drop_column("crop_reference_data", "last_reviewed_at")
    op.drop_column("crop_reference_data", "reliability")
    op.drop_column("crop_reference_data", "handling_notes")
    op.drop_column("crop_reference_data", "variety")