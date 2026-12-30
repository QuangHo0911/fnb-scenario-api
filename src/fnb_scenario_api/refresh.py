from __future__ import annotations

import csv
import json
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

from .adapters.google_maps import GoogleMapsReviewAdapter, canonicalize_google_maps_url
from .connectors.google_maps_client import (
    SourceBlockedError,
    fetch_public_place_page,
    load_snapshot_reviews,
)


@dataclass
class TrackedBusiness:
    business_id: str
    business_url: str | None
    business_name: str
    location: str
    raw_category: str
    place_id: str | None = None
    district: str | None = None
    address: str | None = None
    raw_secondary_categories: list[str] = field(default_factory=list)


@dataclass
class RefreshBusinessResult:
    business_id: str
    business_name: str
    status: str  # ok | dry_run | skipped_no_snapshot | blocked | error
    fetched: int = 0
    new_accepted: int = 0
    rejected: int = 0
    quarantined: int = 0
    duplicates: int = 0
    detail: str = ""


@dataclass
class RefreshSummary:
    dry_run: bool
    total_businesses: int
    halted_due_to_block: bool = False
    results: list[RefreshBusinessResult] = field(default_factory=list)

    @property
    def totals(self) -> dict[str, int]:
        return {
            "fetched": sum(r.fetched for r in self.results),
            "new_accepted": sum(r.new_accepted for r in self.results),
            "rejected": sum(r.rejected for r in self.results),
            "quarantined": sum(r.quarantined for r in self.results),
            "duplicates": sum(r.duplicates for r in self.results),
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "dry_run": self.dry_run,
            "total_businesses": self.total_businesses,
            "halted_due_to_block": self.halted_due_to_block,
            "totals": self.totals,
            "results": [asdict(r) for r in self.results],
        }


_SKIP_SNAPSHOT_NAMES: frozenset[str] = frozenset({"rpc_index.json", "manifest.json"})


def _parse_secondary_categories(value: Any) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, (list, tuple)):
        raise ValueError("raw_secondary_categories must be a list or tuple of strings")
    return [str(s).strip() for s in value if str(s).strip()]


