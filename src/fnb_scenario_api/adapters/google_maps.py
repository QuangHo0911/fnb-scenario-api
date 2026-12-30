from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from ..enums import LocationCode
from ..hard_gates import validate_and_sanitize_business_url
from ..schemas import RawReviewIngestItem
from .base import BaseReviewAdapter

# Keys that may contain reviewer identity/PII and MUST be stripped before calling the API.
FORBIDDEN_AUTHOR_PII_KEYS: frozenset[str] = frozenset(
    {
        "author",
        "author_name",
        "author_url",
        "author_id",
        "profile_url",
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


class GoogleMapsReviewAdapter(BaseReviewAdapter):
    """Adapter converting PII-free Google Maps review records into RawReviewIngestItem.

    Preserves `text_original` and `rating` verbatim without rewriting.
    Missing or relative-only `published_at` values stay `None` (never fabricated).
    """

    platform: str = "google_maps"

    def __init__(self, place_defaults: dict[str, Any] | None = None) -> None:
        self.place_defaults = strip_author_pii_fields(place_defaults or {})

    def to_ingest_item(self, raw_record: dict[str, Any]) -> RawReviewIngestItem:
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

        place_id_raw = merged.get("place_id")
        place_id = str(place_id_raw).strip() if place_id_raw else None
        business_id_raw = merged.get("business_id")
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

        rating_raw = merged.get("rating")
        rating: int | None = int(rating_raw) if isinstance(rating_raw, int) and not isinstance(rating_raw, bool) else None

        text_raw = clean_rec.get("text_original", "")
        text_original = text_raw if isinstance(text_raw, str) else ""
        text_vi_raw = clean_rec.get("text_vi")
        text_vi = text_vi_raw.strip() if isinstance(text_vi_raw, str) and text_vi_raw.strip() else None

        # Only accept strict ISO-8601 published_at; ignore relative strings like "a week ago".
        published_at = _parse_iso_datetime(clean_rec.get("published_at"))
        fetched_at = _parse_iso_datetime(merged.get("fetched_at") or merged.get("captured_at_utc"))

        ext_raw = clean_rec.get("review_external_id")
        review_external_id = str(ext_raw).strip() if isinstance(ext_raw, str) and ext_raw.strip() else None

        return RawReviewIngestItem(
            platform=self.platform,
            place_id=place_id,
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
            text_vi=text_vi,
            rating=rating,
            published_at=published_at,
            fetched_at=fetched_at,
        )
