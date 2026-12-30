"""add v2 review enrichment columns on raw_reviews

Revision ID: 0005_review_enrichment_v2
Revises: 0004_multilingual_and_text_vi
Create Date: 2026-12-30 19:30:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from fnb_scenario_api.db.base import UTCDateTime

revision: str = "0005_review_enrichment_v2"
down_revision: str | Sequence[str] | None = "0004_multilingual_and_text_vi"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("raw_reviews") as batch_op:
        batch_op.add_column(sa.Column("source_place_id", sa.String(length=160), nullable=True))
        batch_op.add_column(sa.Column("text_en", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("original_language_raw", sa.String(length=32), nullable=True))
        batch_op.add_column(sa.Column("source_updated_at", UTCDateTime(), nullable=True))
        batch_op.add_column(sa.Column("is_local_guide", sa.Boolean(), nullable=True))
        batch_op.add_column(sa.Column("sub_ratings_json", sa.JSON(none_as_null=True), nullable=True))
        batch_op.add_column(sa.Column("review_attributes_json", sa.JSON(none_as_null=True), nullable=True))
        batch_op.add_column(sa.Column("owner_response_json", sa.JSON(none_as_null=True), nullable=True))
        batch_op.add_column(sa.Column("likes_count", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("views_count", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("image_count", sa.Integer(), nullable=True))

    # Backfill existing rows safely before setting NOT NULL constraints.
    op.execute("UPDATE raw_reviews SET sub_ratings_json = '{}' WHERE sub_ratings_json IS NULL")
    op.execute("UPDATE raw_reviews SET review_attributes_json = '{}' WHERE review_attributes_json IS NULL")
    op.execute("UPDATE raw_reviews SET image_count = 0 WHERE image_count IS NULL")

    with op.batch_alter_table("raw_reviews") as batch_op:
        batch_op.alter_column(
            "sub_ratings_json", existing_type=sa.JSON(none_as_null=True), nullable=False
        )
        batch_op.alter_column(
            "review_attributes_json", existing_type=sa.JSON(none_as_null=True), nullable=False
        )
        batch_op.alter_column("image_count", existing_type=sa.Integer(), nullable=False)
        batch_op.create_index("ix_raw_reviews_source_place_id", ["source_place_id"], unique=False)
        batch_op.create_index(
            "ix_raw_reviews_original_language_raw", ["original_language_raw"], unique=False
        )
        batch_op.create_index("ix_raw_reviews_is_local_guide", ["is_local_guide"], unique=False)
        batch_op.create_index("ix_raw_reviews_likes_count", ["likes_count"], unique=False)
        batch_op.create_index("ix_raw_reviews_image_count", ["image_count"], unique=False)
        batch_op.create_check_constraint(
            "ck_raw_reviews_likes_nonneg", "likes_count IS NULL OR likes_count >= 0"
        )
        batch_op.create_check_constraint(
            "ck_raw_reviews_views_nonneg", "views_count IS NULL OR views_count >= 0"
        )
        batch_op.create_check_constraint("ck_raw_reviews_image_count_nonneg", "image_count >= 0")


def downgrade() -> None:
    with op.batch_alter_table("raw_reviews") as batch_op:
        batch_op.drop_constraint("ck_raw_reviews_image_count_nonneg", type_="check")
        batch_op.drop_constraint("ck_raw_reviews_views_nonneg", type_="check")
        batch_op.drop_constraint("ck_raw_reviews_likes_nonneg", type_="check")
        batch_op.drop_index("ix_raw_reviews_image_count")
        batch_op.drop_index("ix_raw_reviews_likes_count")
        batch_op.drop_index("ix_raw_reviews_is_local_guide")
        batch_op.drop_index("ix_raw_reviews_original_language_raw")
        batch_op.drop_index("ix_raw_reviews_source_place_id")
        batch_op.drop_column("image_count")
        batch_op.drop_column("views_count")
        batch_op.drop_column("likes_count")
        batch_op.drop_column("owner_response_json")
        batch_op.drop_column("review_attributes_json")
        batch_op.drop_column("sub_ratings_json")
        batch_op.drop_column("is_local_guide")
        batch_op.drop_column("source_updated_at")
        batch_op.drop_column("original_language_raw")
        batch_op.drop_column("text_en")
        batch_op.drop_column("source_place_id")
