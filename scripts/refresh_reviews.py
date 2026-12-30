#!/usr/bin/env python3
"""CLI cập nhật review mới cho các quán đã lưu trong fnb-scenario-api.

Chạy bằng `uv run python scripts/refresh_reviews.py ...` (hoặc `.venv/bin/python`).

- Đọc danh sách (business_id, business_url) từ GET /v1/raw-reviews (kèm override `source.business_url` từ GET /v1/scenarios) hoặc --businesses-file (JSON/CSV).
- Chỉ nạp review mới qua POST /v1/ingest/reviews (chống trùng nhờ dedupe_key); không ghi đè/xóa scenarios.
- Hỗ trợ --dry-run, giới hạn tốc độ lịch sự (--rate-limit-seconds), dừng an toàn khi gặp lỗi mạng/CAPTCHA/anti-bot.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import httpx

from fnb_scenario_api.refresh import (
    MAX_INGEST_BATCH_SIZE,
    fetch_businesses_from_api,
    format_summary_table,
    load_businesses_from_file,
    make_live_probe_fetcher,
    make_snapshot_fetcher,
    run_refresh,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Refresh new F&B reviews into fnb-scenario-api.")
    parser.add_argument(
        "--api-base-url",
        default="http://127.0.0.1:8000",
        help="Base URL của fnb-scenario-api (mặc định: http://127.0.0.1:8000)",
    )
    parser.add_argument(
        "--businesses-file",
        type=Path,
        default=None,
        help="File JSON/CSV danh sách quán; bỏ trống thì đọc từ GET /v1/raw-reviews",
    )
    parser.add_argument(
        "--source-dir",
        type=Path,
        default=None,
        help=(
            "Thư mục chứa snapshot JSON đã bỏ PII (<business_id>.json, <business_id>_reviews_raw.json, "
            "hoặc *.json khớp place.business_id / place.place_id). "
            "Bỏ trống dùng chế độ live probe fail-closed."
        ),
    )
    parser.add_argument("--max-reviews", type=int, default=20, help="Số review tối đa mỗi quán (>= 1)")
    parser.add_argument(
        "--batch-size",
        type=int,
        default=MAX_INGEST_BATCH_SIZE,
        help=f"Số review tối đa mỗi lần gọi POST /v1/ingest/reviews (1–{MAX_INGEST_BATCH_SIZE})",
    )
    parser.add_argument(
        "--rate-limit-seconds",
        type=float,
        default=2.0,
        help="Thời gian nghỉ tối thiểu giữa 2 quán (giây)",
    )
    parser.add_argument("--timeout-seconds", type=float, default=20.0, help="HTTP timeout (giây)")
    parser.add_argument("--min-score", type=int, default=50, help="Ngưỡng chất lượng CX tối thiểu (0–100)")
    parser.add_argument(
        "--max-age-days",
        type=int,
        default=730,
        help="Tuổi tối đa review (ngày); đặt 0 để tắt kiểm tra tuổi",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Chỉ đọc và chuẩn hóa payload, không gọi POST /v1/ingest/reviews",
    )
    parser.add_argument("--report-out", type=Path, default=None, help="Đường dẫn xuất báo cáo JSON")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.max_reviews < 1:
        parser.error("--max-reviews must be >= 1")
    if not (1 <= args.batch_size <= MAX_INGEST_BATCH_SIZE):
        parser.error(f"--batch-size must be between 1 and {MAX_INGEST_BATCH_SIZE}")
    max_age_days = None if args.max_age_days <= 0 else args.max_age_days

    with httpx.Client(base_url=args.api_base_url, timeout=args.timeout_seconds) as client:
        if args.businesses_file is not None:
            businesses = load_businesses_from_file(args.businesses_file)
        else:
            businesses = fetch_businesses_from_api(client)

        fetcher = (
            make_snapshot_fetcher(args.source_dir)
            if args.source_dir is not None
            else make_live_probe_fetcher(timeout_seconds=args.timeout_seconds)
        )
        summary = run_refresh(
            api_client=client,
            businesses=businesses,
            fetcher=fetcher,
            max_reviews=args.max_reviews,
            batch_size=args.batch_size,
            rate_limit_seconds=args.rate_limit_seconds,
            dry_run=args.dry_run,
            min_score=args.min_score,
            max_age_days=max_age_days,
        )

    print(format_summary_table(summary))
    if args.report_out is not None:
        args.report_out.parent.mkdir(parents=True, exist_ok=True)
        args.report_out.write_text(
            json.dumps(summary.to_dict(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    if summary.halted_due_to_block:
        return 2
    if any(r.status == "error" for r in summary.results):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
