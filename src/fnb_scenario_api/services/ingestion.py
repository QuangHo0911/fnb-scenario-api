from __future__ import annotations

import re
from datetime import UTC

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db.models import (
    Category,
    IngestionQuarantine,
    RawReview,
    Scenario,
    ScenarioReview,
    SourceCategoryMapping,
    utcnow,
)
from ..enums import (
    MappingStatus,
    QuarantineStatus,
    ReviewFilterStatus,
    ReviewLanguage,
    ScenarioReviewRole,
    TranslationStatus,
)
from ..hard_gates import (
    HardGateError,
    validate_and_sanitize_business_url,
    validate_business_id,
    validate_business_name,
    validate_category_code,
    validate_highlights,
    validate_no_pii_text,
    validate_raw_review_ids,
    validate_scenario_description,
    validate_scenario_title,
    validate_secondary_categories,
)
from ..normalize import compute_review_dedupe_key, normalize_category_key, normalize_whitespace
from ..pii_guards import detect_pii_and_links, redact_pii_and_links
from ..review_quality import evaluate_review_quality
from ..schemas import (
    IngestItemOutcome,
    IngestReviewsRequest,
    IngestReviewsResponse,
    OwnerResponsePayload,
    QuarantineReprocessResponse,
    ScenarioCreate,
    ScenarioUpdate,
)


_HASHED_EXT_ID_RE = re.compile(r"^gmr_[0-9a-f]{32}$")


def _sanitize_text_if_pii(value: str) -> str:
    return redact_pii_and_links(value) if detect_pii_and_links(value) else value


def _sanitize_attributes(attrs: dict) -> dict:
    cleaned: dict = {}
    for k, v in attrs.items():
        if isinstance(v, str):
            cleaned[k] = _sanitize_text_if_pii(normalize_whitespace(v))
        elif isinstance(v, list):
            cleaned[k] = [
                _sanitize_text_if_pii(normalize_whitespace(x)) if isinstance(x, str) else x
                for x in v
            ]
        else:
            cleaned[k] = v
    return cleaned


def _serialize_owner_response(payload: OwnerResponsePayload | None) -> dict | None:
    if payload is None:
        return None
    replied_dt = _to_utc_aware(payload.replied_at)
    translations_out: dict[str, dict] = {}
    for lang, entry in payload.translations.items():
        t_dt = _to_utc_aware(entry.replied_at)
        translations_out[normalize_whitespace(lang)] = {
            "text": _sanitize_text_if_pii(entry.text),
            "replied_at": t_dt.isoformat() if t_dt is not None else None,
        }
    return {
        "language": normalize_whitespace(payload.language) if payload.language else None,
        "text": _sanitize_text_if_pii(payload.text),
        "replied_at": replied_dt.isoformat() if replied_dt is not None else None,
        "translations": translations_out,
    }


def _is_active_category(session: Session, category_code: str | None) -> bool:
    if not category_code:
        return False
    cat = session.get(Category, category_code)
    return cat is not None and cat.is_active


def _get_or_create_mapping(session: Session, platform: str, raw_category: str) -> SourceCategoryMapping:
    norm = normalize_category_key(raw_category)
    plat = platform.strip().lower()
    mapping = session.scalar(
        select(SourceCategoryMapping).where(
            SourceCategoryMapping.platform == plat,
            SourceCategoryMapping.raw_category_norm == norm,
        )
    )
    if mapping is None:
        mapping = SourceCategoryMapping(
            platform=plat,
            raw_category=normalize_whitespace(raw_category),
            raw_category_norm=norm,
            category_code=None,
            status=MappingStatus.PENDING.value,
            review_count=0,
        )
        session.add(mapping)
        session.flush()
    return mapping


