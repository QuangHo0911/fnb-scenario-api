from __future__ import annotations

import hashlib
import re
from datetime import UTC, datetime
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from ..enums import LocationCode
from ..hard_gates import validate_and_sanitize_business_url
from ..schemas import OwnerResponseEntry, OwnerResponsePayload, RawReviewIngestItem
from .base import BaseReviewAdapter

# Keys that may contain reviewer identity/PII and MUST be stripped before calling the API.
FORBIDDEN_AUTHOR_PII_KEYS: frozenset[str] = frozenset(
    {
        "author",
        "author_name",
        "author_url",
        "author_id",
        "author_review_count",
        "author_is_local_guide",
        "profile_url",
        "profile_picture",
        "profile_photo_url",
        "avatar_url",
        "reviewer",
        "reviewer_name",
        "reviewer_id",
        "reviewer_url",
        "user",
        "user_id",
        "user_name",
        "contrib_id",
        "contrib_url",
        "contributor_id",
        "contributor_url",
        "avatar",
        "data_review_id",
    }
)

_MAPS_NOISE_QUERY_PARAMS: frozenset[str] = frozenset({"hl", "gl", "entry", "g_ep", "shorturl"})
_CAMEL_BOUNDARY_1 = re.compile(r"([a-z0-9])([A-Z])")
_CAMEL_BOUNDARY_2 = re.compile(r"([A-Z]+)([A-Z][a-z])")
_NON_ALNUM_RUN = re.compile(r"[^a-zA-Z0-9]+")
_FTID_RE = re.compile(r"^0x[0-9a-f]+:0x[0-9a-f]+$", re.IGNORECASE)
_SUB_RATING_KEYS: frozenset[str] = frozenset({"food", "service", "atmosphere"})


def _normalize_key(key: str) -> str:
    """Normalize CamelCase, kebab-case, dot, or spaced keys into lowercase snake_case."""
    text = _NON_ALNUM_RUN.sub("_", key.strip())
    text = _CAMEL_BOUNDARY_2.sub(r"\1_\2", text)
    text = _CAMEL_BOUNDARY_1.sub(r"\1_\2", text)
    return text.strip("_").lower()


def _strip_author_pii_value(value: Any) -> Any:
    if isinstance(value, dict):
        return strip_author_pii_fields(value)
    if isinstance(value, list):
        return [_strip_author_pii_value(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_strip_author_pii_value(item) for item in value)
    return value


def strip_author_pii_fields(record: dict[str, Any]) -> dict[str, Any]:
    """Return a deep-sanitized copy removing known reviewer/author identity fields recursively."""
    cleaned: dict[str, Any] = {}
    for k, v in record.items():
        if isinstance(k, str) and _normalize_key(k) in FORBIDDEN_AUTHOR_PII_KEYS:
            continue
        cleaned[k] = _strip_author_pii_value(v)
    return cleaned


def canonicalize_google_maps_url(url: str | None) -> str | None:
    """Clean Google Maps venue URL noise params and pass through HG-BIZ-02 sanitizer."""
    if not url or not url.strip():
        return None
    parts = urlsplit(url.strip())
    if parts.scheme.lower() in ("http", "https") and parts.hostname:
        kept = [
            (k, v)
            for k, v in parse_qsl(parts.query, keep_blank_values=True)
            if k.strip().lower() not in _MAPS_NOISE_QUERY_PARAMS
        ]
        cleaned = urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(kept, doseq=True), ""))
    else:
        cleaned = url.strip()
    return validate_and_sanitize_business_url(cleaned)


