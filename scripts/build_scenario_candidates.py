#!/usr/bin/env python3
"""Gom ứng viên Lớp 2 (CX scenarios) miễn phí, chỉ đọc từ Lớp 1 (`raw_reviews` accepted).

Chạy bằng `uv run python scripts/build_scenario_candidates.py ...`

- Không gọi LLM trả phí và KHÔNG tự ghi vào `POST /v1/scenarios`.
- Xuất bản nháp JSON (kèm skeleton payload `ScenarioCreate`) và Markdown dễ đọc để duyệt tay.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import httpx

from fnb_scenario_api.scenario_candidates import (
    cluster_scenario_candidates,
    render_candidates_markdown,
)


def fetch_accepted_reviews_from_api(
    api_client: httpx.Client,
    *,
    business_id: str | None = None,
    location: str | None = None,
    primary_category_code: str | None = None,
    published_from: str | None = None,
    published_to: str | None = None,
    min_quality_score: int | None = None,
    page_size: int = 200,
    max_pages: int = 500,
) -> list[dict[str, Any]]:
    collected: list[dict[str, Any]] = []
    offset = 0
    for _ in range(max_pages):
        params: dict[str, Any] = {
            "filter_status": "accepted",
            "limit": page_size,
            "offset": offset,
        }
        if business_id:
            params["business_id"] = business_id
        if location:
            params["location"] = location
        if primary_category_code:
            params["primary_category_code"] = primary_category_code
        if published_from:
            params["published_from"] = published_from
        if published_to:
            params["published_to"] = published_to
        if min_quality_score is not None:
            params["min_quality_score"] = min_quality_score
        resp = api_client.get("/v1/raw-reviews", params=params)
        resp.raise_for_status()
        batch = resp.json()
        if not batch:
            break
        collected.extend(batch)
        if len(batch) < page_size:
            break
        offset += page_size
    else:
        raise RuntimeError(f"Exceeded max_pages={max_pages} while fetching /v1/raw-reviews")
    return collected


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Group accepted Layer 1 reviews into draft Layer 2 scenario candidates (read-only)."
    )
    source = parser.add_mutually_exclusive_group()
    source.add_argument(
        "--api-base-url",
        default="http://127.0.0.1:8000",
        help="Base URL của fnb-scenario-api (mặc định: http://127.0.0.1:8000)",
    )
    source.add_argument(
        "--db-url",
        default=None,
        help="Đọc trực tiếp từ SQLite/Postgres DB URL qua TestClient nội bộ (vd: sqlite:///path.db)",
    )
    parser.add_argument("--business-id", default=None)
    parser.add_argument("--location", choices=("HCM", "HAN", "DAD"), default=None)
    parser.add_argument("--category-code", default=None)
    parser.add_argument("--published-from", default=None)
    parser.add_argument("--published-to", default=None)
    parser.add_argument("--min-quality-score", type=int, default=None)
    parser.add_argument("--min-group-size", type=int, default=2, help="Số review tối thiểu cho 1 cụm (>= 1)")
    parser.add_argument("--max-examples", type=int, default=8, help="Số trích dẫn mẫu tối đa mỗi cụm (>= 1)")
    parser.add_argument("--output-json", type=Path, required=True, help="Đường dẫn file JSON bản nháp")
    parser.add_argument("--output-md", type=Path, default=None, help="Đường dẫn file Markdown dễ đọc")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.min_group_size < 1:
        parser.error("--min-group-size must be >= 1")
    if args.max_examples < 1:
        parser.error("--max-examples must be >= 1")

    if args.db_url:
        from fastapi.testclient import TestClient

        from fnb_scenario_api.config import Settings
        from fnb_scenario_api.main import create_app

        app = create_app(
            Settings(
                database_url=args.db_url,
                auto_create_schema=False,
                auto_seed_categories=False,
            )
        )
        with TestClient(app) as client:
            reviews = fetch_accepted_reviews_from_api(
                client,
                business_id=args.business_id,
                location=args.location,
                primary_category_code=args.category_code,
                published_from=args.published_from,
                published_to=args.published_to,
                min_quality_score=args.min_quality_score,
            )
    else:
        with httpx.Client(base_url=args.api_base_url, timeout=30.0) as client:
            reviews = fetch_accepted_reviews_from_api(
                client,
                business_id=args.business_id,
                location=args.location,
                primary_category_code=args.category_code,
                published_from=args.published_from,
                published_to=args.published_to,
                min_quality_score=args.min_quality_score,
            )

    report = cluster_scenario_candidates(
        reviews,
        min_group_size=args.min_group_size,
        max_examples=args.max_examples,
    )
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    if args.output_md is not None:
        args.output_md.parent.mkdir(parents=True, exist_ok=True)
        args.output_md.write_text(render_candidates_markdown(report), encoding="utf-8")

    print(
        json.dumps(
            {
                "output_json": str(args.output_json),
                "output_md": str(args.output_md) if args.output_md else None,
                "total_input_reviews": report["total_input_reviews"],
                "total_candidates": report["total_candidates"],
                "clustered_reviews": report["clustered_reviews"],
                "skipped_small_reviews": report["skipped_small_reviews"],
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