def _resolve_secondary_codes(
    session: Session, platform: str, raw_secondary: list[str], primary_code: str | None
) -> list[str]:
    resolved: list[str] = []
    plat = platform.strip().lower()
    for label in raw_secondary:
        norm = normalize_category_key(label)
        if not norm:
            continue
        mapping = session.scalar(
            select(SourceCategoryMapping).where(
                SourceCategoryMapping.platform == plat,
                SourceCategoryMapping.raw_category_norm == norm,
                SourceCategoryMapping.status == MappingStatus.APPROVED.value,
            )
        )
        if (
            mapping
            and mapping.category_code
            and mapping.category_code != primary_code
            and _is_active_category(session, mapping.category_code)
            and mapping.category_code not in resolved
        ):
            resolved.append(mapping.category_code)
    return resolved[:9]


def _dedupe_raw_secondary(labels: list[str]) -> list[str]:
    deduped: list[str] = []
    seen_norms: set[str] = set()
    for label in labels:
        cleaned = normalize_whitespace(label)
        norm = normalize_category_key(cleaned)
        if cleaned and norm and norm not in seen_norms:
            seen_norms.add(norm)
            deduped.append(cleaned)
    return deduped


def _to_utc_aware(dt):
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def ingest_reviews(session: Session, payload: IngestReviewsRequest) -> IngestReviewsResponse:
    # Validate metadata fields upfront across the whole batch so HardGateError fails atomically.
    validated_items: list[
        tuple[str, str | None, str | None, str | None, str | None, str | None, str | None, str | None, str]
    ] = []
    for item in payload.items:
        business_name = validate_business_name(item.business_name)
        place_id = normalize_whitespace(item.place_id) or None if item.place_id else None
        source_place_id = (
            validate_no_pii_text(item.source_place_id, "source_place_id") or None
            if item.source_place_id
            else None
        )
        raw_bid = item.business_id if item.business_id else place_id
        business_id = validate_business_id(raw_bid) if raw_bid else None
        business_url = (
            validate_and_sanitize_business_url(item.business_url) if item.business_url else None
        )
        district = validate_no_pii_text(item.district, "district") or None if item.district else None
        if item.review_external_id:
            norm_ext = normalize_whitespace(item.review_external_id)
            review_external_id = (
                norm_ext
                if _HASHED_EXT_ID_RE.fullmatch(norm_ext)
                else (validate_no_pii_text(norm_ext, "review_external_id") or None)
            )
        else:
            review_external_id = None
        address = normalize_whitespace(item.address) or None if item.address else None
        platform = normalize_whitespace(item.platform).lower()
        validated_items.append(
            (
                business_name,
                place_id,
                source_place_id,
                business_id,
                business_url,
                district,
                review_external_id,
                address,
                platform,
            )
        )

    outcomes: list[IngestItemOutcome] = []
    accepted_cnt = 0
    rejected_cnt = 0
    quarantined_cnt = 0
    duplicate_cnt = 0

    for idx, item in enumerate(payload.items):
        (
            business_name,
            place_id,
            source_place_id,
            business_id,
            business_url,
            district,
            review_external_id,
            address,
            platform,
        ) = validated_items[idx]
        text_original = item.text_original.strip()
        dedupe_key = compute_review_dedupe_key(
            platform=platform,
            place_id=place_id,
            business_name=business_name,
            external_id=review_external_id,
            text_original=text_original,
        )

        existing = session.scalar(select(RawReview).where(RawReview.dedupe_key == dedupe_key))
        if existing is not None:
            duplicate_cnt += 1
            outcomes.append(
                IngestItemOutcome(
                    index=idx,
                    status="duplicate",
                    raw_review_id=existing.id,
                    quality_score=existing.quality_score,
                    primary_category_code=existing.primary_category_code,
                    reasons=["DUPLICATE_REVIEW"],
                )
            )
            continue

        quality = evaluate_review_quality(
            text_original,
            text_vi=item.text_vi,
            published_at=item.published_at,
            min_score=payload.min_score,
            max_age_days=payload.max_age_days,
        )
        mapping = _get_or_create_mapping(session, platform, item.raw_category)
        mapping.review_count += 1

        mapping_is_ignored = mapping.status == MappingStatus.IGNORED.value
        mapping_is_approved = (
            mapping.status == MappingStatus.APPROVED.value and mapping.category_code is not None
        )
        primary_is_active = mapping_is_approved and _is_active_category(session, mapping.category_code)
        primary_code = mapping.category_code if primary_is_active else None
        raw_secondary_deduped = _dedupe_raw_secondary(item.raw_secondary_categories)
        secondary_codes = _resolve_secondary_codes(
            session, platform, raw_secondary_deduped, primary_code
        )

        reasons = list(quality.reject_reasons)
        q_reason: str | None = None
        if not quality.accepted and not quality.needs_translation:
            filter_status = ReviewFilterStatus.REJECTED.value
            if mapping_is_ignored:
                reasons.append("CATEGORY_IGNORED")
            rejected_cnt += 1
        elif mapping_is_ignored:
            filter_status = ReviewFilterStatus.REJECTED.value
            reasons.append("CATEGORY_IGNORED")
            rejected_cnt += 1
        elif mapping_is_approved and not primary_is_active:
            filter_status = ReviewFilterStatus.QUARANTINED.value
            q_reason = "CATEGORY_INACTIVE"
            reasons.append(q_reason)
            quarantined_cnt += 1
        elif not mapping_is_approved:
            filter_status = ReviewFilterStatus.QUARANTINED.value
            q_reason = (
                "CATEGORY_PENDING_REVIEW"
                if mapping.status == MappingStatus.PENDING.value
                else "UNKNOWN_CATEGORY"
            )
            reasons.append(q_reason)
            quarantined_cnt += 1
        elif quality.needs_translation:
            filter_status = ReviewFilterStatus.QUARANTINED.value
            q_reason = "TRANSLATION_PENDING_VI"
            quarantined_cnt += 1
        else:
            filter_status = ReviewFilterStatus.ACCEPTED.value
            accepted_cnt += 1

        # Redact detected phone/email/URL/handle before persisting rejected PII reviews.
        stored_text = _sanitize_text_if_pii(text_original)
        stored_text_en = _sanitize_text_if_pii(item.text_en) if item.text_en else None
        if item.text_vi:
            stored_text_vi: str | None = _sanitize_text_if_pii(item.text_vi)
            translation_status = TranslationStatus.TRANSLATED.value
        elif quality.language == ReviewLanguage.VI:
            stored_text_vi = stored_text
            translation_status = TranslationStatus.NOT_NEEDED.value
        else:
            stored_text_vi = None
            translation_status = TranslationStatus.PENDING.value

        original_lang_raw = (
            normalize_whitespace(item.original_language_raw) or None
            if item.original_language_raw
            else None
        )

        review = RawReview(
            platform=platform,
            place_id=place_id,
            source_place_id=source_place_id,
            business_id=business_id,
            business_url=business_url,
            business_name=business_name,
            location=item.location.value,
            district=district,
            address=address,
            raw_category=normalize_whitespace(item.raw_category),
            raw_secondary_categories_json=raw_secondary_deduped,
            primary_category_code=primary_code,
            secondary_category_codes_json=secondary_codes,
            review_external_id=review_external_id,
            dedupe_key=dedupe_key,
            text_original=stored_text,
            text_en=stored_text_en,
            text_vi=stored_text_vi,
            translation_status=translation_status,
            language=quality.language.value,
            original_language_raw=original_lang_raw,
            rating=item.rating,
            published_at=_to_utc_aware(item.published_at),
            source_updated_at=_to_utc_aware(item.source_updated_at),
            fetched_at=_to_utc_aware(item.fetched_at) or utcnow(),
            is_local_guide=item.is_local_guide,
            sub_ratings_json=dict(item.sub_ratings),
            review_attributes_json=_sanitize_attributes(item.review_attributes),
            owner_response_json=_serialize_owner_response(item.owner_response),
            likes_count=item.likes_count,
            views_count=item.views_count,
            image_count=item.image_count,
            quality_score=quality.quality_score,
            score_breakdown_json=quality.score_breakdown,
            detected_aspects_json=quality.detected_aspects,
            detected_journey_stages_json=quality.detected_journey_stages,
            filter_status=filter_status,
            reject_reasons_json=reasons,
        )
        session.add(review)
        session.flush()

        if filter_status == ReviewFilterStatus.QUARANTINED.value and q_reason is not None:
            session.add(
                IngestionQuarantine(
                    raw_review_id=review.id,
                    mapping_id=mapping.id,
                    platform=platform,
                    raw_category=review.raw_category,
                    reason=q_reason,
                    status=QuarantineStatus.OPEN.value,
                )
            )

        outcomes.append(
            IngestItemOutcome(
                index=idx,
                status=filter_status,
                raw_review_id=review.id,
                quality_score=quality.quality_score,
                primary_category_code=primary_code,
                reasons=reasons,
            )
        )

    session.commit()
    return IngestReviewsResponse(
        total=len(payload.items),
        accepted=accepted_cnt,
        rejected=rejected_cnt,
        quarantined=quarantined_cnt,
        duplicates=duplicate_cnt,
        outcomes=outcomes,
    )


