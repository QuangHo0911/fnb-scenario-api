"""add check constraints, restrict FKs, and category_code index

Revision ID: 0002_hardening_constraints
Revises: 0001_initial_schema
Create Date: 2026-12-30 02:15:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_hardening_constraints"
down_revision: str | Sequence[str] | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_NAMING_CONVENTION = {
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
}


def _find_fk_name(
    bind: sa.Connection,
    table_name: str,
    local_col: str,
    referred_table: str,
    *,
    is_downgrade: bool = False,
) -> str:
    if op.get_context().as_sql:
        if not is_downgrade and bind.dialect.name == "postgresql":
            return f"{table_name}_{local_col}_fkey"
        return f"fk_{table_name}_{local_col}_{referred_table}"
    inspector = sa.inspect(bind)
    for fk in inspector.get_foreign_keys(table_name):
        if fk.get("constrained_columns") == [local_col] and fk.get("referred_table") == referred_table:
            if fk.get("name"):
                return fk["name"]
    return f"fk_{table_name}_{local_col}_{referred_table}"


def upgrade() -> None:
    bind = op.get_bind()

    scm_fk = _find_fk_name(bind, "source_category_mappings", "category_code", "categories")
    with op.batch_alter_table(
        "source_category_mappings",
        naming_convention=_NAMING_CONVENTION,
    ) as batch_op:
        batch_op.drop_constraint(scm_fk, type_="foreignkey")
        batch_op.create_foreign_key(
            "fk_source_category_mappings_category_code_categories",
            "categories",
            ["category_code"],
            ["category_code"],
            ondelete="RESTRICT",
        )
        batch_op.create_index(
            "ix_source_category_mappings_category_code",
            ["category_code"],
            unique=False,
        )
        batch_op.create_check_constraint(
            "ck_scm_status",
            "status IN ('pending', 'approved', 'ignored')",
        )
        batch_op.create_check_constraint(
            "ck_scm_review_count_nonneg",
            "review_count >= 0",
        )

    rr_fk = _find_fk_name(bind, "raw_reviews", "primary_category_code", "categories")
    with op.batch_alter_table(
        "raw_reviews",
        naming_convention=_NAMING_CONVENTION,
    ) as batch_op:
        batch_op.drop_constraint(rr_fk, type_="foreignkey")
        batch_op.create_foreign_key(
            "fk_raw_reviews_primary_category_code_categories",
            "categories",
            ["primary_category_code"],
            ["category_code"],
            ondelete="RESTRICT",
        )
        batch_op.create_check_constraint(
            "ck_raw_reviews_location",
            "location IN ('HCM', 'HAN', 'DAD')",
        )
        batch_op.create_check_constraint(
            "ck_raw_reviews_language",
            "language IN ('vi', 'en', 'mixed', 'unknown')",
        )
        batch_op.create_check_constraint(
            "ck_raw_reviews_rating_range",
            "rating IS NULL OR (rating >= 1 AND rating <= 5)",
        )
        batch_op.create_check_constraint(
            "ck_raw_reviews_quality_score_range",
            "quality_score >= 0 AND quality_score <= 100",
        )
        batch_op.create_check_constraint(
            "ck_raw_reviews_filter_status",
            "filter_status IN ('accepted', 'rejected', 'quarantined')",
        )

    with op.batch_alter_table("ingestion_quarantine") as batch_op:
        batch_op.create_check_constraint(
            "ck_quarantine_status",
            "status IN ('open', 'resolved', 'ignored')",
        )

    with op.batch_alter_table("scenarios") as batch_op:
        batch_op.create_check_constraint(
            "ck_scenarios_location",
            "location IN ('HCM', 'HAN', 'DAD')",
        )
        batch_op.create_check_constraint(
            "ck_scenarios_sentiment",
            "sentiment IN ('negative', 'mixed', 'positive')",
        )
        batch_op.create_check_constraint(
            "ck_scenarios_rating_avg_range",
            "rating_avg IS NULL OR (rating_avg >= 1 AND rating_avg <= 5)",
        )
        batch_op.create_check_constraint(
            "ck_scenarios_quality_score_range",
            "quality_score >= 0 AND quality_score <= 100",
        )
        batch_op.create_check_constraint(
            "ck_scenarios_review_count_pos",
            "review_count_used >= 1",
        )
        batch_op.create_check_constraint(
            "ck_scenarios_synthesized_consistency",
            "(is_synthesized AND review_count_used > 1) OR (NOT is_synthesized AND review_count_used = 1)",
        )

    with op.batch_alter_table("scenario_reviews") as batch_op:
        batch_op.create_check_constraint(
            "ck_scenario_reviews_role",
            "role IN ('primary', 'supporting', 'contrast')",
        )


def downgrade() -> None:
    bind = op.get_bind()

    with op.batch_alter_table("scenario_reviews") as batch_op:
        batch_op.drop_constraint("ck_scenario_reviews_role", type_="check")

    with op.batch_alter_table("scenarios") as batch_op:
        batch_op.drop_constraint("ck_scenarios_synthesized_consistency", type_="check")
        batch_op.drop_constraint("ck_scenarios_review_count_pos", type_="check")
        batch_op.drop_constraint("ck_scenarios_quality_score_range", type_="check")
        batch_op.drop_constraint("ck_scenarios_rating_avg_range", type_="check")
        batch_op.drop_constraint("ck_scenarios_sentiment", type_="check")
        batch_op.drop_constraint("ck_scenarios_location", type_="check")

    with op.batch_alter_table("ingestion_quarantine") as batch_op:
        batch_op.drop_constraint("ck_quarantine_status", type_="check")

    rr_fk = _find_fk_name(
        bind, "raw_reviews", "primary_category_code", "categories", is_downgrade=True
    )
    with op.batch_alter_table(
        "raw_reviews",
        naming_convention=_NAMING_CONVENTION,
    ) as batch_op:
        batch_op.drop_constraint("ck_raw_reviews_filter_status", type_="check")
        batch_op.drop_constraint("ck_raw_reviews_quality_score_range", type_="check")
        batch_op.drop_constraint("ck_raw_reviews_rating_range", type_="check")
        batch_op.drop_constraint("ck_raw_reviews_language", type_="check")
        batch_op.drop_constraint("ck_raw_reviews_location", type_="check")
        batch_op.drop_constraint(rr_fk, type_="foreignkey")
        batch_op.create_foreign_key(
            "fk_raw_reviews_primary_category_code_categories",
            "categories",
            ["primary_category_code"],
            ["category_code"],
            ondelete="SET NULL",
        )

    scm_fk = _find_fk_name(
        bind, "source_category_mappings", "category_code", "categories", is_downgrade=True
    )
    with op.batch_alter_table(
        "source_category_mappings",
        naming_convention=_NAMING_CONVENTION,
    ) as batch_op:
        batch_op.drop_constraint("ck_scm_review_count_nonneg", type_="check")
        batch_op.drop_constraint("ck_scm_status", type_="check")
        batch_op.drop_index("ix_source_category_mappings_category_code")
        batch_op.drop_constraint(scm_fk, type_="foreignkey")
        batch_op.create_foreign_key(
            "fk_source_category_mappings_category_code_categories",
            "categories",
            ["category_code"],
            ["category_code"],
            ondelete="SET NULL",
        )