def _parse_iso_datetime(value: Any) -> datetime | None:
    """Parse strict ISO-8601 datetime only; never fabricate dates from relative strings."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo is not None else value.replace(tzinfo=UTC)
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    candidate = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        dt = datetime.fromisoformat(candidate)
    except ValueError:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


def _coerce_rating_int(value: Any) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value if 1 <= value <= 5 else None
    if isinstance(value, float) and value.is_integer():
        iv = int(value)
        return iv if 1 <= iv <= 5 else None
    return None


def _coerce_nonneg_int(value: Any) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int) and value >= 0:
        return value
    return None


def _hash_external_review_id(raw_id: Any) -> str | None:
    if not isinstance(raw_id, str) or not raw_id.strip():
        return None
    digest = hashlib.sha256(raw_id.strip().encode("utf-8")).hexdigest()[:32]
    return f"gmr_{digest}"


def _extract_multilingual_text(
    clean_rec: dict[str, Any],
) -> tuple[str, str | None, str | None, str | None]:
    """Return (text_original, text_en, text_vi, original_language_raw) across v1 & v2 formats."""
    raw_lang = clean_rec.get("original_language_raw") or clean_rec.get("original_language")
    orig_lang = str(raw_lang).strip() if isinstance(raw_lang, str) and raw_lang.strip() else None

    text_original = ""
    text_en: str | None = None
    text_vi: str | None = None

    if isinstance(clean_rec.get("text_original"), str):
        text_original = clean_rec["text_original"]
    elif isinstance(clean_rec.get("review_text"), dict):
        rt = {
            str(k).strip(): v.strip()
            for k, v in clean_rec["review_text"].items()
            if isinstance(k, str) and isinstance(v, str) and v.strip()
        }
        if rt:
            if orig_lang and orig_lang in rt:
                text_original = rt[orig_lang]
            else:
                first_lang, first_text = next(iter(rt.items()))
                text_original = first_text
                orig_lang = orig_lang or first_lang
            if "en" in rt:
                text_en = rt["en"]
            if "vi" in rt and (orig_lang or "").lower() != "vi":
                text_vi = rt["vi"]
    elif isinstance(clean_rec.get("review_text"), str):
        text_original = clean_rec["review_text"]

    explicit_en = clean_rec.get("text_en")
    if isinstance(explicit_en, str) and explicit_en.strip():
        text_en = explicit_en.strip()

    explicit_vi = clean_rec.get("text_vi")
    if isinstance(explicit_vi, str) and explicit_vi.strip():
        text_vi = explicit_vi.strip()

    return text_original, text_en, text_vi, orig_lang


def _extract_sub_ratings(raw_sub: Any) -> dict[str, int]:
    if not isinstance(raw_sub, dict):
        return {}
    out: dict[str, int] = {}
    for k, v in raw_sub.items():
        if not isinstance(k, str):
            continue
        key = _normalize_key(k)
        iv = _coerce_rating_int(v)
        if key and iv is not None:
            out[key] = iv
    return out


def _extract_review_attributes(raw_attrs: Any, sub_ratings: dict[str, int]) -> dict[str, Any]:
    if not isinstance(raw_attrs, dict):
        return {}
    sanitized = strip_author_pii_fields(raw_attrs)
    out: dict[str, Any] = {}
    for k, v in sanitized.items():
        if not isinstance(k, str):
            continue
        key = _normalize_key(k)
        if not key or (key in _SUB_RATING_KEYS and key in sub_ratings):
            continue
        if v is None or v == "" or v == []:
            continue
        if isinstance(v, (str, int, float, bool)):
            out[key] = v
        elif isinstance(v, list):
            items = [x for x in v if isinstance(x, (str, int, float, bool)) and x != ""]
            if items:
                out[key] = items[:50]
    return out


def _extract_owner_response(clean_rec: dict[str, Any]) -> OwnerResponsePayload | None:
    if isinstance(clean_rec.get("owner_response"), dict):
        return OwnerResponsePayload.model_validate(clean_rec["owner_response"])
    raw_or = clean_rec.get("owner_responses")
    if not isinstance(raw_or, dict) or not raw_or:
        return None
    translations: dict[str, OwnerResponseEntry] = {}
    for lang, entry in raw_or.items():
        if not isinstance(lang, str) or not isinstance(entry, dict):
            continue
        txt = entry.get("text")
        if not isinstance(txt, str) or not txt.strip():
            continue
        dt = _parse_iso_datetime(entry.get("replied_at") or entry.get("date"))
        translations[lang.strip()] = OwnerResponseEntry(text=txt.strip(), replied_at=dt)
    if not translations:
        return None
    preferred_lang = (
        "vi"
        if "vi" in translations
        else ("en" if "en" in translations else next(iter(translations.keys())))
    )
    primary = translations[preferred_lang]
    return OwnerResponsePayload(
        language=preferred_lang,
        text=primary.text,
        replied_at=primary.replied_at,
        translations=translations,
    )


class GoogleMapsReviewAdapter(BaseReviewAdapter):
    """Adapter converting PII-free Google Maps review records (v1 & schema v2) into RawReviewIngestItem.

    Preserves `text_original` and `rating` verbatim without rewriting.
    Missing or relative-only `published_at` values stay `None` (never fabricated).
    Strictly drops author identity fields (`author`, `profile_url`, `profile_picture`,
    `author_review_count`) while optionally preserving boolean `is_local_guide`.
    """

    platform: str = "google_maps"

    def __init__(self, place_defaults: dict[str, Any] | None = None) -> None:
        self.place_defaults = strip_author_pii_fields(place_defaults or {})

    def to_ingest_item(self, raw_record: dict[str, Any]) -> RawReviewIngestItem:
        # Read strictly boolean Local Guide flag before stripping all author_* keys.
        raw_lg = raw_record.get("is_local_guide")
        if not isinstance(raw_lg, bool):
            cand_lg = raw_record.get("author_is_local_guide")
            raw_lg = cand_lg if isinstance(cand_lg, bool) else None

        clean_rec = strip_author_pii_fields(raw_record)
        merged = {**self.place_defaults, **clean_rec}

        business_name = merged.get("business_name") or merged.get("name")
        if not isinstance(business_name, str) or not business_name.strip():
            raise ValueError("Missing required 'business_name' for GoogleMapsReviewAdapter")

        loc_raw = merged.get("location")
        if not isinstance(loc_raw, str):
            raise ValueError("Missing required 'location' (HCM | HAN | DAD)")
        location = LocationCode(loc_raw.strip().upper())

        raw_category = merged.get("raw_category") or merged.get("category")
        if not isinstance(raw_category, str) or not raw_category.strip():
            raise ValueError("Missing required 'raw_category' for GoogleMapsReviewAdapter")

        default_place_id = (
            str(self.place_defaults["place_id"]).strip()
            if self.place_defaults.get("place_id")
            else None
        )
        default_business_id = (
            str(self.place_defaults["business_id"]).strip()
            if self.place_defaults.get("business_id")
            else default_place_id
        )
        rec_place_id_raw = clean_rec.get("place_id")
        rec_place_id = str(rec_place_id_raw).strip() if rec_place_id_raw else None
        source_place_id_raw = clean_rec.get("source_place_id") or self.place_defaults.get("source_place_id")
        source_place_id = str(source_place_id_raw).strip() if source_place_id_raw else None

        # Keep canonical ChIJ place/business IDs intact when v2 record only carries a hex ftid.
        if rec_place_id and _FTID_RE.match(rec_place_id) and (default_business_id or default_place_id):
            source_place_id = source_place_id or rec_place_id
            place_id = default_place_id
            business_id = (
                str(clean_rec["business_id"]).strip()
                if clean_rec.get("business_id")
                else default_business_id
            )
        else:
            place_id = rec_place_id or default_place_id
            business_id_raw = clean_rec.get("business_id") or default_business_id
            business_id = str(business_id_raw).strip() if business_id_raw else place_id

        business_url_raw = merged.get("business_url") or merged.get("business_url_raw")
        business_url = canonicalize_google_maps_url(business_url_raw) if business_url_raw else None

        secondary_raw = merged.get("raw_secondary_categories")
        if secondary_raw is None:
            raw_secondary: list[str] = []
        elif isinstance(secondary_raw, (list, tuple)):
            raw_secondary = [str(s).strip() for s in secondary_raw if str(s).strip()]
        else:
            raise ValueError("raw_secondary_categories must be a list or tuple of strings")

        rating = _coerce_rating_int(merged.get("rating"))
        text_original, text_en, text_vi, original_language_raw = _extract_multilingual_text(clean_rec)

        # Only accept strict ISO-8601 datetimes; ignore relative strings like "a week ago".
        published_at = _parse_iso_datetime(clean_rec.get("published_at") or clean_rec.get("review_date"))
        source_updated_at = _parse_iso_datetime(
            clean_rec.get("source_updated_at") or clean_rec.get("review_updated_date")
        )
        fetched_at = _parse_iso_datetime(merged.get("fetched_at") or merged.get("captured_at_utc"))

        ext_raw = clean_rec.get("review_external_id")
        if isinstance(ext_raw, str) and ext_raw.strip():
            review_external_id = ext_raw.strip()
        else:
            review_external_id = _hash_external_review_id(clean_rec.get("review_id"))

        sub_ratings = _extract_sub_ratings(clean_rec.get("sub_ratings"))
        review_attributes = _extract_review_attributes(clean_rec.get("review_attributes"), sub_ratings)
        owner_response = _extract_owner_response(clean_rec)

        likes_count = _coerce_nonneg_int(
            clean_rec["likes_count"] if "likes_count" in clean_rec else clean_rec.get("likes")
        )
        views_count = _coerce_nonneg_int(
            clean_rec["views_count"] if "views_count" in clean_rec else clean_rec.get("views")
        )
        if "image_count" in clean_rec and _coerce_nonneg_int(clean_rec.get("image_count")) is not None:
            image_count = int(clean_rec["image_count"])
        elif isinstance(clean_rec.get("user_images"), list):
            image_count = len(clean_rec["user_images"])
        else:
            image_count = 0

        return RawReviewIngestItem(
            platform=self.platform,
            place_id=place_id,
            source_place_id=source_place_id,
            business_id=business_id,
            business_url=business_url,
            business_name=business_name.strip(),
            location=location,
            district=str(merged["district"]).strip() if merged.get("district") else None,
            address=str(merged["address"]).strip() if merged.get("address") else None,
            raw_category=raw_category.strip(),
            raw_secondary_categories=raw_secondary,
            review_external_id=review_external_id,
            text_original=text_original,
            text_en=text_en,
            text_vi=text_vi,
            original_language_raw=original_language_raw,
            rating=rating,
            published_at=published_at,
            source_updated_at=source_updated_at,
            fetched_at=fetched_at,
            is_local_guide=raw_lg,
            sub_ratings=sub_ratings,
            review_attributes=review_attributes,
            owner_response=owner_response,
            likes_count=likes_count,
            views_count=views_count,
            image_count=image_count,
        )
