from __future__ import annotations

from collections import defaultdict
from typing import Literal

from fastapi import APIRouter, Body, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db.models import IngestionQuarantine, SourceCategoryMapping
from ..deps import get_db
from ..enums import QuarantineStatus
from ..hard_gates import HardGateError
from ..normalize import normalize_category_key
from ..schemas import (
    IngestReviewsRequest,
    IngestReviewsResponse,
    QuarantineEntryResponse,
    QuarantineReprocessRequest,
    QuarantineReprocessResponse,
    QuarantineSummaryGroup,
)
from ..services import ingest_reviews, reprocess_quarantine

router = APIRouter(prefix="/v1", tags=["ingestion"])


@router.post(
    "/ingest/reviews",
    response_model=IngestReviewsResponse,
    summary="Nạp batch review Lớp 1",
)
def ingest_reviews_endpoint(
    payload: IngestReviewsRequest, db: Session = Depends(get_db)
) -> IngestReviewsResponse:
    try:
        return ingest_reviews(db, payload)
    except HardGateError as exc:
        db.rollback()
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get(
    "/quarantine",
    response_model=list[QuarantineEntryResponse],
    summary="Danh sách review đang quarantine",
)
def list_quarantine(
    status_filter: Literal["open", "resolved", "ignored", "all"] = Query(
        default="open", alias="status"
    ),
    mapping_id: int | None = None,
    db: Session = Depends(get_db),
) -> list[QuarantineEntryResponse]:
    stmt = select(IngestionQuarantine).order_by(IngestionQuarantine.id.desc())
    if status_filter != "all":
        stmt = stmt.where(IngestionQuarantine.status == status_filter)
    if mapping_id is not None:
        stmt = stmt.where(IngestionQuarantine.mapping_id == mapping_id)
    rows = list(db.scalars(stmt))
    return [
        QuarantineEntryResponse(
            id=r.id,
            raw_review_id=r.raw_review_id,
            mapping_id=r.mapping_id,
            platform=r.platform,
            raw_category=r.raw_category,
            reason=r.reason,
            status=QuarantineStatus(r.status),
            created_at=r.created_at,
            resolved_at=r.resolved_at,
        )
        for r in rows
    ]


@router.get(
    "/quarantine/summary",
    response_model=list[QuarantineSummaryGroup],
    summary="Tổng hợp số lượng quarantine theo mapping_id",
)
def quarantine_summary(db: Session = Depends(get_db)) -> list[QuarantineSummaryGroup]:
    rows = list(
        db.scalars(
            select(IngestionQuarantine).where(IngestionQuarantine.status == QuarantineStatus.OPEN.value)
        )
    )
    grouped_by_mapping: dict[int, int] = defaultdict(int)
    unmapped: dict[tuple[str, str], tuple[str, int]] = {}
    for r in rows:
        if r.mapping_id is not None:
            grouped_by_mapping[r.mapping_id] += 1
        else:
            key = (r.platform, normalize_category_key(r.raw_category))
            label, cnt = unmapped.get(key, (r.raw_category, 0))
            unmapped[key] = (label, cnt + 1)

    result: list[QuarantineSummaryGroup] = []
    for mid, cnt in grouped_by_mapping.items():
        mapping = db.get(SourceCategoryMapping, mid)
        result.append(
            QuarantineSummaryGroup(
                mapping_id=mid,
                platform=mapping.platform if mapping else "unknown",
                raw_category=mapping.raw_category if mapping else "",
                mapping_status=mapping.status if mapping else None,
                open_count=cnt,
            )
        )
    for (plat, _norm), (label, cnt) in unmapped.items():
        result.append(
            QuarantineSummaryGroup(
                mapping_id=None,
                platform=plat,
                raw_category=label,
                mapping_status=None,
                open_count=cnt,
            )
        )
    result.sort(key=lambda g: (-g.open_count, g.mapping_id or 0))
    return result


@router.post(
    "/quarantine/reprocess",
    response_model=QuarantineReprocessResponse,
    summary="Chạy lại review đang quarantine",
)
def quarantine_reprocess_endpoint(
    payload: QuarantineReprocessRequest = Body(default_factory=QuarantineReprocessRequest),
    db: Session = Depends(get_db),
) -> QuarantineReprocessResponse:
    return reprocess_quarantine(
        db,
        mapping_id=payload.mapping_id,
        min_score=payload.min_score,
        max_age_days=payload.max_age_days,
    )
