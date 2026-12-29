from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db.models import Category, IngestionQuarantine, SourceCategoryMapping
from ..deps import get_db
from ..enums import MappingStatus, QuarantineStatus
from ..hard_gates import HardGateError, validate_category_code
from ..normalize import normalize_category_key, normalize_search_text, normalize_whitespace
from ..schemas import (
    CategoryBulkImportRequest,
    CategoryBulkImportResponse,
    CategoryCreate,
    CategoryMappingResponse,
    CategoryMappingUpdate,
    CategoryResponse,
    CategoryUpdate,
)

router = APIRouter(prefix="/v1", tags=["categories"])


def _upsert_alias(
    session: Session,
    raw_label: str,
    category_code: str,
    platform: str = "google_maps",
    seen_aliases: dict[tuple[str, str], str] | None = None,
) -> str:
    """Idempotently create an approved alias mapping.

    Returns one of: 'created', 'exists_same', 'conflict', 'skipped'.
    """
    norm = normalize_category_key(raw_label)
    if not norm:
        return "skipped"
    key = (platform, norm)
    if seen_aliases is not None and key in seen_aliases:
        return "exists_same" if seen_aliases[key] == category_code else "conflict"

    existing = session.scalar(
        select(SourceCategoryMapping).where(
            SourceCategoryMapping.platform == platform,
            SourceCategoryMapping.raw_category_norm == norm,
        )
    )
    if existing is not None:
        if seen_aliases is not None and existing.category_code:
            seen_aliases[key] = existing.category_code
        if existing.status == MappingStatus.APPROVED.value and existing.category_code == category_code:
            return "exists_same"
        return "conflict"

    session.add(
        SourceCategoryMapping(
            platform=platform,
            raw_category=normalize_whitespace(raw_label),
            raw_category_norm=norm,
            category_code=category_code,
            status=MappingStatus.APPROVED.value,
            review_count=0,
        )
    )
    session.flush()
    if seen_aliases is not None:
        seen_aliases[key] = category_code
    return "created"


@router.get("/categories", response_model=list[CategoryResponse], summary="Danh sách danh mục gcid:*")
def list_categories(
    is_active: bool | None = None,
    source: str | None = None,
    q: str | None = Query(default=None, description="Tìm không dấu theo name_vi/name_en/code"),
    db: Session = Depends(get_db),
) -> list[Category]:
    stmt = select(Category).order_by(Category.category_code)
    if is_active is not None:
        stmt = stmt.where(Category.is_active == is_active)
    if source is not None:
        stmt = stmt.where(Category.source == source)
    rows = list(db.scalars(stmt))
    if q:
        needle = normalize_search_text(q)
        rows = [
            c
            for c in rows
            if needle in normalize_search_text(f"{c.category_code} {c.name_en} {c.name_vi}")
        ]
    return rows


@router.post(
    "/categories",
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Tạo mới danh mục gcid:*",
    responses={409: {"description": "Category đã tồn tại"}},
)
def create_category(payload: CategoryCreate, db: Session = Depends(get_db)) -> Category:
    try:
        code = validate_category_code(payload.category_code)
    except HardGateError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if db.get(Category, code) is not None:
        raise HTTPException(status_code=409, detail=f"Category '{code}' đã tồn tại")

    cat = Category(
        category_code=code,
        name_en=payload.name_en,
        name_vi=payload.name_vi,
        places_api_type=payload.places_api_type,
        group_name=payload.group_name,
        is_active=payload.is_active,
        source=payload.source,
    )
    db.add(cat)
    db.flush()
    seen_aliases: dict[tuple[str, str], str] = {}
    for alias in (code, cat.name_en, cat.name_vi):
        _upsert_alias(db, alias, code, seen_aliases=seen_aliases)
    db.commit()
    db.refresh(cat)
    return cat


@router.patch(
    "/categories/{category_code}",
    response_model=CategoryResponse,
    summary="Cập nhật hoặc tắt mềm danh mục gcid:*",
    responses={404: {"description": "Không tìm thấy category"}},
)
def update_category(
    category_code: str, payload: CategoryUpdate, db: Session = Depends(get_db)
) -> Category:
    cat = db.get(Category, normalize_whitespace(category_code).lower())
    if cat is None:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy category '{category_code}'")
    if payload.name_en is not None:
        cat.name_en = payload.name_en
    if payload.name_vi is not None:
        cat.name_vi = payload.name_vi
    if "places_api_type" in payload.model_fields_set:
        cat.places_api_type = payload.places_api_type
    if payload.group_name is not None:
        cat.group_name = payload.group_name
    if payload.is_active is not None:
        cat.is_active = payload.is_active
    db.commit()
    db.refresh(cat)
    return cat


