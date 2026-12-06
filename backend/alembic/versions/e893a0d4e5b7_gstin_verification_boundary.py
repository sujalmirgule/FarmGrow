"""Provider-neutral GSTIN verification audit fields.

Revision ID: e893a0d4e5b7
Revises: c372e7a8b6d1
"""
from alembic import op
import sqlalchemy as sa

revision = "e893a0d4e5b7"
down_revision = "c372e7a8b6d1"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.add_column("trader_profiles", sa.Column("gstin_format_valid", sa.Boolean, nullable=False, server_default=sa.false()))
    op.add_column("trader_profiles", sa.Column("verification_provider", sa.String(60)))
    op.add_column("trader_profiles", sa.Column("verification_checked_at", sa.DateTime(timezone=True)))
    op.add_column("trader_profiles", sa.Column("verification_response", sa.JSON))
    op.add_column("trader_profiles", sa.Column("verification_attempts", sa.Integer, nullable=False, server_default="0"))

def downgrade() -> None:
    for name in ("verification_attempts", "verification_response", "verification_checked_at", "verification_provider", "gstin_format_valid"): op.drop_column("trader_profiles", name)