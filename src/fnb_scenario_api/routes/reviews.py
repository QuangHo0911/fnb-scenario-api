from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db.models import RawReview
from ..deps import get_db
from ..enums import LocationCode, ReviewFilterStatus, ReviewLanguage, TranslationStatus
from ..hard_gates import HardGateError
from ..normalize import normalize_search_text
from ..review_quality import evaluate_review_quality
from ..schemas import (
    OwnerResponsePayload,
    PreviewScoreRequest,
    PreviewScoreResponse,
    RawReviewResponse,
    RawReviewTranslationUpdate,
)
from ..services import apply_review_translation

router = APIRouter(prefix="/v1/raw-reviews", tags=["raw-reviews"])


def _to_utc_aware(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


def _to_response(row: RawReview) -> RawReviewResponse:
    owner_resp = (
        OwnerResponsePayload.model_validate(row.owner_response_json)
        if row.owner_response_json
        else None
    )
    return RawReviewResponse(
        id=row.id,
        platform=row.platform,
        place_id=row.place_id,
        source_place_id=row.source_place_id,
        business_id=row.business_id,
        business_url=row.business_url,
        business_name=row.business_name,
        location=LocationCode(row.location),
        district=row.district,
        address=row.address,
        raw_category=row.raw_category,
        raw_secondary_categories=row.raw_secondary_categories_json or [],
        primary_category_code=row.primary_category_code,
        secondary_category_codes=row.secondary_category_codes_json or [],
        review_external_id=row.review_external_id,
        text_original=row.text_original,
        text_en=row.text_en,
        text_vi=row.text_vi,
        translation_status=TranslationStatus(row.translation_status),
        language=row.language,
        original_language_raw=row.original_language_raw,
        rating=row.rating,
        published_at=row.published_at,
        source_updated_at=row.source_updated_at,
        fetched_at=row.fetched_at,
        is_local_guide=row.is_local_guide,
        sub_ratings=row.sub_ratings_json or {},
        review_attributes=row.review_attributes_json or {},
        owner_response=owner_resp,
        likes_count=row.likes_count,
        views_count=row.views_count,
        image_count=row.image_count,
        quality_score=row.quality_score,
        score_breakdown=row.score_breakdown_json or {},
        detected_aspects=row.detected_aspects_json or [],
        detected_journey_stages=row.detected_journey_stages_json or [],
        filter_status=ReviewFilterStatus(row.filter_status),
        reject_reasons=row.reject_reasons_json or [],
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


@router.post(
    "/preview-score",
    response_model=PreviewScoreResponse,
    summary="Chấm thử điểm chất lượng review (không lưu DB)",
)
def preview_review_score(payload: PreviewScoreRequest) -> PreviewScoreResponse:
    """Stateless check for Hard Filters (HG-REV-01..05) and 0–100 CX scoring rubric."""
    res = evaluate_review_quality(
        payload.text_original,
        text_vi=payload.text_vi,
        published_at=payload.published_at,
        min_score=payload.min_score,
        max_age_days=payload.max_age_days,
    )
    return PreviewScoreResponse(
        language=res.language,
        word_count=res.word_count,
        char_count=res.char_count,
        clause_count=res.clause_count,
        passed_hard_filters=res.passed_hard_filters,
        accepted=res.accepted,
        needs_translation=res.needs_translation,
        quality_score=res.quality_score,
        score_breakdown=res.score_breakdown,
        detected_aspects=res.detected_aspects,
        detected_journey_stages=res.detected_journey_stages,
        reject_reasons=res.reject_reasons,
    )


@router.get("", response_model=list[RawReviewResponse], summary="Danh sách raw_reviews Lớp 1")
def list_raw_reviews(
    location: LocationCode | None = None,
    filter_status: ReviewFilterStatus | None = None,
    primary_category_code: str | None = None,
    business_id: str | None = None,
    language: ReviewLanguage | None = None,
    translation_status: TranslationStatus | None = None,
    rating: int | None = Query(default=None, ge=1, le=5),
    min_quality_score: int | None = Query(default=None, ge=0, le=100),
    published_from: datetime | None = None,
    published_to: datetime | None = None,
    has_sub_ratings: bool | None = None,
    has_attributes: bool | None = None,
    has_owner_response: bool | None = None,
    has_text_en: bool | None = None,
    is_local_guide: bool | None = None,
    min_likes: int | None = Query(default=None, ge=0),
    min_images: int | None = Query(default=None, ge=0),
    q: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[RawReviewResponse]:
    stmt = select(RawReview).order_by(RawReview.created_at.desc(), RawReview.id.desc())
    if location is not None:
        stmt = stmt.where(RawReview.location == location.value)
    if filter_status is not None:
        stmt = stmt.where(RawReview.filter_status == filter_status.value)
    if primary_category_code is not None:
        stmt = stmt.where(RawReview.primary_category_code == primary_category_code.strip().lower())
    if business_id is not None:
        stmt = stmt.where(RawReview.business_id == business_id.strip())
    if language is not None:
        stmt = stmt.where(RawReview.language == language.value)
    if translation_status is not None:
        stmt = stmt.where(RawReview.translation_status == translation_status.value)
    if rating is not None:
        stmt = stmt.where(RawReview.rating == rating)
    if min_quality_score is not None:
        stmt = stmt.where(RawReview.quality_score >= min_quality_score)
    if published_from is not None:
        stmt = stmt.where(RawReview.published_at >= _to_utc_aware(published_from))
    if published_to is not None:
        stmt = stmt.where(RawReview.published_at <= _to_utc_aware(published_to))
    if has_owner_response is True:
        stmt = stmt.where(RawReview.owner_response_json.is_not(None))
    elif has_owner_response is False:
        stmt = stmt.where(RawReview.owner_response_json.is_(None))
    if has_text_en is True:
        stmt = stmt.where(RawReview.text_en.is_not(None))
    elif has_text_en is False:
        stmt = stmt.where(RawReview.text_en.is_(None))
    if is_local_guide is not None:
        stmt = stmt.where(RawReview.is_local_guide == is_local_guide)
    if min_likes is not None:
        stmt = stmt.where(RawReview.likes_count >= min_likes)
    if min_images is not None:
        stmt = stmt.where(RawReview.image_count >= min_images)

    needs_python_filter = bool(q) or has_sub_ratings is not None or has_attributes is not None
    if not needs_python_filter:
        stmt = stmt.limit(limit).offset(offset)
        return [_to_response(r) for r in db.scalars(stmt)]

    rows = list(db.scalars(stmt))
    needle = normalize_search_text(q) if q else None
    filtered: list[RawReview] = []
    for r in rows:
        if has_sub_ratings is not None and bool(r.sub_ratings_json) != has_sub_ratings:
            continue
        if has_attributes is not None and bool(r.review_attributes_json) != has_attributes:
            continue
        if needle is not None and needle not in normalize_search_text(
            f"{r.business_name} {r.raw_category} {r.text_original} {r.text_en or ''} {r.text_vi or ''}"
        ):
            continue
        filtered.append(r)
    return [_to_response(r) for r in filtered[offset : offset + limit]]


@router.get(
    "/{review_id}",
    response_model=RawReviewResponse,
    summary="Chi tiết một raw_review Lớp 1",
    responses={404: {"description": "Không tìm thấy raw_review"}},
)
def get_raw_review(review_id: str, db: Session = Depends(get_db)) -> RawReviewResponse:
    row = db.get(RawReview, review_id)
    if row is None:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy raw_review '{review_id}'")
    return _to_response(row)


@router.patch(
    "/{review_id}/translation",
    response_model=RawReviewResponse,
    summary="Cập nhật bản dịch tiếng Việt (text_vi) và chấm lại điểm CX",
    responses={404: {"description": "Không tìm thấy raw_review"}},
)
def update_review_translation(
    review_id: str, payload: RawReviewTranslationUpdate, db: Session = Depends(get_db)
) -> RawReviewResponse:
    row = db.get(RawReview, review_id)
    if row is None:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy raw_review '{review_id}'")
    try:
        updated = apply_review_translation(
            db,
            row,
            text_vi=payload.text_vi,
            min_score=payload.min_score,
            max_age_days=payload.max_age_days,
        )
    except HardGateError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return _to_response(updated)
