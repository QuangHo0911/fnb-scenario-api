"""initial 2-layer fnb scenario schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-30 01:30:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial_schema"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "categories",
        sa.Column("category_code", sa.String(length=100), nullable=False),
        sa.Column("name_en", sa.String(length=160), nullable=False),
        sa.Column("name_vi", sa.String(length=160), nullable=False),
        sa.Column("places_api_type", sa.String(length=100), nullable=True),
        sa.Column("group_name", sa.String(length=80), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("source", sa.String(length=40), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("category_code"),
    )

    op.create_table(
        "source_category_mappings",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("platform", sa.String(length=50), nullable=False),
        sa.Column("raw_category", sa.String(length=160), nullable=False),
        sa.Column("raw_category_norm", sa.String(length=160), nullable=False),
        sa.Column("category_code", sa.String(length=100), nullable=True),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("review_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["category_code"], ["categories.category_code"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("platform", "raw_category_norm", name="uq_source_category_platform_norm"),
    )
    op.create_index(
        "ix_source_category_mappings_raw_category_norm",
        "source_category_mappings",
        ["raw_category_norm"],
        unique=False,
    )
    op.create_index(
        "ix_source_category_mappings_status",
        "source_category_mappings",
        ["status"],
        unique=False,
    )

    op.create_table(
        "raw_reviews",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("platform", sa.String(length=50), nullable=False),
        sa.Column("place_id", sa.String(length=160), nullable=True),
        sa.Column("business_name", sa.String(length=240), nullable=False),
        sa.Column("location", sa.String(length=3), nullable=False),
        sa.Column("district", sa.String(length=120), nullable=True),
        sa.Column("address", sa.String(length=400), nullable=True),
        sa.Column("raw_category", sa.String(length=160), nullable=False),
        sa.Column("raw_secondary_categories_json", sa.JSON(), nullable=False),
        sa.Column("primary_category_code", sa.String(length=100), nullable=True),
        sa.Column("secondary_category_codes_json", sa.JSON(), nullable=False),
        sa.Column("review_external_id", sa.String(length=160), nullable=True),
        sa.Column("dedupe_key", sa.String(length=64), nullable=False),
        sa.Column("text_original", sa.Text(), nullable=False),
        sa.Column("language", sa.String(length=16), nullable=False),
        sa.Column("rating", sa.Integer(), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("quality_score", sa.Integer(), nullable=False),
        sa.Column("score_breakdown_json", sa.JSON(), nullable=False),
        sa.Column("detected_aspects_json", sa.JSON(), nullable=False),
        sa.Column("detected_journey_stages_json", sa.JSON(), nullable=False),
        sa.Column("filter_status", sa.String(length=24), nullable=False),
        sa.Column("reject_reasons_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["primary_category_code"], ["categories.category_code"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("dedupe_key"),
    )
    for col in ("platform", "place_id", "location", "primary_category_code", "language", "rating", "quality_score", "filter_status"):
        op.create_index(f"ix_raw_reviews_{col}", "raw_reviews", [col], unique=False)

    op.create_table(
        "ingestion_quarantine",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("raw_review_id", sa.String(length=36), nullable=False),
        sa.Column("mapping_id", sa.Integer(), nullable=True),
        sa.Column("platform", sa.String(length=50), nullable=False),
        sa.Column("raw_category", sa.String(length=160), nullable=False),
        sa.Column("reason", sa.String(length=80), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["mapping_id"], ["source_category_mappings.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["raw_review_id"], ["raw_reviews.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("raw_review_id", "reason", name="uq_quarantine_review_reason"),
    )
    for col in ("raw_review_id", "mapping_id", "status"):
        op.create_index(f"ix_ingestion_quarantine_{col}", "ingestion_quarantine", [col], unique=False)

    op.create_table(
        "scenarios",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("scenario_title", sa.String(length=160), nullable=False),
        sa.Column("business_name", sa.String(length=240), nullable=False),
        sa.Column("primary_category_code", sa.String(length=100), nullable=False),
        sa.Column("secondary_category_codes_json", sa.JSON(), nullable=False),
        sa.Column("location", sa.String(length=3), nullable=False),
        sa.Column("district", sa.String(length=120), nullable=True),
        sa.Column("scenario_description", sa.Text(), nullable=False),
        sa.Column("sentiment", sa.String(length=16), nullable=False),
        sa.Column("rating_avg", sa.Float(), nullable=True),
        sa.Column("aspects_json", sa.JSON(), nullable=False),
        sa.Column("journey_stages_json", sa.JSON(), nullable=False),
        sa.Column("highlights_likes_json", sa.JSON(), nullable=False),
        sa.Column("highlights_dislikes_json", sa.JSON(), nullable=False),
        sa.Column("quality_score", sa.Integer(), nullable=False),
        sa.Column("review_count_used", sa.Integer(), nullable=False),
        sa.Column("is_synthesized", sa.Boolean(), nullable=False),
        sa.Column("source_platform", sa.String(length=50), nullable=False),
        sa.Column("place_id", sa.String(length=160), nullable=True),
        sa.Column("published_from", sa.DateTime(timezone=True), nullable=True),
        sa.Column("published_to", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["primary_category_code"], ["categories.category_code"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    for col in ("primary_category_code", "location", "sentiment", "quality_score", "is_synthesized"):
        op.create_index(f"ix_scenarios_{col}", "scenarios", [col], unique=False)

    op.create_table(
        "scenario_reviews",
        sa.Column("scenario_id", sa.String(length=36), nullable=False),
        sa.Column("raw_review_id", sa.String(length=36), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("linked_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["raw_review_id"], ["raw_reviews.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["scenario_id"], ["scenarios.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("scenario_id", "raw_review_id"),
    )
    op.create_index("ix_scenario_reviews_raw_review_id", "scenario_reviews", ["raw_review_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_scenario_reviews_raw_review_id", table_name="scenario_reviews")
    op.drop_table("scenario_reviews")
    for col in ("is_synthesized", "quality_score", "sentiment", "location", "primary_category_code"):
        op.drop_index(f"ix_scenarios_{col}", table_name="scenarios")
    op.drop_table("scenarios")
    for col in ("status", "mapping_id", "raw_review_id"):
        op.drop_index(f"ix_ingestion_quarantine_{col}", table_name="ingestion_quarantine")
    op.drop_table("ingestion_quarantine")
    for col in ("filter_status", "quality_score", "rating", "language", "primary_category_code", "location", "place_id", "platform"):
        op.drop_index(f"ix_raw_reviews_{col}", table_name="raw_reviews")
    op.drop_table("raw_reviews")
    op.drop_index("ix_source_category_mappings_status", table_name="source_category_mappings")
    op.drop_index("ix_source_category_mappings_raw_category_norm", table_name="source_category_mappings")
    op.drop_table("source_category_mappings")
    op.drop_table("categories")
