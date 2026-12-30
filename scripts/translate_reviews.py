#!/usr/bin/env python3
"""CLI dịch review ngoại ngữ (translation_status=pending) sang tiếng Việt (text_vi).

Hỗ trợ 4 chế độ (tuyệt đối không tự gọi API trả phí khi chưa chọn rõ):
- export : Xuất danh sách review chờ dịch ra file JSON mẫu (miễn phí).
- import : Đọc file JSON đã điền `text_vi` và gọi PATCH /v1/raw-reviews/{id}/translation.
- gemini : Dịch trung thực bằng Gemini API (đòi hỏi biến môi trường GEMINI_API_KEY).
- openai : Dịch trung thực bằng OpenAI API (đòi hỏi biến môi trường OPENAI_API_KEY).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import httpx

from fnb_scenario_api.translate import (
    TranslationProviderError,
    export_pending_to_file,
    format_translate_summary,
    import_translations_from_file,
    make_gemini_translator,
    make_openai_translator,
    run_auto_translate,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Translate pending F&B reviews to Vietnamese.")
    parser.add_argument(
        "--mode",
        choices=("export", "import", "gemini", "openai"),
        default="export",
        help="Chế độ hoạt động (mặc định: export)",
    )
    parser.add_argument(
        "--api-base-url",
        default="http://127.0.0.1:8000",
        help="Base URL của fnb-scenario-api",
    )
    parser.add_argument(
        "--file",
        type=Path,
        default=None,
        help="Đường dẫn file JSON cho chế độ export/import",
    )
    parser.add_argument(
        "--filter-status",
        choices=("accepted", "rejected", "quarantined"),
        default=None,
        help="Lọc theo filter_status (vd: quarantined để ưu tiên review chờ dịch)",
    )
    parser.add_argument("--language", default=None, help="Lọc mã ngôn ngữ gốc (ko, zh, de, en, ...)")
    parser.add_argument("--business-id", default=None, help="Lọc theo business_id")
    parser.add_argument("--limit", type=int, default=None, help="Số review tối đa xử lý")
    parser.add_argument("--model", default=None, help="Tên model (dùng với --mode gemini|openai)")
    parser.add_argument("--min-score", type=int, default=50, help="Ngưỡng điểm CX tối thiểu (0–100)")
    parser.add_argument(
        "--max-age-days",
        type=int,
        default=730,
        help="Tuổi tối đa review (ngày); đặt 0 để tắt kiểm tra tuổi",
    )
    parser.add_argument("--rate-limit-seconds", type=float, default=1.0, help="Nghỉ giữa các lượt gọi (giây)")
    parser.add_argument("--timeout-seconds", type=float, default=30.0, help="HTTP timeout (giây)")
    parser.add_argument("--dry-run", action="store_true", help="Chạy thử không gửi PATCH hay gọi LLM")
    parser.add_argument("--report-out", type=Path, default=None, help="Xuất báo cáo JSON")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be >= 1")
    if args.rate_limit_seconds < 0:
        parser.error("--rate-limit-seconds must be >= 0")
    if args.mode in ("export", "import") and args.file is None:
        parser.error(f"--file is required for --mode {args.mode}")

    max_age_days = None if args.max_age_days <= 0 else args.max_age_days

    with httpx.Client(base_url=args.api_base_url, timeout=args.timeout_seconds) as client:
        if args.mode == "export":
            count = export_pending_to_file(
                client,
                args.file,
                filter_status=args.filter_status,
                language=args.language,
                business_id=args.business_id,
                limit=args.limit,
            )
            print(f"Exported {count} pending review(s) to {args.file}")
            return 0

        if args.mode == "import":
            summary = import_translations_from_file(
                client,
                args.file,
                min_score=args.min_score,
                max_age_days=max_age_days,
                rate_limit_seconds=args.rate_limit_seconds,
                dry_run=args.dry_run,
            )
        else:
            try:
                if args.mode == "gemini":
                    translator = make_gemini_translator(
                        model=args.model or "gemini-2.5-flash",
                        timeout_seconds=args.timeout_seconds,
                    )
                else:
                    translator = make_openai_translator(
                        model=args.model or "gpt-4o-mini",
                        timeout_seconds=args.timeout_seconds,
                    )
            except TranslationProviderError as exc:
                print(f"BLOCKED: {exc}")
                return 2
            summary = run_auto_translate(
                client,
                mode=args.mode,
                translator=translator,
                filter_status=args.filter_status,
                language=args.language,
                business_id=args.business_id,
                limit=args.limit,
                min_score=args.min_score,
                max_age_days=max_age_days,
                rate_limit_seconds=args.rate_limit_seconds,
                dry_run=args.dry_run,
            )

    print(format_translate_summary(summary))
    if args.report_out is not None:
        args.report_out.parent.mkdir(parents=True, exist_ok=True)
        args.report_out.write_text(
            json.dumps(summary.to_dict(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    if summary.halted_due_to_block:
        return 2
    if summary.totals["errors"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