def reprocess_quarantine(
    session: Session,
    *,
    mapping_id: int | None = None,
    min_score: int = 50,
    max_age_days: int | None = 730,
) -> QuarantineReprocessResponse:
    stmt = select(IngestionQuarantine).where(IngestionQuarantine.status == QuarantineStatus.OPEN.value)
    if mapping_id is not None:
        stmt = stmt.where(IngestionQuarantine.mapping_id == mapping_id)

    entries = list(session.scalars(stmt))
    checked = 0
    resolved_accepted = 0
    resolved_rejected = 0
    resolved_ignored = 0
    still_open = 0

    for entry in entries:
        checked += 1
        mapping = session.get(SourceCategoryMapping, entry.mapping_id) if entry.mapping_id else None
        if mapping is None or mapping.status != MappingStatus.APPROVED.value or not mapping.category_code:
            if mapping is not None and mapping.status == MappingStatus.IGNORED.value:
                review = session.get(RawReview, entry.raw_review_id)
                if review is not None:
                    review.primary_category_code = None
                    review.filter_status = ReviewFilterStatus.REJECTED.value
                    review.reject_reasons_json = ["CATEGORY_IGNORED"]
                entry.status = QuarantineStatus.IGNORED.value
                entry.resolved_at = utcnow()
                resolved_ignored += 1
            else:
                still_open += 1
            continue

        review = session.get(RawReview, entry.raw_review_id)
        if review is None:
            entry.status = QuarantineStatus.RESOLVED.value
            entry.resolved_at = utcnow()
            resolved_rejected += 1
            continue

        if not _is_active_category(session, mapping.category_code):
            review.primary_category_code = None
            review.reject_reasons_json = ["CATEGORY_INACTIVE"]
            still_open += 1
            continue

        quality = evaluate_review_quality(
            review.text_original,
            text_vi=review.text_vi,
            published_at=review.published_at,
            min_score=min_score,
            max_age_days=max_age_days,
        )
        review.primary_category_code = mapping.category_code
        review.secondary_category_codes_json = _resolve_secondary_codes(
            session, review.platform, review.raw_secondary_categories_json, mapping.category_code
        )
        review.quality_score = quality.quality_score
        review.score_breakdown_json = quality.score_breakdown
        review.detected_aspects_json = quality.detected_aspects
        review.detected_journey_stages_json = quality.detected_journey_stages

        if quality.needs_translation:
            review.filter_status = ReviewFilterStatus.QUARANTINED.value
            review.reject_reasons_json = ["TRANSLATION_PENDING_VI"]
            still_open += 1
            continue
        if quality.accepted:
            review.filter_status = ReviewFilterStatus.ACCEPTED.value
            review.reject_reasons_json = []
            resolved_accepted += 1
        else:
            review.filter_status = ReviewFilterStatus.REJECTED.value
            review.reject_reasons_json = list(quality.reject_reasons)
            resolved_rejected += 1

        entry.status = QuarantineStatus.RESOLVED.value
        entry.resolved_at = utcnow()

    session.commit()
    return QuarantineReprocessResponse(
        checked=checked,
        resolved_accepted=resolved_accepted,
        resolved_rejected=resolved_rejected,
        resolved_ignored=resolved_ignored,
        still_open=still_open,
    )


