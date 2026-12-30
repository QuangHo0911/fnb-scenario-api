from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import httpx

from ..adapters.google_maps import strip_author_pii_fields

_BLOCKED_STATUS_CODES: frozenset[int] = frozenset({401, 403, 429, 451, 503})
_BLOCKED_REDIRECT_HOSTS: frozenset[str] = frozenset({"accounts.google.com", "consent.google.com"})
_MAX_BODY_SCAN_CHARS = 200_000

_BLOCK_SIGNATURES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("CAPTCHA/sorry redirect", re.compile(r"google\.com/sorry|/sorry/index", re.IGNORECASE)),
    ("unusual traffic challenge", re.compile(r"unusual traffic from your computer", re.IGNORECASE)),
    ("human verification gate", re.compile(r"verify you are human|i'm not a robot|recaptcha", re.IGNORECASE)),
    ("sign-in gate", re.compile(r"sign in to continue|sign in to google maps", re.IGNORECASE)),
    ("Google Maps limited view", re.compile(r"you.?re seeing a limited view of google maps", re.IGNORECASE)),
)


def _strip_url_query(url: str | None) -> str:
    """Return URL without query string or fragment so sensitive params are never echoed."""
    if not url:
        return ""
    parts = urlsplit(url)
    if parts.scheme and parts.netloc:
        return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))
    return parts.path


class SourceBlockedError(RuntimeError):
    """Raised when a remote source presents a block, rate limit, login, or CAPTCHA gate.

    Callers MUST stop politely and never attempt to bypass the restriction.
    """

    def __init__(self, reason: str, status_code: int | None = None, url: str | None = None) -> None:
        self.reason = reason
        self.status_code = status_code
        self.url = url
        super().__init__(reason)


def detect_block_signal(*, final_url: str = "", body_text: str = "", status_code: int | None = None) -> str | None:
    """Return a verbatim block reason string if a source gate is detected, else None."""
    combined_url = final_url or ""
    safe_url = _strip_url_query(combined_url)
    if status_code in _BLOCKED_STATUS_CODES:
        return f"HTTP {status_code} access/rate-limit restriction from {safe_url or 'source'}"
    host = (urlsplit(combined_url).hostname or "").lower()
    if host in _BLOCKED_REDIRECT_HOSTS or any(host.endswith(f".{h}") for h in _BLOCKED_REDIRECT_HOSTS):
        return f"Blocked by sign-in/consent redirect at URL: {safe_url}"
    for label, pattern in _BLOCK_SIGNATURES:
        if pattern.search(combined_url):
            return f"Blocked by {label} at URL: {safe_url}"
    sample = html.unescape((body_text or "")[:_MAX_BODY_SCAN_CHARS])
    for label, pattern in _BLOCK_SIGNATURES:
        m = pattern.search(sample)
        if m:
            return f"Blocked by {label}: '{m.group(0)}'"
    return None


def parse_preview_place_rpc(raw_text: str) -> dict[str, Any]:
    """Parse Google Maps `/maps/preview/place` XSSI-prefixed JSON into clean place metadata.

    Only reads public venue fields observed in live capture (`place[4][7]`, `place[11]`,
    `place[13]`, `place[39]`, `place[78]`). Never extracts reviewer PII.
    """
    stripped = raw_text.lstrip(")]}'\n\r\t ")
    data = json.loads(stripped)
    place = data[6] if isinstance(data, list) and len(data) > 6 and isinstance(data[6], list) else None
    if place is None:
        raise ValueError("Unexpected /maps/preview/place payload structure (missing data[6])")

    overall_rating: float | None = None
    if len(place) > 4 and isinstance(place[4], list) and len(place[4]) > 7:
        if isinstance(place[4][7], (int, float)):
            overall_rating = float(place[4][7])

    categories: list[str] = []
    if len(place) > 13 and isinstance(place[13], list):
        categories = [str(c).strip() for c in place[13] if isinstance(c, str) and c.strip()]

    return {
        "business_name": place[11] if len(place) > 11 and isinstance(place[11], str) else None,
        "raw_category": categories[0] if categories else None,
        "raw_secondary_categories": categories[1:] if len(categories) > 1 else [],
        "address": place[39] if len(place) > 39 and isinstance(place[39], str) else None,
        "place_id": place[78] if len(place) > 78 and isinstance(place[78], str) else None,
        "overall_rating": overall_rating,
    }


def load_snapshot_reviews(snapshot_path: Path, *, max_reviews: int = 20) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Load a PII-stripped raw snapshot JSON file captured outside Git."""
    if isinstance(max_reviews, bool) or not isinstance(max_reviews, int) or max_reviews < 1:
        raise ValueError("max_reviews must be an integer >= 1")
    payload = json.loads(snapshot_path.read_text(encoding="utf-8"))
    place = strip_author_pii_fields(dict(payload.get("place") or {}))
    if payload.get("captured_at_utc") and "fetched_at" not in place:
        place["fetched_at"] = payload["captured_at_utc"]
    reviews_raw = payload.get("reviews") or []
    cleaned_reviews = [strip_author_pii_fields(dict(r)) for r in reviews_raw[:max_reviews]]
    return place, cleaned_reviews


def fetch_public_place_page(url: str, *, timeout_seconds: float = 20.0, client: httpx.Client | None = None) -> str:
    """Perform a single polite GET check against a public venue URL with strict block detection.

    No stealth plugins, no fingerprint spoofing, and no CAPTCHA/anti-bot bypass.
    """
    owns_client = client is None
    http = client or httpx.Client(timeout=timeout_seconds, follow_redirects=True)
    try:
        resp = http.get(url)
    except httpx.HTTPError as exc:
        raise SourceBlockedError(f"Network error contacting source: {exc}", url=_strip_url_query(url)) from exc
    finally:
        if owns_client:
            http.close()

    reason = detect_block_signal(
        final_url=str(resp.url),
        body_text=resp.text,
        status_code=resp.status_code,
    )
    if reason:
        raise SourceBlockedError(reason, status_code=resp.status_code, url=_strip_url_query(str(resp.url)))
    return resp.text