def _parse_iso_ts(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


def load_businesses_from_file(path: Path) -> list[TrackedBusiness]:
    """Load deduplicated business list from JSON array/object (`{"businesses": [...]}`) or CSV file."""
    suffix = path.suffix.lower()
    seen_ids: set[str] = set()
    if suffix == ".csv":
        businesses: list[TrackedBusiness] = []
        with path.open("r", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                bid = (row.get("business_id") or row.get("place_id") or "").strip()
                if not bid or bid in seen_ids:
                    continue
                seen_ids.add(bid)
                sec = [s.strip() for s in (row.get("raw_secondary_categories") or "").split("|") if s.strip()]
                businesses.append(
                    TrackedBusiness(
                        business_id=bid,
                        business_url=canonicalize_google_maps_url(row.get("business_url")),
                        business_name=(row.get("business_name") or "").strip(),
                        location=(row.get("location") or "").strip().upper(),
                        raw_category=(row.get("raw_category") or "").strip(),
                        place_id=(row.get("place_id") or "").strip() or None,
                        district=(row.get("district") or "").strip() or None,
                        address=(row.get("address") or "").strip() or None,
                        raw_secondary_categories=sec,
                    )
                )
        return businesses

    data = json.loads(path.read_text(encoding="utf-8"))
    items = data.get("businesses", []) if isinstance(data, dict) else data
    if not isinstance(items, list):
        raise ValueError("JSON businesses file must be a list or {'businesses': [...]}")
    out: list[TrackedBusiness] = []
    for row in items:
        bid = str(row.get("business_id") or row.get("place_id") or "").strip()
        if not bid or bid in seen_ids:
            continue
        seen_ids.add(bid)
        out.append(
            TrackedBusiness(
                business_id=bid,
                business_url=canonicalize_google_maps_url(row.get("business_url")),
                business_name=str(row.get("business_name") or "").strip(),
                location=str(row.get("location") or "").strip().upper(),
                raw_category=str(row.get("raw_category") or "").strip(),
                place_id=str(row["place_id"]).strip() if row.get("place_id") else None,
                district=str(row["district"]).strip() if row.get("district") else None,
                address=str(row["address"]).strip() if row.get("address") else None,
                raw_secondary_categories=_parse_secondary_categories(row.get("raw_secondary_categories")),
            )
        )
    return out


def fetch_businesses_from_api(
    api_client: httpx.Client,
    *,
    page_size: int = 200,
    max_pages: int = 500,
) -> list[TrackedBusiness]:
    """Read distinct tracked businesses (`business_id`, `business_url`) from GET /v1/raw-reviews.

    Also reads GET /v1/scenarios (read-only) to merge any curated `source.business_url` override
    onto matching `business_id` entries. Never mutates or deletes any `scenarios` or `raw_reviews`.
    """
    if isinstance(page_size, bool) or not isinstance(page_size, int) or not (1 <= page_size <= 200):
        raise ValueError("page_size must be an integer between 1 and 200")
    if isinstance(max_pages, bool) or not isinstance(max_pages, int) or max_pages < 1:
        raise ValueError("max_pages must be an integer >= 1")

    seen: dict[str, TrackedBusiness] = {}
    offset = 0
    for _ in range(max_pages):
        resp = api_client.get("/v1/raw-reviews", params={"limit": page_size, "offset": offset})
        resp.raise_for_status()
        batch = resp.json()
        if not batch:
            break
        for row in batch:
            bid = (row.get("business_id") or row.get("place_id") or "").strip()
            if not bid:
                continue
            existing = seen.get(bid)
            if existing is None:
                seen[bid] = TrackedBusiness(
                    business_id=bid,
                    business_url=canonicalize_google_maps_url(row.get("business_url")),
                    business_name=row.get("business_name") or "",
                    location=row.get("location") or "",
                    raw_category=row.get("raw_category") or "",
                    place_id=row.get("place_id"),
                    district=row.get("district"),
                    address=row.get("address"),
                    raw_secondary_categories=list(row.get("raw_secondary_categories") or []),
                )
            elif not existing.business_url and row.get("business_url"):
                existing.business_url = canonicalize_google_maps_url(row.get("business_url"))
        if len(batch) < page_size:
            break
        offset += page_size
    else:
        raise RuntimeError(f"Pagination exceeded max_pages={max_pages} on /v1/raw-reviews")

    if seen:
        override_ts: dict[str, datetime | None] = {}
        offset = 0
        for _ in range(max_pages):
            resp = api_client.get("/v1/scenarios", params={"limit": page_size, "offset": offset})
            resp.raise_for_status()
            batch = resp.json()
            if not batch:
                break
            for row in batch:
                source = row.get("source")
                if not isinstance(source, dict):
                    continue
                bid = (source.get("business_id") or source.get("place_id") or "").strip()
                if not bid or bid not in seen:
                    continue
                raw_url = source.get("business_url")
                if not raw_url:
                    continue
                cleaned_url = canonicalize_google_maps_url(raw_url)
                if not cleaned_url:
                    continue
                ts = _parse_iso_ts(row.get("updated_at") or row.get("created_at"))
                if bid not in override_ts:
                    seen[bid].business_url = cleaned_url
                    override_ts[bid] = ts
                else:
                    prev_ts = override_ts[bid]
                    if ts is not None and (prev_ts is None or ts > prev_ts):
                        seen[bid].business_url = cleaned_url
                        override_ts[bid] = ts
            if len(batch) < page_size:
                break
            offset += page_size
        else:
            raise RuntimeError(f"Pagination exceeded max_pages={max_pages} on /v1/scenarios")

    return list(seen.values())


ReviewFetcher = Callable[[TrackedBusiness, int], tuple[dict[str, Any], list[dict[str, Any]]]]


def make_snapshot_fetcher(source_dir: Path) -> ReviewFetcher:
    """Create a fetcher reading `<business_id>.json`, `<business_id>_reviews_raw.json`,
    or any `*.json` snapshot in `source_dir` whose `place.business_id` / `place.place_id` matches.
    """

    def _fetch(biz: TrackedBusiness, max_reviews: int) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        candidates = [
            source_dir / f"{biz.business_id}.json",
            source_dir / f"{biz.business_id}_reviews_raw.json",
        ]
        for path in candidates:
            if path.exists():
                return load_snapshot_reviews(path, max_reviews=max_reviews)
        checked = set(candidates)
        for path in sorted(source_dir.glob("*.json")):
            if path in checked or path.name in _SKIP_SNAPSHOT_NAMES or path.name.endswith("_ingest_report.json"):
                continue
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError, UnicodeDecodeError):
                continue
            if not isinstance(payload, dict):
                continue
            place = payload.get("place")
            if not isinstance(place, dict):
                continue
            place_bid = str(place.get("business_id") or "").strip()
            place_pid = str(place.get("place_id") or "").strip()
            if biz.business_id and biz.business_id in (place_bid, place_pid):
                return load_snapshot_reviews(path, max_reviews=max_reviews)
        raise FileNotFoundError(f"No snapshot file found for business_id='{biz.business_id}' in {source_dir}")

    return _fetch


def make_live_probe_fetcher(*, timeout_seconds: float = 20.0) -> ReviewFetcher:
    """Conservative live fetcher: checks public URL for blocks/CAPTCHA and refuses to bypass.

    Google Maps UI renders reviews dynamically (requiring browser capture or authorized API).
    This live fetcher fails closed with SourceBlockedError whenever a block/limited view is seen.
    """

    def _fetch(biz: TrackedBusiness, _max_reviews: int) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        if not biz.business_url:
            raise SourceBlockedError(f"Missing business_url for business_id='{biz.business_id}'")
        fetch_public_place_page(biz.business_url, timeout_seconds=timeout_seconds)
        raise SourceBlockedError(
            "Live HTTP GET returned HTML shell without structured review payload; "
            "provide captured snapshots via --source-dir or authorized API feed (no anti-bot bypass).",
            url=biz.business_url,
        )

    return _fetch


MAX_INGEST_BATCH_SIZE = 500


def run_refresh(
    *,
    api_client: httpx.Client,
    businesses: list[TrackedBusiness],
    fetcher: ReviewFetcher,
    max_reviews: int = 20,
    batch_size: int = MAX_INGEST_BATCH_SIZE,
    rate_limit_seconds: float = 2.0,
    dry_run: bool = False,
    min_score: int = 50,
    max_age_days: int | None = 730,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> RefreshSummary:
    """Refresh new reviews for each tracked business via POST /v1/ingest/reviews only.

    - Automatically chunks payloads larger than `batch_size` (capped at `MAX_INGEST_BATCH_SIZE = 500`).
    - Relies strictly on server-side `dedupe_key` to avoid duplicating existing reviews.
    - Never updates or deletes `scenarios`.
    - Halts immediately upon `SourceBlockedError` (CAPTCHA, 403/429, network failure, limited view).
    """
    if isinstance(max_reviews, bool) or not isinstance(max_reviews, int) or max_reviews < 1:
        raise ValueError("max_reviews must be an integer >= 1")
    if (
        isinstance(batch_size, bool)
        or not isinstance(batch_size, int)
        or not (1 <= batch_size <= MAX_INGEST_BATCH_SIZE)
    ):
        raise ValueError(f"batch_size must be an integer between 1 and {MAX_INGEST_BATCH_SIZE}")

    summary = RefreshSummary(dry_run=dry_run, total_businesses=len(businesses))

    for idx, biz in enumerate(businesses):
        if idx > 0 and rate_limit_seconds > 0:
            sleep_fn(rate_limit_seconds)

        try:
            place_meta, raw_reviews = fetcher(biz, max_reviews)
            defaults = {
                "business_name": place_meta.get("business_name") or biz.business_name,
                "place_id": place_meta.get("place_id") or biz.place_id,
                "source_place_id": place_meta.get("source_place_id"),
                "business_id": place_meta.get("business_id") or biz.business_id,
                "business_url": place_meta.get("business_url")
                or place_meta.get("business_url_raw")
                or biz.business_url,
                "location": place_meta.get("location") or biz.location,
                "district": place_meta.get("district") or biz.district,
                "address": place_meta.get("address") or biz.address,
                "raw_category": place_meta.get("raw_category") or biz.raw_category,
                "raw_secondary_categories": place_meta.get("raw_secondary_categories")
                if place_meta.get("raw_secondary_categories") is not None
                else biz.raw_secondary_categories,
                "fetched_at": place_meta.get("fetched_at"),
            }
            adapter = GoogleMapsReviewAdapter(place_defaults=defaults)
            items_payload = [
                adapter.to_ingest_item(rec).model_dump(mode="json")
                for rec in raw_reviews[:max_reviews]
            ]
        except SourceBlockedError as exc:
            summary.halted_due_to_block = True
            summary.results.append(
                RefreshBusinessResult(
                    business_id=biz.business_id,
                    business_name=biz.business_name,
                    status="blocked",
                    detail=exc.reason,
                )
            )
            break
        except FileNotFoundError as exc:
            summary.results.append(
                RefreshBusinessResult(
                    business_id=biz.business_id,
                    business_name=biz.business_name,
                    status="skipped_no_snapshot",
                    detail=str(exc),
                )
            )
            continue
        except Exception as exc:
            summary.results.append(
                RefreshBusinessResult(
                    business_id=biz.business_id,
                    business_name=biz.business_name,
                    status="error",
                    detail=f"{type(exc).__name__}: {exc}",
                )
            )
            continue

        if dry_run:
            summary.results.append(
                RefreshBusinessResult(
                    business_id=biz.business_id,
                    business_name=defaults["business_name"],
                    status="dry_run",
                    fetched=len(items_payload),
                    detail="dry-run: skipped POST /v1/ingest/reviews",
                )
            )
            continue

        if not items_payload:
            summary.results.append(
                RefreshBusinessResult(
                    business_id=biz.business_id,
                    business_name=defaults["business_name"],
                    status="ok",
                    fetched=0,
                    detail="no reviews returned",
                )
            )
            continue

        chunks = [items_payload[i : i + batch_size] for i in range(0, len(items_payload), batch_size)]
        total_chunks = len(chunks)
        total_fetched = 0
        total_accepted = 0
        total_rejected = 0
        total_quarantined = 0
        total_duplicates = 0
        chunk_errors: list[str] = []
        halted = False

        for chunk_idx, chunk in enumerate(chunks, start=1):
            prefix = f"batch {chunk_idx}/{total_chunks}: " if total_chunks > 1 else ""
            payload: dict[str, Any] = {
                "items": chunk,
                "min_score": min_score,
                "max_age_days": max_age_days,
            }
            try:
                resp = api_client.post("/v1/ingest/reviews", json=payload)
            except httpx.HTTPError as exc:
                halted = True
                summary.halted_due_to_block = True
                detail = f"{prefix}API network error: {exc}"
                if total_chunks > 1 and total_fetched > 0:
                    detail += f" (ingested {total_fetched}/{len(items_payload)} items)"
                summary.results.append(
                    RefreshBusinessResult(
                        business_id=biz.business_id,
                        business_name=defaults["business_name"],
                        status="blocked",
                        fetched=total_fetched,
                        new_accepted=total_accepted,
                        rejected=total_rejected,
                        quarantined=total_quarantined,
                        duplicates=total_duplicates,
                        detail=detail,
                    )
                )
                break

            if resp.status_code in (403, 429):
                halted = True
                summary.halted_due_to_block = True
                detail = f"{prefix}API HTTP {resp.status_code}"
                if total_chunks > 1 and total_fetched > 0:
                    detail += f" (ingested {total_fetched}/{len(items_payload)} items)"
                summary.results.append(
                    RefreshBusinessResult(
                        business_id=biz.business_id,
                        business_name=defaults["business_name"],
                        status="blocked",
                        fetched=total_fetched,
                        new_accepted=total_accepted,
                        rejected=total_rejected,
                        quarantined=total_quarantined,
                        duplicates=total_duplicates,
                        detail=detail,
                    )
                )
                break
            if resp.status_code >= 400:
                chunk_errors.append(f"{prefix}API HTTP {resp.status_code}: {resp.text[:300]}")
                continue
            try:
                body = resp.json()
                c_total = int(body["total"])
                c_accepted = int(body["accepted"])
                c_rejected = int(body["rejected"])
                c_quarantined = int(body["quarantined"])
                c_duplicates = int(body["duplicates"])
            except (ValueError, KeyError, TypeError) as exc:
                chunk_errors.append(f"{prefix}API invalid JSON response: {exc}")
                continue

            total_fetched += c_total
            total_accepted += c_accepted
            total_rejected += c_rejected
            total_quarantined += c_quarantined
            total_duplicates += c_duplicates

        if halted:
            break

        if chunk_errors:
            detail = "; ".join(chunk_errors)
            if total_chunks > 1 and total_fetched > 0:
                detail += f" (ingested {total_fetched}/{len(items_payload)} items)"
            summary.results.append(
                RefreshBusinessResult(
                    business_id=biz.business_id,
                    business_name=defaults["business_name"],
                    status="error",
                    fetched=total_fetched,
                    new_accepted=total_accepted,
                    rejected=total_rejected,
                    quarantined=total_quarantined,
                    duplicates=total_duplicates,
                    detail=detail,
                )
            )
            continue

        summary.results.append(
            RefreshBusinessResult(
                business_id=biz.business_id,
                business_name=defaults["business_name"],
                status="ok",
                fetched=total_fetched,
                new_accepted=total_accepted,
                rejected=total_rejected,
                quarantined=total_quarantined,
                duplicates=total_duplicates,
                detail=f"batches={total_chunks}" if total_chunks > 1 else "",
            )
        )

    return summary


def format_summary_table(summary: RefreshSummary) -> str:
    header = (
        f"Refresh Summary (dry_run={summary.dry_run}, businesses={summary.total_businesses}, "
        f"halted_due_to_block={summary.halted_due_to_block})"
    )
    lines = [
        header,
        f"{'business_id':<28} {'status':<19} {'fetched':>7} {'new':>5} {'rej':>5} {'quar':>5} {'dup':>5}  detail",
        "-" * 100,
    ]
    for r in summary.results:
        lines.append(
            f"{r.business_id[:28]:<28} {r.status:<19} {r.fetched:>7} {r.new_accepted:>5} "
            f"{r.rejected:>5} {r.quarantined:>5} {r.duplicates:>5}  {r.detail}"
        )
    totals = summary.totals
    lines.append("-" * 100)
    lines.append(
        f"{'TOTAL':<28} {'':<19} {totals['fetched']:>7} {totals['new_accepted']:>5} "
        f"{totals['rejected']:>5} {totals['quarantined']:>5} {totals['duplicates']:>5}"
    )
    return "\n".join(lines)