def create_scenario(session: Session, payload: ScenarioCreate) -> Scenario:
    title = validate_scenario_title(payload.scenario_title)
    business_name = validate_business_name(payload.business_name)
    description = validate_scenario_description(payload.scenario_description)
    district = validate_no_pii_text(payload.district, "district") or None if payload.district else None
    likes, dislikes = validate_highlights(payload.highlights.likes, payload.highlights.dislikes)
    primary_code = validate_category_code(payload.primary_category_code, field="primary_category_code")
    secondary_codes = [
        c for c in validate_secondary_categories(payload.secondary_categories) if c != primary_code
    ]

    primary_cat = session.get(Category, primary_code)
    if primary_cat is None or not primary_cat.is_active:
        raise HardGateError(
            "HG-CAT-03",
            "primary_category_code",
            f"Category '{primary_code}' chưa tồn tại hoặc đang tắt",
        )
    for sec_code in secondary_codes:
        sec_cat = session.get(Category, sec_code)
        if sec_cat is None or not sec_cat.is_active:
            raise HardGateError(
                "HG-CAT-03",
                "secondary_categories",
                f"Secondary category '{sec_code}' chưa tồn tại hoặc đang tắt",
            )

    link_roles: dict[str, str] = {}
    for link in payload.review_links:
        rid = normalize_whitespace(link.raw_review_id)
        if not rid:
            continue
        if rid in link_roles and link_roles[rid] != link.role.value:
            raise HardGateError(
                "HG-SCN-04",
                "review_links",
                f"raw_review_id '{rid}' bị khai báo trùng với role xung đột ('{link_roles[rid]}' vs '{link.role.value}')",
            )
        link_roles[rid] = link.role.value

    has_primary = any(role == ScenarioReviewRole.PRIMARY.value for role in link_roles.values())
    for rid in payload.raw_review_ids:
        cleaned = normalize_whitespace(rid)
        if cleaned and cleaned not in link_roles:
            if not has_primary:
                link_roles[cleaned] = ScenarioReviewRole.PRIMARY.value
                has_primary = True
            else:
                link_roles[cleaned] = ScenarioReviewRole.SUPPORTING.value

    review_ids = validate_raw_review_ids(list(link_roles.keys()))
    allowed_categories = {primary_code, *secondary_codes}
    reviews: list[RawReview] = []
    for rid in review_ids:
        rev = session.get(RawReview, rid)
        if rev is None:
            raise HardGateError("HG-SCN-04", "raw_review_ids", f"Không tìm thấy raw_review '{rid}'")
        if rev.filter_status != ReviewFilterStatus.ACCEPTED.value:
            raise HardGateError(
                "HG-SCN-04",
                "raw_review_ids",
                f"raw_review '{rid}' đang ở trạng thái '{rev.filter_status}', chỉ liên kết review 'accepted'",
            )
        if rev.location != payload.location.value:
            raise HardGateError(
                "HG-SCN-04",
                "raw_review_ids",
                f"raw_review '{rid}' có location='{rev.location}', không khớp location='{payload.location.value}' của scenario",
            )
        if rev.primary_category_code not in allowed_categories:
            raise HardGateError(
                "HG-SCN-04",
                "raw_review_ids",
                (
                    f"raw_review '{rid}' có primary_category_code='{rev.primary_category_code}', "
                    f"không thuộc nhóm category của scenario {sorted(allowed_categories)}"
                ),
            )
        reviews.append(rev)

    ratings = [r.rating for r in reviews if r.rating is not None]
    rating_avg = round(sum(ratings) / len(ratings), 2) if ratings else None
    quality_avg = round(sum(r.quality_score for r in reviews) / len(reviews))

    pub_dates = [_to_utc_aware(r.published_at) for r in reviews if r.published_at is not None]
    published_from = min(pub_dates) if pub_dates else None
    published_to = max(pub_dates) if pub_dates else None

    unique_place_ids = {r.place_id for r in reviews if r.place_id}
    place_id = next(iter(unique_place_ids)) if len(unique_place_ids) == 1 else None
    unique_business_ids = {r.business_id for r in reviews if r.business_id}
    business_id = (
        validate_business_id(payload.business_id)
        if payload.business_id
        else (next(iter(unique_business_ids)) if len(unique_business_ids) == 1 else None)
    )
    unique_business_urls = {r.business_url for r in reviews if r.business_url}
    business_url = (
        validate_and_sanitize_business_url(payload.business_url)
        if payload.business_url
        else (next(iter(unique_business_urls)) if len(unique_business_urls) == 1 else None)
    )
    unique_platforms = {r.platform for r in reviews}
    source_platform = next(iter(unique_platforms)) if len(unique_platforms) == 1 else "mixed"

    if payload.aspects is not None:
        aspects = list(dict.fromkeys(a.value for a in payload.aspects))
    else:
        aspects = list(dict.fromkeys(a for r in reviews for a in (r.detected_aspects_json or [])))

    if payload.journey_stages is not None:
        stages = list(dict.fromkeys(s.value for s in payload.journey_stages))
    else:
        stages = list(dict.fromkeys(s for r in reviews for s in (r.detected_journey_stages_json or [])))

    scenario = Scenario(
        scenario_title=title,
        business_name=business_name,
        primary_category_code=primary_code,
        secondary_category_codes_json=secondary_codes,
        location=payload.location.value,
        district=district,
        scenario_description=description,
        sentiment=payload.sentiment.value,
        rating_avg=rating_avg,
        aspects_json=aspects,
        journey_stages_json=stages,
        highlights_likes_json=likes,
        highlights_dislikes_json=dislikes,
        quality_score=quality_avg,
        review_count_used=len(reviews),
        is_synthesized=len(reviews) > 1,
        source_platform=source_platform,
        place_id=place_id,
        business_id=business_id,
        business_url=business_url,
        published_from=published_from,
        published_to=published_to,
    )
    session.add(scenario)
    session.flush()

    for rev in reviews:
        session.add(
            ScenarioReview(
                scenario_id=scenario.id,
                raw_review_id=rev.id,
                role=link_roles[rev.id],
            )
        )

    session.commit()
    session.refresh(scenario)
    return scenario