@router.post(
    "/categories/bulk-import",
    response_model=CategoryBulkImportResponse,
    summary="Nhập hàng loạt danh mục gcid:* (Giai đoạn 2)",
)
def bulk_import_categories(
    payload: CategoryBulkImportRequest, db: Session = Depends(get_db)
) -> CategoryBulkImportResponse:
    """Phase 2 hook: idempotently import the full ~500+ GBP gcid:* F&B taxonomy."""
    created_codes: set[str] = set()
    updated_codes: set[str] = set()
    aliases_created = 0
    aliases_skipped_conflict = 0
    seen_aliases: dict[tuple[str, str], str] = {}

    for item in payload.items:
        try:
            code = validate_category_code(item.category_code)
        except HardGateError as exc:
            db.rollback()
            raise HTTPException(status_code=422, detail=str(exc)) from exc

        existing = db.get(Category, code)
        if existing is None:
            cat = Category(
                category_code=code,
                name_en=item.name_en,
                name_vi=item.name_vi,
                places_api_type=item.places_api_type,
                group_name=item.group_name,
                is_active=item.is_active,
                source=item.source or "gbp_bulk_import",
            )
            db.add(cat)
            db.flush()
            created_codes.add(code)
        else:
            existing.name_en = item.name_en
            existing.name_vi = item.name_vi
            if "places_api_type" in item.model_fields_set:
                existing.places_api_type = item.places_api_type
            existing.group_name = item.group_name
            existing.is_active = item.is_active
            if item.source is not None:
                existing.source = item.source
            if code not in created_codes:
                updated_codes.add(code)
            cat = existing

        if payload.auto_create_aliases:
            for alias in (code, cat.name_en, cat.name_vi):
                outcome = _upsert_alias(db, alias, code, seen_aliases=seen_aliases)
                if outcome == "created":
                    aliases_created += 1
                elif outcome == "conflict":
                    aliases_skipped_conflict += 1

    db.commit()
    return CategoryBulkImportResponse(
        created=len(created_codes),
        updated=len(updated_codes),
        aliases_created=aliases_created,
        aliases_skipped_conflict=aliases_skipped_conflict,
        total_received=len(payload.items),
    )


@router.get(
    "/category-mappings",
    response_model=list[CategoryMappingResponse],
    summary="Danh sách ánh xạ raw_category theo nguồn",
)
def list_category_mappings(
    status_filter: MappingStatus | None = Query(default=None, alias="status"),
    platform: str | None = None,
    db: Session = Depends(get_db),
) -> list[SourceCategoryMapping]:
    stmt = select(SourceCategoryMapping).order_by(
        SourceCategoryMapping.review_count.desc(), SourceCategoryMapping.id.asc()
    )
    if status_filter is not None:
        stmt = stmt.where(SourceCategoryMapping.status == status_filter.value)
    if platform is not None:
        stmt = stmt.where(SourceCategoryMapping.platform == platform.strip().lower())
    return list(db.scalars(stmt))


@router.patch(
    "/category-mappings/{mapping_id}",
    response_model=CategoryMappingResponse,
    summary="Duyệt, tạm chờ hoặc bỏ qua ánh xạ raw_category",
    responses={404: {"description": "Không tìm thấy category mapping"}},
)
def update_category_mapping(
    mapping_id: int, payload: CategoryMappingUpdate, db: Session = Depends(get_db)
) -> SourceCategoryMapping:
    mapping = db.get(SourceCategoryMapping, mapping_id)
    if mapping is None:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy mapping id={mapping_id}")

    prev_status = mapping.status

    if payload.status == MappingStatus.APPROVED:
        if not payload.category_code:
            raise HTTPException(
                status_code=422, detail="status='approved' bắt buộc kèm category_code hợp lệ"
            )
        try:
            code = validate_category_code(payload.category_code)
        except HardGateError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        cat = db.get(Category, code)
        if cat is None or not cat.is_active:
            raise HTTPException(
                status_code=422, detail=f"Category '{code}' chưa tồn tại hoặc đang tắt"
            )
        mapping.category_code = code

        # Reopen previously ignored quarantine rows when moving ignored -> approved.
        if prev_status == MappingStatus.IGNORED.value:
            ignored_entries = list(
                db.scalars(
                    select(IngestionQuarantine).where(
                        IngestionQuarantine.mapping_id == mapping.id,
                        IngestionQuarantine.status == QuarantineStatus.IGNORED.value,
                    )
                )
            )
            for entry in ignored_entries:
                entry.status = QuarantineStatus.OPEN.value
                entry.resolved_at = None
    elif payload.category_code is not None:
        try:
            code = validate_category_code(payload.category_code)
        except HardGateError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        if db.get(Category, code) is None:
            raise HTTPException(status_code=422, detail=f"Category '{code}' chưa tồn tại")
        mapping.category_code = code
    else:
        # Clear stale category_code when reverting to pending/ignored without an explicit value.
        mapping.category_code = None

    mapping.status = payload.status.value
    db.commit()
    db.refresh(mapping)
    return mapping
