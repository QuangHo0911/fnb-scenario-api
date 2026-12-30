from __future__ import annotations

from collections import Counter, defaultdict
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db.models import RawReview, Scenario
from ..deps import get_db
from ..enums import LocationCode, ReviewFilterStatus
from ..schemas import BusinessSummaryResponse

router = APIRouter(prefix="/v1/businesses", tags=["businesses"])

_CATEGORICAL_ATTR_KEYS: tuple[str, ...] = (
    "meal_type",
    "price_per_person",
    "order_type",
    "wait_time",
    "noise_level",
    "group_size",
    "seating_type",
    "parking_space",
    "parking_options",
    "parking",
    "reservation",
    "wheelchair_accessibility",
    "vegetarian_options",
    "kid_friendliness",
    "dietary_restrictions",
)


def _to_utc_aware(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


def _top_case_insensitive(values: list[str], *, key_name: str, limit: int = 20) -> list[dict]:
    counts: Counter[str] = Counter()
    spellings: dict[str, Counter[str]] = defaultdict(Counter)
    for raw in values:
        cleaned = raw.strip()
        if not cleaned:
            continue
        norm = cleaned.lower()
        counts[norm] += 1
        spellings[norm][cleaned] += 1
    out = []
    for norm, cnt in counts.most_common(limit):
        display = spellings[norm].most_common(1)[0][0]
        out.append({key_name: display, "count": cnt})
    return out


@router.get(
    "/{business_id}/summary",
    response_model=BusinessSummaryResponse,
    summary="Tổng quan thống kê review và thuộc tính CX theo business_id",
    responses={404: {"description": "Không tìm thấy review cho business_id"}},
)
def get_business_summary(
    business_id: str,
    published_from: datetime | None = None,
    published_to: datetime | None = None,
    filter_status: ReviewFilterStatus | None = None,
    db: Session = Depends(get_db),
) -> BusinessSummaryResponse:
    bid = business_id.strip()
    exists = db.scalar(select(func.count(RawReview.id)).where(RawReview.business_id == bid)) or 0
    if exists == 0:
        raise HTTPException(
            status_code=404, detail=f"Không tìm thấy dữ liệu review cho business_id '{bid}'"
        )

    stmt = select(RawReview).where(RawReview.business_id == bid)
    if published_from is not None:
        stmt = stmt.where(RawReview.published_at >= _to_utc_aware(published_from))
    if published_to is not None:
        stmt = stmt.where(RawReview.published_at <= _to_utc_aware(published_to))
    if filter_status is not None:
        stmt = stmt.where(RawReview.filter_status == filter_status.value)

    rows = list(db.scalars(stmt))
    scenario_count = (
        db.scalar(select(func.count(Scenario.id)).where(Scenario.business_id == bid)) or 0
    )

    if not rows:
        sample = db.scalar(select(RawReview).where(RawReview.business_id == bid).limit(1))
        return BusinessSummaryResponse(
            business_id=bid,
            business_name=sample.business_name if sample else None,
            place_id=sample.place_id if sample else None,
            business_url=sample.business_url if sample else None,
            location=LocationCode(sample.location) if sample else None,
            district=sample.district if sample else None,
            primary_category_code=sample.primary_category_code if sample else None,
            star_distribution={str(s): 0 for s in range(1, 6)},
            scenario_count=scenario_count,
        )

    first = rows[0]
    source_place_ids = sorted({r.source_place_id for r in rows if r.source_place_id})
    status_counts: Counter[str] = Counter()
    trans_counts: Counter[str] = Counter()
    lang_counts: Counter[str] = Counter()
    star_counts: Counter[str] = Counter({str(s): 0 for s in range(1, 6)})
    year_counts: Counter[str] = Counter()
    rating_vals: list[int] = []
    sub_totals: dict[str, list[int]] = defaultdict(list)
    attr_counters: dict[str, Counter[str]] = defaultdict(Counter)
    dishes: list[str] = []
    tips: list[str] = []
    aspects: Counter[str] = Counter()
    stages: Counter[str] = Counter()
    dates: list[datetime] = []

    with_text = 0
    with_text_en = 0
    with_text_vi = 0
    with_sub = 0
    with_attrs = 0
    with_owner_resp = 0
    with_images = 0
    total_images = 0
    total_likes = 0
    edited_count = 0
    local_guide_count = 0

    for r in rows:
        status_counts[r.filter_status] += 1
        trans_counts[r.translation_status] += 1
        lang_counts[r.language] += 1
        if r.rating is not None:
            rating_vals.append(r.rating)
            star_counts[str(r.rating)] += 1
        if r.published_at is not None:
            dates.append(r.published_at)
            year_counts[str(r.published_at.year)] += 1
        else:
            year_counts["unknown"] += 1
        if (
            r.source_updated_at is not None
            and r.published_at is not None
            and r.source_updated_at > r.published_at
        ):
            edited_count += 1
        if r.text_original and r.text_original.strip():
            with_text += 1
        if r.text_en and r.text_en.strip():
            with_text_en += 1
        if r.text_vi and r.text_vi.strip():
            with_text_vi += 1
        if r.sub_ratings_json:
            with_sub += 1
            for sk, sv in r.sub_ratings_json.items():
                if isinstance(sv, int) and not isinstance(sv, bool):
                    sub_totals[sk].append(sv)
        if r.review_attributes_json:
            with_attrs += 1
            for key in _CATEGORICAL_ATTR_KEYS:
                val = r.review_attributes_json.get(key)
                if isinstance(val, str) and val.strip():
                    attr_counters[key][val.strip()] += 1
                elif isinstance(val, list):
                    for item in val:
                        if isinstance(item, str) and item.strip():
                            attr_counters[key][item.strip()] += 1
            rd = r.review_attributes_json.get("recommended_dishes")
            if isinstance(rd, list):
                dishes.extend(x for x in rd if isinstance(x, str))
            tt = r.review_attributes_json.get("tips_topics")
            if isinstance(tt, list):
                tips.extend(x for x in tt if isinstance(x, str))
        if r.owner_response_json:
            with_owner_resp += 1
        if r.image_count and r.image_count > 0:
            with_images += 1
            total_images += r.image_count
        if r.likes_count:
            total_likes += r.likes_count
        if r.is_local_guide is True:
            local_guide_count += 1
        for a in r.detected_aspects_json or []:
            aspects[a] += 1
        for st in r.detected_journey_stages_json or []:
            stages[st] += 1

    ordered_years: dict[str, int] = {}
    for y in sorted(k for k in year_counts if k != "unknown"):
        ordered_years[y] = year_counts[y]
    if "unknown" in year_counts:
        ordered_years["unknown"] = year_counts["unknown"]

    sub_avg = {k: round(sum(vals) / len(vals), 3) for k, vals in sorted(sub_totals.items()) if vals}
    sub_cnt = {k: len(vals) for k, vals in sorted(sub_totals.items()) if vals}
    attr_dists = {
        k: dict(cnt.most_common(12)) for k, cnt in sorted(attr_counters.items()) if cnt
    }

    return BusinessSummaryResponse(
        business_id=bid,
        business_name=first.business_name,
        place_id=first.place_id,
        source_place_ids=source_place_ids,
        business_url=next((r.business_url for r in rows if r.business_url), None),
        location=LocationCode(first.location),
        district=next((r.district for r in rows if r.district), None),
        primary_category_code=next(
            (r.primary_category_code for r in rows if r.primary_category_code), None
        ),
        total_reviews=len(rows),
        filter_status_counts=dict(status_counts.most_common()),
        translation_status_counts=dict(trans_counts.most_common()),
        avg_rating=round(sum(rating_vals) / len(rating_vals), 3) if rating_vals else None,
        star_distribution={str(s): star_counts[str(s)] for s in range(1, 6)},
        reviews_by_year=ordered_years,
        language_counts=dict(lang_counts.most_common()),
        sub_ratings_avg=sub_avg,
        sub_ratings_counts=sub_cnt,
        with_text_count=with_text,
        with_text_en_count=with_text_en,
        with_text_vi_count=with_text_vi,
        with_sub_ratings_count=with_sub,
        with_attributes_count=with_attrs,
        with_owner_response_count=with_owner_resp,
        with_images_count=with_images,
        total_images_count=total_images,
        total_likes=total_likes,
        edited_reviews_count=edited_count,
        local_guide_count=local_guide_count,
        date_min=min(dates) if dates else None,
        date_max=max(dates) if dates else None,
        attribute_distributions=attr_dists,
        top_recommended_dishes=_top_case_insensitive(dishes, key_name="name", limit=20),
        top_tips_topics=_top_case_insensitive(tips, key_name="topic", limit=20),
        top_aspects=[{"aspect": a, "count": c} for a, c in aspects.most_common()],
        top_journey_stages=[{"stage": s, "count": c} for s, c in stages.most_common()],
        scenario_count=scenario_count,
    )