def apply_review_translation(
    session: Session,
    review: RawReview,
    *,
    text_vi: str,
    min_score: int = 50,
    max_age_days: int | None = 730,
) -> RawReview:
    """Attach a Vietnamese translation to any raw_review and re-evaluate on the VI CX rubric."""
    cleaned_vi = validate_no_pii_text(text_vi, "text_vi")
    review.text_vi = cleaned_vi
    review.translation_status = TranslationStatus.TRANSLATED.value

    quality = evaluate_review_quality(
        review.text_original,
        text_vi=cleaned_vi,
        published_at=review.published_at,
        min_score=min_score,
        max_age_days=max_age_days,
    )
    review.quality_score = quality.quality_score
    review.score_breakdown_json = quality.score_breakdown
    review.detected_aspects_json = quality.detected_aspects
    review.detected_journey_stages_json = quality.detected_journey_stages

    # Close any open TRANSLATION_PENDING_VI quarantine entry once translated.
    open_trans_entries = list(
        session.scalars(
            select(IngestionQuarantine).where(
                IngestionQuarantine.raw_review_id == review.id,
                IngestionQuarantine.reason == "TRANSLATION_PENDING_VI",
                IngestionQuarantine.status == QuarantineStatus.OPEN.value,
            )
        )
    )
    for entry in open_trans_entries:
        entry.status = QuarantineStatus.RESOLVED.value
        entry.resolved_at = utcnow()

    has_active_primary = (
        review.primary_category_code is not None
        and _is_active_category(session, review.primary_category_code)
    )
    if has_active_primary:
        if quality.accepted:
            review.filter_status = ReviewFilterStatus.ACCEPTED.value
            review.reject_reasons_json = []
        else:
            review.filter_status = ReviewFilterStatus.REJECTED.value
            review.reject_reasons_json = list(quality.reject_reasons)
    else:
        # Category still pending/inactive; keep fail-closed reason without TRANSLATION_PENDING_VI.
        review.reject_reasons_json = [
            r for r in (review.reject_reasons_json or []) if r != "TRANSLATION_PENDING_VI"
        ]

    session.commit()
    session.refresh(review)
    return review


