from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, field_validator

from .enums import (
    AspectTag,
    JourneyStage,
    LocationCode,
    MappingStatus,
    QuarantineStatus,
    ReviewFilterStatus,
    ReviewLanguage,
    ScenarioReviewRole,
    Sentiment,
    TranslationStatus,
)
from .normalize import normalize_whitespace


def _clean_str(value: Any) -> Any:
    if isinstance(value, str):
        return normalize_whitespace(value)
    return value


def _clean_opt_str(value: Any) -> Any:
    if isinstance(value, str):
        return normalize_whitespace(value) or None
    return value


CleanStr = Annotated[str, BeforeValidator(_clean_str)]
CleanOptStr = Annotated[str | None, BeforeValidator(_clean_opt_str)]


class StrictInputModel(BaseModel):
    """HG-PII-01: forbid extra/unknown fields and strip whitespace across all input schemas."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


# --- Health ---
class HealthResponse(BaseModel):
    status: str = "ok"
    service: str = "fnb-scenario-api"
    version: str = "0.1.0"


# --- Categories & Mappings ---
class CategoryCreate(StrictInputModel):
    category_code: CleanStr = Field(..., min_length=1, max_length=100, examples=["gcid:izakaya_restaurant"])
    name_en: CleanStr = Field(..., min_length=1, max_length=160)
    name_vi: CleanStr = Field(..., min_length=1, max_length=160)
    places_api_type: CleanOptStr = Field(default=None, max_length=100)
    group_name: CleanStr = Field(default="food_and_drink", min_length=1, max_length=80)
    is_active: bool = True
    source: CleanStr = Field(default="manual", min_length=1, max_length=40)


class CategoryBulkImportItem(StrictInputModel):
    category_code: CleanStr = Field(..., min_length=1, max_length=100, examples=["gcid:seafood_restaurant"])
    name_en: CleanStr = Field(..., min_length=1, max_length=160)
    name_vi: CleanStr = Field(..., min_length=1, max_length=160)
    places_api_type: CleanOptStr = Field(default=None, max_length=100)
    group_name: CleanStr = Field(default="food_and_drink", min_length=1, max_length=80)
    is_active: bool = True
    source: CleanOptStr = Field(default=None, max_length=40)


class CategoryUpdate(StrictInputModel):
    name_en: CleanStr | None = Field(default=None, min_length=1, max_length=160)
    name_vi: CleanStr | None = Field(default=None, min_length=1, max_length=160)
    places_api_type: CleanOptStr = Field(default=None, max_length=100)
    group_name: CleanStr | None = Field(default=None, min_length=1, max_length=80)
    is_active: bool | None = None


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    category_code: str
    name_en: str
    name_vi: str
    places_api_type: str | None
    group_name: str
    is_active: bool
    source: str
    created_at: datetime
    updated_at: datetime


class CategoryBulkImportRequest(StrictInputModel):
    items: list[CategoryBulkImportItem] = Field(..., min_length=1, max_length=2000)
    auto_create_aliases: bool = True


class CategoryBulkImportResponse(BaseModel):
    created: int
    updated: int
    aliases_created: int
    aliases_skipped_conflict: int = 0
    total_received: int


class CategoryMappingUpdate(StrictInputModel):
    status: MappingStatus
    category_code: CleanOptStr = Field(default=None, max_length=100)


class CategoryMappingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    platform: str
    raw_category: str
    raw_category_norm: str
    category_code: str | None
    status: str
    review_count: int
    created_at: datetime
    updated_at: datetime


# --- Raw Reviews (Layer 1) ---
class OwnerResponseEntry(StrictInputModel):
    text: CleanStr = Field(..., min_length=1, max_length=4000)
    replied_at: datetime | None = None


class OwnerResponsePayload(StrictInputModel):
    language: CleanOptStr = Field(default=None, max_length=32)
    text: CleanStr = Field(..., min_length=1, max_length=4000)
    replied_at: datetime | None = None
    translations: dict[str, OwnerResponseEntry] = Field(default_factory=dict)


class RawReviewIngestItem(StrictInputModel):
    platform: CleanStr = Field(default="google_maps", min_length=1, max_length=50)
    place_id: CleanOptStr = Field(default=None, max_length=160)
    source_place_id: CleanOptStr = Field(default=None, max_length=160)
    business_id: CleanOptStr = Field(default=None, max_length=160)
    business_url: CleanOptStr = Field(default=None, max_length=500)
    business_name: CleanStr = Field(..., min_length=1, max_length=240)
    location: LocationCode
    district: CleanOptStr = Field(default=None, max_length=120)
    address: CleanOptStr = Field(default=None, max_length=400)
    raw_category: CleanStr = Field(..., min_length=1, max_length=160)
    raw_secondary_categories: list[str] = Field(default_factory=list, max_length=9)
    review_external_id: CleanOptStr = Field(default=None, max_length=160)
    text_original: str = Field(..., max_length=8000)
    text_en: CleanOptStr = Field(default=None, max_length=8000)
    text_vi: CleanOptStr = Field(default=None, max_length=8000)
    original_language_raw: CleanOptStr = Field(default=None, max_length=32)
    rating: int | None = Field(default=None, ge=1, le=5)
    published_at: datetime | None = None
    source_updated_at: datetime | None = None
    fetched_at: datetime | None = None
    is_local_guide: bool | None = None
    sub_ratings: dict[str, int] = Field(default_factory=dict)
    review_attributes: dict[str, Any] = Field(default_factory=dict)
    owner_response: OwnerResponsePayload | None = None
    likes_count: int | None = Field(default=None, ge=0)
    views_count: int | None = Field(default=None, ge=0)
    image_count: int = Field(default=0, ge=0)

    @field_validator("sub_ratings", mode="before")
    @classmethod
    def _validate_sub_ratings(cls, value: Any) -> dict[str, int]:
        if value is None:
            return {}
        if not isinstance(value, dict):
            raise ValueError("sub_ratings must be an object mapping strings to integers 1–5")
        if len(value) > 12:
            raise ValueError("sub_ratings allows at most 12 entries")
        cleaned: dict[str, int] = {}
        for k, v in value.items():
            key = normalize_whitespace(str(k)).lower()
            if not key or len(key) > 40:
                raise ValueError(f"Invalid sub_ratings key: {k!r}")
            if isinstance(v, bool) or not isinstance(v, int) or not (1 <= v <= 5):
                raise ValueError(f"sub_ratings[{key!r}] must be an integer between 1 and 5")
            cleaned[key] = v
        return cleaned

    @field_validator("review_attributes")
    @classmethod
    def _validate_review_attributes(cls, value: dict[str, Any]) -> dict[str, Any]:
        if len(value) > 40:
            raise ValueError("review_attributes allows at most 40 entries")
        cleaned: dict[str, Any] = {}
        for k, v in value.items():
            key = normalize_whitespace(str(k)).lower()
            if not key or len(key) > 64:
                raise ValueError(f"Invalid review_attributes key: {k!r}")
            if isinstance(v, (str, int, float, bool)) or v is None:
                cleaned[key] = v
            elif isinstance(v, list) and all(
                isinstance(x, (str, int, float, bool)) or x is None for x in v
            ):
                cleaned[key] = v[:50]
            else:
                raise ValueError(f"review_attributes[{key!r}] must be scalar or list of scalars")
        return cleaned


class IngestReviewsRequest(StrictInputModel):
    items: list[RawReviewIngestItem] = Field(..., min_length=1, max_length=500)
    min_score: int = Field(default=50, ge=0, le=100)
    max_age_days: int | None = Field(default=730, ge=1)


class IngestItemOutcome(BaseModel):
    index: int
    status: str  # accepted | rejected | quarantined | duplicate
    raw_review_id: str | None = None
    quality_score: int = 0
    primary_category_code: str | None = None
    reasons: list[str] = Field(default_factory=list)


class IngestReviewsResponse(BaseModel):
    total: int
    accepted: int
    rejected: int
    quarantined: int
    duplicates: int
    outcomes: list[IngestItemOutcome]


class PreviewScoreRequest(StrictInputModel):
    text_original: str = Field(..., max_length=8000)
    text_vi: CleanOptStr = Field(default=None, max_length=8000)
    published_at: datetime | None = None
    min_score: int = Field(default=50, ge=0, le=100)
    max_age_days: int | None = Field(default=730, ge=1)


class PreviewScoreResponse(BaseModel):
    language: ReviewLanguage
    word_count: int
    char_count: int
    clause_count: int
    passed_hard_filters: bool
    accepted: bool
    needs_translation: bool = False
    quality_score: int
    score_breakdown: dict[str, int]
    detected_aspects: list[str]
    detected_journey_stages: list[str]
    reject_reasons: list[str]


class RawReviewTranslationUpdate(StrictInputModel):
    text_vi: CleanStr = Field(..., min_length=1, max_length=8000)
    min_score: int = Field(default=50, ge=0, le=100)
    max_age_days: int | None = Field(default=730, ge=1)


class RawReviewResponse(BaseModel):
    id: str
    platform: str
    place_id: str | None
    source_place_id: str | None = None
    business_id: str | None
    business_url: str | None
    business_name: str
    location: LocationCode
    district: str | None
    address: str | None
    raw_category: str
    raw_secondary_categories: list[str]
    primary_category_code: str | None
    secondary_category_codes: list[str]
    review_external_id: str | None
    text_original: str
    text_en: str | None = None
    text_vi: str | None
    translation_status: TranslationStatus
    language: str
    original_language_raw: str | None = None
    rating: int | None
    published_at: datetime | None
    source_updated_at: datetime | None = None
    fetched_at: datetime
    is_local_guide: bool | None = None
    sub_ratings: dict[str, int] = Field(default_factory=dict)
    review_attributes: dict[str, Any] = Field(default_factory=dict)
    owner_response: OwnerResponsePayload | None = None
    likes_count: int | None = None
    views_count: int | None = None
    image_count: int = 0
    quality_score: int
    score_breakdown: dict[str, int]
    detected_aspects: list[str]
    detected_journey_stages: list[str]
    filter_status: ReviewFilterStatus
    reject_reasons: list[str]
    created_at: datetime
    updated_at: datetime


class BusinessSummaryResponse(BaseModel):
    business_id: str
    business_name: str | None = None
    place_id: str | None = None
    source_place_ids: list[str] = Field(default_factory=list)
    business_url: str | None = None
    location: LocationCode | None = None
    district: str | None = None
    primary_category_code: str | None = None
    total_reviews: int = 0
    filter_status_counts: dict[str, int] = Field(default_factory=dict)
    translation_status_counts: dict[str, int] = Field(default_factory=dict)
    avg_rating: float | None = None
    star_distribution: dict[str, int] = Field(default_factory=dict)
    reviews_by_year: dict[str, int] = Field(default_factory=dict)
    language_counts: dict[str, int] = Field(default_factory=dict)
    sub_ratings_avg: dict[str, float] = Field(default_factory=dict)
    sub_ratings_counts: dict[str, int] = Field(default_factory=dict)
    with_text_count: int = 0
    with_text_en_count: int = 0
    with_text_vi_count: int = 0
    with_sub_ratings_count: int = 0
    with_attributes_count: int = 0
    with_owner_response_count: int = 0
    with_images_count: int = 0
    total_images_count: int = 0
    total_likes: int = 0
    edited_reviews_count: int = 0
    local_guide_count: int = 0
    date_min: datetime | None = None
    date_max: datetime | None = None
    attribute_distributions: dict[str, dict[str, int]] = Field(default_factory=dict)
    top_recommended_dishes: list[dict[str, Any]] = Field(default_factory=list)
    top_tips_topics: list[dict[str, Any]] = Field(default_factory=list)
    top_aspects: list[dict[str, Any]] = Field(default_factory=list)
    top_journey_stages: list[dict[str, Any]] = Field(default_factory=list)
    scenario_count: int = 0


# --- Quarantine ---
class QuarantineEntryResponse(BaseModel):
    id: int
    raw_review_id: str
    mapping_id: int | None
    platform: str
    raw_category: str
    reason: str
    status: QuarantineStatus
    created_at: datetime
    resolved_at: datetime | None


class QuarantineSummaryGroup(BaseModel):
    mapping_id: int | None
    platform: str
    raw_category: str
    mapping_status: str | None
    open_count: int


class QuarantineReprocessRequest(StrictInputModel):
    mapping_id: int | None = None
    min_score: int = Field(default=50, ge=0, le=100)
    max_age_days: int | None = Field(default=730, ge=1)


class QuarantineReprocessResponse(BaseModel):
    checked: int
    resolved_accepted: int
    resolved_rejected: int
    resolved_ignored: int = 0
    still_open: int


# --- Scenarios (Layer 2) ---
class ScenarioHighlights(StrictInputModel):
    likes: list[str] = Field(default_factory=list)
    dislikes: list[str] = Field(default_factory=list)


class ScenarioCategoryInfo(BaseModel):
    code: str
    name_en: str
    name_vi: str
    places_api_type: str | None
    secondary_categories: list[str] = Field(default_factory=list)


class ScenarioSourceInfo(BaseModel):
    platform: str
    place_id: str | None
    business_id: str | None
    business_url: str | None
    review_count_used: int
    published_from: datetime | None
    published_to: datetime | None
    is_synthesized: bool


class ScenarioReviewLinkInput(StrictInputModel):
    raw_review_id: CleanStr = Field(..., min_length=1, max_length=64)
    role: ScenarioReviewRole = ScenarioReviewRole.PRIMARY


class ScenarioCreate(StrictInputModel):
    scenario_title: CleanStr = Field(..., min_length=6, max_length=160)
    business_name: CleanStr = Field(..., min_length=1, max_length=240)
    business_id: CleanOptStr = Field(default=None, max_length=160)
    business_url: CleanOptStr = Field(default=None, max_length=500)
    primary_category_code: CleanStr = Field(..., min_length=1, max_length=100, examples=["gcid:cafe"])
    secondary_categories: list[Annotated[CleanStr, Field(max_length=100)]] = Field(
        default_factory=list, max_length=50
    )
    location: LocationCode
    district: CleanOptStr = Field(default=None, max_length=120)
    scenario_description: CleanStr = Field(..., min_length=1, max_length=8000)
    sentiment: Sentiment
    aspects: list[AspectTag] | None = None
    journey_stages: list[JourneyStage] | None = None
    highlights: ScenarioHighlights = Field(default_factory=ScenarioHighlights)
    raw_review_ids: list[str] = Field(default_factory=list)
    review_links: list[ScenarioReviewLinkInput] = Field(default_factory=list)


class ScenarioUpdate(StrictInputModel):
    scenario_title: CleanStr | None = Field(default=None, min_length=6, max_length=160)
    business_id: CleanOptStr = Field(default=None, max_length=160)
    business_url: CleanOptStr = Field(default=None, max_length=500)
    scenario_description: CleanStr | None = Field(default=None, min_length=1, max_length=8000)
    sentiment: Sentiment | None = None
    aspects: list[AspectTag] | None = None
    journey_stages: list[JourneyStage] | None = None
    highlights: ScenarioHighlights | None = None
    district: CleanOptStr = Field(default=None, max_length=120)


class ScenarioLinkedReview(BaseModel):
    raw_review_id: str
    role: str
    business_name: str
    business_id: str | None
    business_url: str | None
    location: LocationCode
    primary_category_code: str | None
    platform: str
    place_id: str | None
    rating: int | None
    language: str
    quality_score: int
    published_at: datetime | None
    text_original: str
    text_vi: str | None = None
    translation_status: TranslationStatus = TranslationStatus.PENDING


class ScenarioResponse(BaseModel):
    id: str
    scenario_title: str
    business_name: str
    category: ScenarioCategoryInfo
    location: LocationCode
    district: str | None
    scenario_description: str
    sentiment: Sentiment
    rating_avg: float | None
    aspects: list[str]
    journey_stages: list[str]
    highlights: ScenarioHighlights
    quality_score: int
    source: ScenarioSourceInfo
    created_at: datetime
    updated_at: datetime


class ScenarioDetailResponse(ScenarioResponse):
    linked_reviews: list[ScenarioLinkedReview] = Field(default_factory=list)
