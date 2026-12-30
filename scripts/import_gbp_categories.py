#!/usr/bin/env python3
"""Bulk-import ~533 verified Google Business Profile (gcid:*) F&B categories.

Supports:
- `--db-url sqlite:///...` (runs in-process via FastAPI TestClient against a migrated DB)
- `--api-base-url http://127.0.0.1:8000` (calls POST /v1/categories/bulk-import on a running API)
- `--dry-run` (validates file and reports counts without writing)
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import httpx
from fastapi.testclient import TestClient

from fnb_scenario_api.config import Settings
from fnb_scenario_api.main import create_app

DEFAULT_DATASET = (
    Path(__file__).resolve().parents[1]
    / "src"
    / "fnb_scenario_api"
    / "db"
    / "data"
    / "gbp_fnb_categories.json"
)


def load_category_items(path: Path) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    items = data.get("items", []) if isinstance(data, dict) else data
    if not isinstance(items, list) or not items:
        raise ValueError(f"Category dataset '{path}' must contain a non-empty 'items' list")
    return items


def run_bulk_import(
    client: httpx.Client,
    items: list[dict[str, Any]],
    *,
    batch_size: int = 500,
    auto_create_aliases: bool = True,
) -> dict[str, int]:
    if not (1 <= batch_size <= 2000):
        raise ValueError("batch_size must be between 1 and 2000")
    totals = {
        "created": 0,
        "updated": 0,
        "aliases_created": 0,
        "aliases_skipped_conflict": 0,
        "total_received": 0,
    }
    for i in range(0, len(items), batch_size):
        chunk = items[i : i + batch_size]
        resp = client.post(
            "/v1/categories/bulk-import",
            json={"items": chunk, "auto_create_aliases": auto_create_aliases},
        )
        resp.raise_for_status()
        body = resp.json()
        for k in totals:
            totals[k] += int(body.get(k, 0))
    return totals


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Import verified GBP F&B gcid:* categories.")
    parser.add_argument("--file", type=Path, default=DEFAULT_DATASET, help="Path to GBP JSON dataset")
    parser.add_argument("--api-base-url", default="http://127.0.0.1:8000", help="Running API base URL")
    parser.add_argument(
        "--db-url",
        default=None,
        help="Optional SQLAlchemy DATABASE_URL to import in-process without starting uvicorn",
    )
    parser.add_argument("--batch-size", type=int, default=500, help="Items per bulk-import request (1..2000)")
    parser.add_argument("--no-auto-aliases", action="store_true", help="Disable auto alias creation")
    parser.add_argument("--dry-run", action="store_true", help="Print count only without writing")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    items = load_category_items(args.file)
    if args.dry_run:
        print(f"DRY-RUN: {len(items)} categories loaded from {args.file}")
        return 0

    auto_aliases = not args.no_auto_aliases
    if args.db_url:
        app = create_app(
            Settings(
                database_url=args.db_url,
                auto_create_schema=False,
                auto_seed_categories=True,
            )
        )
        with TestClient(app) as client:
            totals = run_bulk_import(
                client, items, batch_size=args.batch_size, auto_create_aliases=auto_aliases
            )
    else:
        with httpx.Client(base_url=args.api_base_url, timeout=60.0) as client:
            totals = run_bulk_import(
                client, items, batch_size=args.batch_size, auto_create_aliases=auto_aliases
            )

    print("IMPORT_RESULT:", json.dumps(totals, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
