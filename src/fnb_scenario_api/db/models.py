from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, UTCDateTime


def utcnow() -> datetime:
    return datetime.now(UTC)


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex[:16]}"


class Category(Base):
    __tablename__ = "categories"

    category_code: Mapped[str] = mapped_column(String(100), primary_key=True)
    name_en: Mapped[str] = mapped_column(String(160), nullable=False)
    name_vi: Mapped[str] = mapped_column(String(160), nullable=False)
    places_api_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    group_name: Mapped[str] = mapped_column(String(80), nullable=False, default="food_and_drink")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    source: Mapped[str] = mapped_column(String(40), nullable=False, default="seed_core_vn")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), nullable=False, default=utcnow, onupdate=utcnow
    )


class SourceCategoryMapping(Base):
    __tablename__ = "source_category_mappings"
    __table_args__ = (
        UniqueConstraint("platform", "raw_category_norm", name="uq_source_category_platform_norm"),
        CheckConstraint("status IN ('pending', 'approved', 'ignored')", name="ck_scm_status"),
        CheckConstraint("review_count >= 0", name="ck_scm_review_count_nonneg"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    platform: Mapped[str] = mapped_column(String(50), nullable=False, default="google_maps")
    raw_category: Mapped[str] = mapped_column(String(160), nullable=False)
    raw_category_norm: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    category_code: Mapped[str | None] = mapped_column(
        String(100),
        ForeignKey("categories.category_code", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="pending", index=True)
    review_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), nullable=False, default=utcnow, onupdate=utcnow
    )

    category: Mapped[Category | None] = relationship("Category")


class RawReview(Base):
    __tablename__ = "raw_reviews"
    __table_args__ = (
        CheckConstraint("location IN ('HCM', 'HAN', 'DAD')", name="ck_raw_reviews_location"),
        CheckConstraint(
            "language IN ('vi', 'en', 'mixed', 'zh', 'ja', 'ko', 'de', 'fr', 'ru', 'th', 'other', 'unknown')",
            name="ck_raw_reviews_language",
        ),
        CheckConstraint(
            "translation_status IN ('not_needed', 'pending', 'translated')",
            name="ck_raw_reviews_translation_status",
        ),
        CheckConstraint(
            "rating IS NULL OR (rating >= 1 AND rating <= 5)",
            name="ck_raw_reviews_rating_range",
        ),
        CheckConstraint(
            "quality_score >= 0 AND quality_score <= 100",
            name="ck_raw_reviews_quality_score_range",
        ),
        CheckConstraint(
            "filter_status IN ('accepted', 'rejected', 'quarantined')",
            name="ck_raw_reviews_filter_status",
        ),
        CheckConstraint(
            "likes_count IS NULL OR likes_count >= 0",
            name="ck_raw_reviews_likes_nonneg",
        ),
        CheckConstraint(
            "views_count IS NULL OR views_count >= 0",
            name="ck_raw_reviews_views_nonneg",
        ),
        CheckConstraint(
            "image_count >= 0",
            name="ck_raw_reviews_image_count_nonneg",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: new_id("rev"))
    platform: Mapped[str] = mapped_column(String(50), nullable=False, default="google_maps", index=True)
    place_id: Mapped[str | None] = mapped_column(String(160), nullable=True, index=True)
    source_place_id: Mapped[str | None] = mapped_column(String(160), nullable=True, index=True)
    business_id: Mapped[str | None] = mapped_column(String(160), nullable=True, index=True)
    business_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    business_name: Mapped[str] = mapped_column(String(240), nullable=False)
    location: Mapped[str] = mapped_column(String(3), nullable=False, index=True)
    district: Mapped[str | None] = mapped_column(String(120), nullable=True)
    address: Mapped[str | None] = mapped_column(String(400), nullable=True)
    raw_category: Mapped[str] = mapped_column(String(160), nullable=False)
    raw_secondary_categories_json: Mapped[list[str]] = mapped_column(
        JSON(none_as_null=True), nullable=False, default=list
    )
    primary_category_code: Mapped[str | None] = mapped_column(
        String(100),
        ForeignKey("categories.category_code", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    secondary_category_codes_json: Mapped[list[str]] = mapped_column(
        JSON(none_as_null=True), nullable=False, default=list
    )
    review_external_id: Mapped[str | None] = mapped_column(String(160), nullable=True)
    dedupe_key: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    text_original: Mapped[str] = mapped_column(Text, nullable=False)
    text_en: Mapped[str | None] = mapped_column(Text, nullable=True)
    text_vi: Mapped[str | None] = mapped_column(Text, nullable=True)
    translation_status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="pending", index=True
    )
    language: Mapped[str] = mapped_column(String(16), nullable=False, default="unknown", index=True)
    original_language_raw: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    rating: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    published_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    source_updated_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    fetched_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utcnow)
    is_local_guide: Mapped[bool | None] = mapped_column(Boolean, nullable=True, index=True)
    sub_ratings_json: Mapped[dict] = mapped_column(
        JSON(none_as_null=True), nullable=False, default=dict
    )
    review_attributes_json: Mapped[dict] = mapped_column(
        JSON(none_as_null=True), nullable=False, default=dict
    )
    owner_response_json: Mapped[dict | None] = mapped_column(
        JSON(none_as_null=True), nullable=True
    )
    likes_count: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    views_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    image_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, index=True)
    quality_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0, index=True)
    score_breakdown_json: Mapped[dict] = mapped_column(
        JSON(none_as_null=True), nullable=False, default=dict
    )
    detected_aspects_json: Mapped[list[str]] = mapped_column(
        JSON(none_as_null=True), nullable=False, default=list
    )
    detected_journey_stages_json: Mapped[list[str]] = mapped_column(
        JSON(none_as_null=True), nullable=False, default=list
    )
    filter_status: Mapped[str] = mapped_column(String(24), nullable=False, default="rejected", index=True)
    reject_reasons_json: Mapped[list[str]] = mapped_column(
        JSON(none_as_null=True), nullable=False, default=list
    )
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), nullable=False, default=utcnow, onupdate=utcnow
    )

    primary_category: Mapped[Category | None] = relationship("Category")
    scenario_links: Mapped[list[ScenarioReview]] = relationship(
        "ScenarioReview", back_populates="raw_review", passive_deletes="all"
    )