def update_scenario(session: Session, scenario: Scenario, payload: ScenarioUpdate) -> Scenario:
    if payload.scenario_title is not None:
        scenario.scenario_title = validate_scenario_title(payload.scenario_title)
    if payload.scenario_description is not None:
        scenario.scenario_description = validate_scenario_description(payload.scenario_description)
    if payload.sentiment is not None:
        scenario.sentiment = payload.sentiment.value
    if payload.aspects is not None:
        scenario.aspects_json = list(dict.fromkeys(a.value for a in payload.aspects))
    if payload.journey_stages is not None:
        scenario.journey_stages_json = list(dict.fromkeys(s.value for s in payload.journey_stages))
    if payload.highlights is not None:
        likes, dislikes = validate_highlights(payload.highlights.likes, payload.highlights.dislikes)
        scenario.highlights_likes_json = likes
        scenario.highlights_dislikes_json = dislikes
    if "district" in payload.model_fields_set:
        if payload.district is None:
            scenario.district = None
        else:
            scenario.district = validate_no_pii_text(payload.district, "district") or None
    if "business_id" in payload.model_fields_set:
        scenario.business_id = (
            validate_business_id(payload.business_id) if payload.business_id is not None else None
        )
    if "business_url" in payload.model_fields_set:
        scenario.business_url = (
            validate_and_sanitize_business_url(payload.business_url)
            if payload.business_url is not None
            else None
        )

    session.commit()
    session.refresh(scenario)
    return scenario


