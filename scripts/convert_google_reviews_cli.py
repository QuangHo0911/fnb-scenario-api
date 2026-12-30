#!/usr/bin/env python3
"""Chuyển đổi file JSON schema v2 của `google-reviews-cli` sang snapshot sạch PII cho `fnb-scenario-api`.

Chạy bằng `uv run python scripts/convert_google_reviews_cli.py ...`

- Loại bỏ toàn bộ thông tin định danh người viết (`author`, `profile_url`, `profile_picture`, `author_review_count`).
- Giữ cờ boolean `is_local_guide` (theo thiết kế không định danh cá nhân).
- Băm SHA-256 `review_id` thành `review_external_id` (`gmr_<32 hex>`) để chống trùng ổn định.
- Ánh xạ `place_id` hex (`ftid`) sang `source_place_id` để không ghi đè `business_id` chuẩn `ChIJ...`.
- Bỏ qua review không có nội dung chữ (`--skip-empty-text` bật mặc định).
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fnb_scenario_api.adapters.google_maps import (
    FORBIDDEN_AUTHOR_PII_KEYS,
    GoogleMapsReviewAdapter,
    _normalize_key,
)

_PLACE_LEVEL_KEYS: frozenset[str] = frozenset(
    {
        "platform",
        "place_id",
        "business_id",
        "business_url",
        "business_name",
        "location",
        "district",
        "address",
        "raw_category",
        "raw_secondary_categories",
        "fetched_at",
    }
)


def _assert_no_forbidden_keys(obj: Any, path: str = "$") -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str) and _normalize_key(k) in FORBIDDEN_AUTHOR_PII_KEYS:
                raise RuntimeError(f"Forbidden author PII key leaked at {path}.{k}")
            _assert_no_forbidden_keys(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            _assert_no_forbidden_keys(item, f"{path}[{idx}]")


def convert_v2_reviews(
    input_path: Path,
    place_meta: dict[str, Any],
    *,
    skip_empty_text: bool = True,
    captured_at_utc: str | None = None,
) -> dict[str, Any]:
    raw_records = json.loads(input_path.read_text(encoding="utf-8"))
    if isinstance(raw_records, dict) and isinstance(raw_records.get("reviews"), list):
        raw_records = raw_records["reviews"]
    if not isinstance(raw_records, list):
        raise ValueError("Input JSON must be a list of reviews (or dict with 'reviews' list)")

    captured = captured_at_utc or datetime.now(UTC).isoformat().replace("+00:00", "Z")
    adapter = GoogleMapsReviewAdapter(place_defaults={**place_meta, "fetched_at": captured})

    converted: list[dict[str, Any]] = []
    skipped_empty = 0
    for rec in raw_records:
        if not isinstance(rec, dict):
            continue
        item = adapter.to_ingest_item(rec)
        if skip_empty_text and not item.text_original.strip():
            skipped_empty += 1
            continue
        dumped = item.model_dump(mode="json")
        # Strip venue-level keys duplicated across every record (refresh_reviews.py re-applies `place`).
        review_out = {k: v for k, v in dumped.items() if k not in _PLACE_LEVEL_KEYS}
        if not review_out.get("source_place_id"):
            review_out.pop("source_place_id", None)
        converted.append(review_out)

    canonical_place = {
        "business_name": place_meta["business_name"],
        "place_id": place_meta.get("place_id") or place_meta.get("business_id"),
        "business_id": place_meta.get("business_id") or place_meta.get("place_id"),
        "source_place_id": place_meta.get("source_place_id"),
        "business_url": place_meta.get("business_url"),
        "location": place_meta["location"],
        "district": place_meta.get("district"),
        "address": place_meta.get("address"),
        "raw_category": place_meta["raw_category"],
        "raw_secondary_categories": place_meta.get("raw_secondary_categories") or [],
    }
    output = {
        "captured_at_utc": captured,
        "capture_method": "google_reviews_cli_schema_v2_converted",
        "pii_note": (
            "Author name, profile_url, profile_picture, and author_review_count stripped; "
            "review_id hashed with SHA-256 into review_external_id; "
            "boolean is_local_guide retained as explicitly approved."
        ),
        "place": canonical_place,
        "conversion_stats": {
            "total_input": len(raw_records),
            "written": len(converted),
            "skipped_empty_text": skipped_empty,
            "skip_empty_text": skip_empty_text,
        },
        "reviews": converted,
    }
    _assert_no_forbidden_keys(output)
    return output


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Convert google-reviews-cli v2 JSON into a PII-free snapshot for fnb-scenario-api."
    )
    parser.add_argument("--input", type=Path, required=True, help="Đường dẫn file *_reviews.json v2")
    parser.add_argument("--output", type=Path, required=True, help="Đường dẫn snapshot JSON xuất ra (ngoài Git)")
    parser.add_argument("--place-meta", type=Path, default=None, help="File JSON chứa metadata quán chuẩn")
    parser.add_argument("--business-name", default=None)
    parser.add_argument("--business-id", default=None)
    parser.add_argument("--place-id", default=None)
    parser.add_argument("--source-place-id", default=None)
    parser.add_argument("--business-url", default=None)
    parser.add_argument("--location", default=None, help="HCM | HAN | DAD")
    parser.add_argument("--district", default=None)
    parser.add_argument("--address", default=None)
    parser.add_argument("--raw-category", default=None)
    parser.add_argument("--raw-secondary-category", action="append", default=[])
    parser.add_argument("--captured-at-utc", default=None)
    parser.add_argument(
        "--include-empty-text",
        action="store_true",
        help="Giữ lại cả review không có nội dung chữ (mặc định sẽ bỏ qua)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    meta: dict[str, Any] = {}
    if args.place_meta is not None:
        meta = json.loads(args.place_meta.read_text(encoding="utf-8"))
        if not isinstance(meta, dict):
            parser.error("--place-meta must contain a JSON object")

    for cli_key, meta_key in (
        ("business_name", "business_name"),
        ("business_id", "business_id"),
        ("place_id", "place_id"),
        ("source_place_id", "source_place_id"),
        ("business_url", "business_url"),
        ("location", "location"),
        ("district", "district"),
        ("address", "address"),
        ("raw_category", "raw_category"),
    ):
        val = getattr(args, cli_key)
        if val is not None:
            meta[meta_key] = val
    if args.raw_secondary_category:
        meta["raw_secondary_categories"] = list(args.raw_secondary_category)

    for required in ("business_name", "location", "raw_category"):
        if not meta.get(required):
            parser.error(f"Missing required place metadata: {required}")

    output = convert_v2_reviews(
        args.input,
        meta,
        skip_empty_text=not args.include_empty_text,
        captured_at_utc=args.captured_at_utc,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(output, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    stats = output["conversion_stats"]
    print(
        json.dumps(
            {
                "output": str(args.output),
                "total_input": stats["total_input"],
                "written": stats["written"],
                "skipped_empty_text": stats["skipped_empty_text"],
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
