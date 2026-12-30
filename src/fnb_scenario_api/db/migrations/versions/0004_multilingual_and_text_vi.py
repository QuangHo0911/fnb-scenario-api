"""add multilingual languages, text_vi, and translation_status on raw_reviews

Revision ID: 0004_multilingual_and_text_vi
Revises: 0003_add_business_id_url
Create Date: 2026-12-30 08:28:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_multilingual_and_text_vi"
down_revision: str | Sequence[str] | None = "0003_add_business_id_url"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_OLD_LANG_CHECK = "language IN ('vi', 'en', 'mixed', 'unknown')"
_NEW_LANG_CHECK = (
    "language IN ('vi', 'en', 'mixed', 'zh', 'ja', 'ko', 'de', 'fr', 'ru', 'th', 'other', 'unknown')"
)


def upgrade() -> None:
    with op.batch_alter_table("raw_reviews") as batch_op:
        batch_op.add_column(sa.Column("text_vi", sa.Text(), nullable=True))
        batch_op.add_column(
            sa.Column("translation_status", sa.String(length=24), nullable=True)
        )
        batch_op.drop_constraint("ck_raw_reviews_language", type_="check")
        batch_op.create_check_constraint("ck_raw_reviews_language", _NEW_LANG_CHECK)

    # Backfill existing rows safely before setting NOT NULL.
    op.execute(
        "UPDATE raw_reviews SET text_vi = text_original, translation_status = 'not_needed' "
        "WHERE language = 'vi' AND translation_status IS NULL"
    )
    op.execute(
        "UPDATE raw_reviews SET translation_status = 'pending' WHERE translation_status IS NULL"
    )

    with op.batch_alter_table("raw_reviews") as batch_op:
        batch_op.alter_column("translation_status", existing_type=sa.String(length=24), nullable=False)
        batch_op.create_index("ix_raw_reviews_translation_status", ["translation_status"], unique=False)
        batch_op.create_check_constraint(
            "ck_raw_reviews_translation_status",
            "translation_status IN ('not_needed', 'pending', 'translated')",
        )


def downgrade() -> None:
    # Coerce newly added language values back to 'unknown' so the narrower check constraint holds.
    op.execute(
        "UPDATE raw_reviews SET language = 'unknown' "
        "WHERE language NOT IN ('vi', 'en', 'mixed', 'unknown')"
    )
    with op.batch_alter_table("raw_reviews") as batch_op:
        batch_op.drop_constraint("ck_raw_reviews_translation_status", type_="check")
        batch_op.drop_index("ix_raw_reviews_translation_status")
        batch_op.drop_column("translation_status")
        batch_op.drop_column("text_vi")
        batch_op.drop_constraint("ck_raw_reviews_language", type_="check")
        batch_op.create_check_constraint("ck_raw_reviews_language", _OLD_LANG_CHECK)
