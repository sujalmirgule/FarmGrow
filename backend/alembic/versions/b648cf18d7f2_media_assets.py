"""Cloudinary media metadata.

Revision ID: b648cf18d7f2
Revises: 02a595675db8
"""
<<<<<<< HEAD
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "b648cf18d7f2"
down_revision: Union[str, Sequence[str], None] = "02a595675db8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "media_assets",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("owner_id", sa.String(length=36), nullable=False),
        sa.Column("entity_type", sa.String(length=20), nullable=False),
        sa.Column("entity_id", sa.String(length=36), nullable=False),
        sa.Column("public_id", sa.String(length=400), nullable=False),
        sa.Column("secure_url", sa.String(length=1000), nullable=False),
        sa.Column("format", sa.String(length=12), nullable=False),
        sa.Column("bytes", sa.Integer(), nullable=False),
        sa.Column("width", sa.Integer(), nullable=True),
        sa.Column("height", sa.Integer(), nullable=True),
        sa.Column("is_demo", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("entity_type", "entity_id", "public_id", name="uq_media_asset"),
        sa.UniqueConstraint("public_id"),
    )
=======
from alembic import op
import sqlalchemy as sa

revision = "b648cf18d7f2"
down_revision = "02a595675db8"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table("media_assets", sa.Column("id", sa.String(36), primary_key=True), sa.Column("owner_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False), sa.Column("entity_type", sa.String(20), nullable=False), sa.Column("entity_id", sa.String(36), nullable=False), sa.Column("public_id", sa.String(400), nullable=False, unique=True), sa.Column("secure_url", sa.String(1000), nullable=False), sa.Column("format", sa.String(12), nullable=False), sa.Column("bytes", sa.Integer, nullable=False), sa.Column("width", sa.Integer), sa.Column("height", sa.Integer), sa.Column("is_demo", sa.Boolean, nullable=False, server_default=sa.false()), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False))
>>>>>>> Sanjay
    op.create_index("ix_media_assets_owner_id", "media_assets", ["owner_id"])
    op.create_index("ix_media_assets_entity_type", "media_assets", ["entity_type"])
    op.create_index("ix_media_assets_entity_id", "media_assets", ["entity_id"])

<<<<<<< HEAD

=======
>>>>>>> Sanjay
def downgrade() -> None:
    op.drop_table("media_assets")