class IngestionQuarantine(Base):
    __tablename__ = "ingestion_quarantine"
    __table_args__ = (
        UniqueConstraint("raw_review_id", "reason", name="uq_quarantine_review_reason"),
        CheckConstraint("status IN ('open', 'resolved', 'ignored')", name="ck_quarantine_status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    raw_review_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("raw_reviews.id", ondelete="CASCADE"), nullable=False, index=True
    )
    mapping_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("source_category_mappings.id", ondelete="SET NULL"), nullable=True, index=True
    )
    platform: Mapped[str] = mapped_column(String(50), nullable=False)
    raw_category: Mapped[str] = mapped_column(String(160), nullable=False)
    reason: Mapped[str] = mapped_column(String(80), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="open", index=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utcnow)
    resolved_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)

    raw_review: Mapped[RawReview] = relationship("RawReview")
    mapping: Mapped[SourceCategoryMapping | None] = relationship("SourceCategoryMapping")


class Scenario(Base):
    __tablename__ = "scenarios"
    __table_args__ = (
        CheckConstraint("location IN ('HCM', 'HAN', 'DAD')", name="ck_scenarios_location"),
        CheckConstraint(
            "sentiment IN ('negative', 'mixed', 'positive')",
            name="ck_scenarios_sentiment",
        ),
        CheckConstraint(
            "rating_avg IS NULL OR (rating_avg >= 1 AND rating_avg <= 5)",
            name="ck_scenarios_rating_avg_range",
        ),
        CheckConstraint(
            "quality_score >= 0 AND quality_score <= 100",
            name="ck_scenarios_quality_score_range",
        ),
        CheckConstraint("review_count_used >= 1", name="ck_scenarios_review_count_pos"),
        CheckConstraint(
            "(is_synthesized AND review_count_used > 1) OR (NOT is_synthesized AND review_count_used = 1)",
            name="ck_scenarios_synthesized_consistency",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: new_id("scn"))
    scenario_title: Mapped[str] = mapped_column(String(160), nullable=False)
    business_name: Mapped[str] = mapped_column(String(240), nullable=False)
    primary_category_code: Mapped[str] = mapped_column(
        String(100), ForeignKey("categories.category_code", ondelete="RESTRICT"), nullable=False, index=True
    )
    secondary_category_codes_json: Mapped[list[str]] = mapped_column(
        JSON(none_as_null=True), nullable=False, default=list
    )
    location: Mapped[str] = mapped_column(String(3), nullable=False, index=True)
    district: Mapped[str | None] = mapped_column(String(120), nullable=True)
    scenario_description: Mapped[str] = mapped_column(Text, nullable=False)
    sentiment: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    rating_avg: Mapped[float | None] = mapped_column(Float, nullable=True)
    aspects_json: Mapped[list[str]] = mapped_column(
        JSON(none_as_null=True), nullable=False, default=list
    )
    journey_stages_json: Mapped[list[str]] = mapped_column(
        JSON(none_as_null=True), nullable=False, default=list
    )
    highlights_likes_json: Mapped[list[str]] = mapped_column(
        JSON(none_as_null=True), nullable=False, default=list
    )
    highlights_dislikes_json: Mapped[list[str]] = mapped_column(
        JSON(none_as_null=True), nullable=False, default=list
    )
    quality_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0, index=True)
    review_count_used: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    is_synthesized: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    source_platform: Mapped[str] = mapped_column(String(50), nullable=False, default="google_maps")
    place_id: Mapped[str | None] = mapped_column(String(160), nullable=True)
    business_id: Mapped[str | None] = mapped_column(String(160), nullable=True, index=True)
    business_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    published_from: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    published_to: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), nullable=False, default=utcnow, onupdate=utcnow
    )

    primary_category: Mapped[Category] = relationship("Category")
    review_links: Mapped[list[ScenarioReview]] = relationship(
        "ScenarioReview",
        back_populates="scenario",
        cascade="all, delete-orphan",
        order_by="ScenarioReview.linked_at, ScenarioReview.raw_review_id",
    )


class ScenarioReview(Base):
    __tablename__ = "scenario_reviews"
    __table_args__ = (
        CheckConstraint(
            "role IN ('primary', 'supporting', 'contrast')",
            name="ck_scenario_reviews_role",
        ),
    )

    scenario_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("scenarios.id", ondelete="CASCADE"), primary_key=True
    )
    raw_review_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("raw_reviews.id", ondelete="RESTRICT"), primary_key=True, index=True
    )
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="primary")
    linked_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utcnow)

    scenario: Mapped[Scenario] = relationship("Scenario", back_populates="review_links")
    raw_review: Mapped[RawReview] = relationship("RawReview", back_populates="scenario_links")
