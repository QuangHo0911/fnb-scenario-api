"""add business_id and business_url to raw_reviews and scenarios

Revision ID: 0003_add_business_id_url
Revises: 0002_hardening_constraints
Create Date: 2026-12-30 02:20:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_add_business_id_url"
down_revision: str | Sequence[str] | None = "0002_hardening_constraints"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("raw_reviews") as batch_op:
        batch_op.add_column(sa.Column("business_id", sa.String(length=160), nullable=True))
        batch_op.add_column(sa.Column("business_url", sa.String(length=500), nullable=True))
        batch_op.create_index("ix_raw_reviews_business_id", ["business_id"], unique=False)

    with op.batch_alter_table("scenarios") as batch_op:
        batch_op.add_column(sa.Column("business_id", sa.String(length=160), nullable=True))
        batch_op.add_column(sa.Column("business_url", sa.String(length=500), nullable=True))
        batch_op.create_index("ix_scenarios_business_id", ["business_id"], unique=False)


def downgrade() -> None:
    with op.batch_alter_table("scenarios") as batch_op:
        batch_op.drop_index("ix_scenarios_business_id")
        batch_op.drop_column("business_url")
        batch_op.drop_column("business_id")

    with op.batch_alter_table("raw_reviews") as batch_op:
        batch_op.drop_index("ix_raw_reviews_business_id")
        batch_op.drop_column("business_url")
        batch_op.drop_column("business_id")
