from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..db.models import Category, Scenario, ScenarioReview
from ..deps import get_db
from ..enums import AspectTag, JourneyStage, LocationCode, Sentiment, TranslationStatus
from ..hard_gates import HardGateError
from ..normalize import normalize_search_text
from ..schemas import (
    ScenarioCategoryInfo,
    ScenarioCreate,
    ScenarioDetailResponse,
    ScenarioHighlights,
    ScenarioLinkedReview,
    ScenarioResponse,
    ScenarioSourceInfo,
    ScenarioUpdate,
)
from ..services import create_scenario, update_scenario

router = APIRouter(prefix="/v1/scenarios", tags=["scenarios"])


def _serialize_scenario(row: Scenario) -> ScenarioResponse:
    cat: Category = row.primary_category
    return ScenarioResponse(
        id=row.id,
        scenario_title=row.scenario_title,
        business_name=row.business_name,
        category=ScenarioCategoryInfo(
            code=cat.category_code,
            name_en=cat.name_en,
            name_vi=cat.name_vi,
            places_api_type=cat.places_api_type,
            secondary_categories=row.secondary_category_codes_json or [],
        ),
        location=LocationCode(row.location),
        district=row.district,
        scenario_description=row.scenario_description,
        sentiment=Sentiment(row.sentiment),
        rating_avg=row.rating_avg,
        aspects=row.aspects_json or [],
        journey_stages=row.journey_stages_json or [],
        highlights=ScenarioHighlights(
            likes=row.highlights_likes_json or [],
            dislikes=row.highlights_dislikes_json or [],
        ),
        quality_score=row.quality_score,
        source=ScenarioSourceInfo(
            platform=row.source_platform,
            place_id=row.place_id,
            business_id=row.business_id,
            business_url=row.business_url,
            review_count_used=row.review_count_used,
            published_from=row.published_from,
            published_to=row.published_to,
            is_synthesized=row.is_synthesized,
        ),
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _serialize_detail(row: Scenario) -> ScenarioDetailResponse:
    base = _serialize_scenario(row)
    linked = [
        ScenarioLinkedReview(
            raw_review_id=link.raw_review.id,
            role=link.role,
            business_name=link.raw_review.business_name,
            business_id=link.raw_review.business_id,
            business_url=link.raw_review.business_url,
            location=LocationCode(link.raw_review.location),
            primary_category_code=link.raw_review.primary_category_code,
            platform=link.raw_review.platform,
            place_id=link.raw_review.place_id,
            rating=link.raw_review.rating,
            language=link.raw_review.language,
            quality_score=link.raw_review.quality_score,
            published_at=link.raw_review.published_at,
            text_original=link.raw_review.text_original,
            text_vi=link.raw_review.text_vi,
            translation_status=TranslationStatus(link.raw_review.translation_status),
        )
        for link in row.review_links
    ]
    return ScenarioDetailResponse(**base.model_dump(), linked_reviews=linked)


@router.get("", response_model=list[ScenarioResponse], summary="Danh sách CX scenarios Lớp 2")
def list_scenarios(
    location: LocationCode | None = None,
    category_code: str | None = None,
    business_id: str | None = None,
    sentiment: Sentiment | None = None,
    aspect: AspectTag | None = None,
    journey_stage: JourneyStage | None = None,
    is_synthesized: bool | None = None,
    min_quality_score: int | None = Query(default=None, ge=0, le=100),
    q: str | None = Query(default=None, description="Tìm tiếng Việt không dấu"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[ScenarioResponse]:
    stmt = (
        select(Scenario)
        .options(selectinload(Scenario.primary_category))
        .order_by(Scenario.created_at.desc(), Scenario.id.desc())
    )
    if location is not None:
        stmt = stmt.where(Scenario.location == location.value)
    if category_code is not None:
        stmt = stmt.where(Scenario.primary_category_code == category_code.strip().lower())
    if business_id is not None:
        stmt = stmt.where(Scenario.business_id == business_id.strip())
    if sentiment is not None:
        stmt = stmt.where(Scenario.sentiment == sentiment.value)
    if is_synthesized is not None:
        stmt = stmt.where(Scenario.is_synthesized == is_synthesized)
    if min_quality_score is not None:
        stmt = stmt.where(Scenario.quality_score >= min_quality_score)

    if aspect is None and journey_stage is None and not q:
        stmt = stmt.limit(limit).offset(offset)
        return [_serialize_scenario(r) for r in db.scalars(stmt)]

    rows = list(db.scalars(stmt))
    if aspect is not None:
        rows = [r for r in rows if aspect.value in (r.aspects_json or [])]
    if journey_stage is not None:
        rows = [r for r in rows if journey_stage.value in (r.journey_stages_json or [])]
    if q:
        needle = normalize_search_text(q)
        rows = [
            r
            for r in rows
            if needle
            in normalize_search_text(f"{r.scenario_title} {r.business_name} {r.scenario_description}")
        ]
    return [_serialize_scenario(r) for r in rows[offset : offset + limit]]


@router.get(
    "/{scenario_id}",
    response_model=ScenarioDetailResponse,
    summary="Chi tiết CX scenario và review nguồn liên kết",
    responses={404: {"description": "Không tìm thấy scenario"}},
)
def get_scenario(scenario_id: str, db: Session = Depends(get_db)) -> ScenarioDetailResponse:
    stmt = (
        select(Scenario)
        .options(
            selectinload(Scenario.primary_category),
            selectinload(Scenario.review_links).selectinload(ScenarioReview.raw_review),
        )
        .where(Scenario.id == scenario_id)
    )
    row = db.scalar(stmt)
    if row is None:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy scenario '{scenario_id}'")
    return _serialize_detail(row)


@router.post(
    "",
    response_model=ScenarioDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Tạo CX scenario Lớp 2",
)
def create_scenario_endpoint(
    payload: ScenarioCreate, db: Session = Depends(get_db)
) -> ScenarioDetailResponse:
    try:
        created = create_scenario(db, payload)
    except HardGateError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return get_scenario(created.id, db)


@router.patch(
    "/{scenario_id}",
    response_model=ScenarioDetailResponse,
    summary="Cập nhật CX scenario Lớp 2",
    responses={404: {"description": "Không tìm thấy scenario"}},
)
def update_scenario_endpoint(
    scenario_id: str, payload: ScenarioUpdate, db: Session = Depends(get_db)
) -> ScenarioDetailResponse:
    row = db.get(Scenario, scenario_id)
    if row is None:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy scenario '{scenario_id}'")
    try:
        update_scenario(db, row, payload)
    except HardGateError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return get_scenario(scenario_id, db)