def apply_review_translation(
    session: Session,
    review: RawReview,
    *,
    text_vi: str,
    min_score: int = 50,
    max_age_days: int | None = 730,
) -> RawReview:
    """Attach a Vietnamese translation to any raw_review and re-evaluate on the VI CX rubric."""
    cleaned_vi = validate_no_pii_text(text_vi, "text_vi")
    review.text_vi = cleaned_vi
    review.translation_status = TranslationStatus.TRANSLATED.value

    quality = evaluate_review_quality(
        review.text_original,
        text_vi=cleaned_vi,
        published_at=review.published_at,
        min_score=min_score,
        max_age_days=max_age_days,
    )
    review.quality_score = quality.quality_score
    review.score_breakdown_json = quality.score_breakdown
    review.detected_aspects_json = quality.detected_aspects
    review.detected_journey_stages_json = quality.detected_journey_stages

    # Close any open TRANSLATION_PENDING_VI quarantine entry once translated.
    open_trans_entries = list(
        session.scalars(
            select(IngestionQuarantine).where(
                IngestionQuarantine.raw_review_id == review.id,
                IngestionQuarantine.reason == "TRANSLATION_PENDING_VI",
                IngestionQuarantine.status == QuarantineStatus.OPEN.value,
            )
        )
    )
    for entry in open_trans_entries:
        entry.status = QuarantineStatus.RESOLVED.value
        entry.resolved_at = utcnow()

    has_active_primary = (
        review.primary_category_code is not None
        and _is_active_category(session, review.primary_category_code)
    )
    if has_active_primary:
        if quality.accepted:
            review.filter_status = ReviewFilterStatus.ACCEPTED.value
            review.reject_reasons_json = []
        else:
            review.filter_status = ReviewFilterStatus.REJECTED.value
            review.reject_reasons_json = list(quality.reject_reasons)
    else:
        # Category still pending/inactive; keep fail-closed reason without TRANSLATION_PENDING_VI.
        review.reject_reasons_json = [
            r for r in (review.reject_reasons_json or []) if r != "TRANSLATION_PENDING_VI"
        ]

    session.commit()
    session.refresh(review)
    return review
