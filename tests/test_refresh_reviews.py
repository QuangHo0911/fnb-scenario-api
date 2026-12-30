import importlib.util
import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from fnb_scenario_api.config import Settings
from fnb_scenario_api.connectors.google_maps_client import SourceBlockedError
from fnb_scenario_api.main import create_app
from fnb_scenario_api.refresh import (
    MAX_INGEST_BATCH_SIZE,
    TrackedBusiness,
    fetch_businesses_from_api,
    format_summary_table,
    load_businesses_from_file,
    make_snapshot_fetcher,
    run_refresh,
)

REVIEW_EN_1 = (
    "I visited this cafe for good coffee and randomly found it upstairs. "
    "Staff greeted us warmly, seated us at a clean table, and brought over the menus quickly. "
    "Orders were fast and tasted good, fair price though it gets busier later."
)

REVIEW_EN_2_NEW = (
    "Returned for breakfast and pour over coffee on a weekday morning. "
    "The sourdough toast was fresh and crunchy while the espresso tasted balanced and smooth. "
    "Service was attentive and seating felt spacious, though prices are slightly high for lunch."
)


def _make_client(tmp_path: Path) -> TestClient:
    cfg = Settings(
        database_url=f"sqlite:///{tmp_path / 'refresh_test.db'}",
        auto_create_schema=True,
        auto_seed_categories=True,
    )
    return TestClient(create_app(cfg))


def _write_snapshot(folder: Path, biz_id: str, reviews: list[dict], raw_cat: str = "Cafe") -> None:
    folder.mkdir(parents=True, exist_ok=True)
    payload = {
        "captured_at_utc": "2026-12-30T00:00:00Z",
        "place": {
            "business_name": "Mock Cafe HCM",
            "place_id": biz_id,
            "business_id": biz_id,
            "business_url_raw": "https://www.google.com/maps/place/Mock+Cafe/?utm_source=share",
            "location": "HCM",
            "district": "Quận 1",
            "raw_category": raw_cat,
            "raw_secondary_categories": ["Coffee shop"],
        },
        "reviews": reviews,
    }
    (folder / f"{biz_id}.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def test_refresh_dry_run_new_only_dedupe_and_preserves_scenarios(tmp_path: Path):
    snap_dir = tmp_path / "snaps"
    _write_snapshot(
        snap_dir,
        "ChIJ_mock_1",
        [
            {"rating": 5, "text_original": REVIEW_EN_1, "author_name": "Drop Me"},
            {"rating": 4, "text_original": ""},
        ],
    )
    with _make_client(tmp_path) as client:
        # Seed initial review & manually curated scenario
        init = client.post(
            "/v1/ingest/reviews",
            json={
                "items": [
                    {
                        "place_id": "ChIJ_mock_1",
                        "business_id": "ChIJ_mock_1",
                        "business_url": "https://www.google.com/maps/place/Mock+Cafe/",
                        "business_name": "Mock Cafe HCM",
                        "location": "HCM",
                        "raw_category": "Cafe",
                        "text_original": REVIEW_EN_1,
                        "rating": 5,
                    }
                ]
            },
        )
        assert init.status_code == 200
        rev_id = init.json()["outcomes"][0]["raw_review_id"]

        scn_resp = client.post(
            "/v1/scenarios",
            json={
                "scenario_title": "Kịch bản duyệt tay không được ghi đè",
                "business_name": "Mock Cafe HCM",
                "primary_category_code": "gcid:cafe",
                "location": "HCM",
                "scenario_description": (
                    "Kịch bản do người duyệt viết tay dựa trên trải nghiệm quán cà phê tầng trên. "
                    "Nhân viên chào đón niềm nở, lên món nhanh và mức giá hợp lý."
                ),
                "sentiment": "positive",
                "raw_review_ids": [rev_id],
            },
        )
        assert scn_resp.status_code == 201
        scn_id = scn_resp.json()["id"]

        # Read business list straight from API
        businesses = fetch_businesses_from_api(client)
        assert len(businesses) == 1
        assert businesses[0].business_id == "ChIJ_mock_1"

        # 1. Dry-run skips POST /v1/ingest/reviews
        dry = run_refresh(
            api_client=client,
            businesses=businesses,
            fetcher=make_snapshot_fetcher(snap_dir),
            rate_limit_seconds=0,
            dry_run=True,
        )
        assert dry.dry_run is True
        assert dry.totals["fetched"] == 2
        assert dry.totals["new_accepted"] == 0
        assert len(client.get("/v1/raw-reviews").json()) == 1

        # 2. Add 1 brand-new review and run refresh -> only 1 new accepted, 1 dup, 1 empty rejected
        _write_snapshot(
            snap_dir,
            "ChIJ_mock_1",
            [
                {"rating": 5, "text_original": REVIEW_EN_1, "author_name": "Drop Me"},
                {"rating": 4, "text_original": ""},
                {"rating": 5, "text_original": REVIEW_EN_2_NEW, "profile_url": "https://evil.test/u"},
            ],
        )
        sleeps: list[float] = []
        s1 = run_refresh(
            api_client=client,
            businesses=businesses,
            fetcher=make_snapshot_fetcher(snap_dir),
            rate_limit_seconds=1.5,
            sleep_fn=sleeps.append,
        )
        assert s1.halted_due_to_block is False
        assert s1.totals == {
            "fetched": 3,
            "new_accepted": 1,
            "rejected": 1,
            "quarantined": 0,
            "duplicates": 1,
        }
        assert sleeps == []  # Only 1 business -> no inter-business sleep

        # 3. Run refresh a second time -> 0 new, all 3 duplicate
        s2 = run_refresh(
            api_client=client,
            businesses=businesses,
            fetcher=make_snapshot_fetcher(snap_dir),
            rate_limit_seconds=0,
        )
        assert s2.totals["new_accepted"] == 0
        assert s2.totals["duplicates"] == 3

        # 4. Manually curated scenario stays completely untouched
        scn_after = client.get(f"/v1/scenarios/{scn_id}").json()
        assert scn_after["scenario_title"] == "Kịch bản duyệt tay không được ghi đè"
        assert scn_after["source"]["review_count_used"] == 1

        table = format_summary_table(s1)
        assert "ChIJ_mock_1" in table
        assert "TOTAL" in table


def test_refresh_halts_safely_on_block_and_respects_rate_limit(tmp_path: Path):
    biz_file = tmp_path / "businesses.json"
    biz_file.write_text(
        json.dumps(
            [
                {
                    "business_id": "ChIJ_ok",
                    "business_url": "https://www.google.com/maps/place/A",
                    "business_name": "Cafe A",
                    "location": "HCM",
                    "raw_category": "Cafe",
                },
                {
                    "business_id": "ChIJ_blocked",
                    "business_url": "https://www.google.com/maps/place/B",
                    "business_name": "Cafe B",
                    "location": "HAN",
                    "raw_category": "Cafe",
                },
                {
                    "business_id": "ChIJ_never_called",
                    "business_url": "https://www.google.com/maps/place/C",
                    "business_name": "Cafe C",
                    "location": "DAD",
                    "raw_category": "Cafe",
                },
            ]
        ),
        encoding="utf-8",
    )
    businesses = load_businesses_from_file(biz_file)
    assert [b.business_id for b in businesses] == ["ChIJ_ok", "ChIJ_blocked", "ChIJ_never_called"]

    calls: list[str] = []
    sleeps: list[float] = []

    def fake_fetcher(biz, _max_reviews):
        calls.append(biz.business_id)
        if biz.business_id == "ChIJ_blocked":
            raise SourceBlockedError("Blocked by CAPTCHA/sorry redirect", status_code=429)
        return (
            {
                "business_name": biz.business_name,
                "place_id": biz.business_id,
                "location": biz.location,
                "raw_category": biz.raw_category,
            },
            [{"rating": 5, "text_original": REVIEW_EN_1}],
        )

    with _make_client(tmp_path) as client:
        summary = run_refresh(
            api_client=client,
            businesses=businesses,
            fetcher=fake_fetcher,
            rate_limit_seconds=2.5,
            sleep_fn=sleeps.append,
        )
        assert summary.halted_due_to_block is True
        assert calls == ["ChIJ_ok", "ChIJ_blocked"]
        assert sleeps == [2.5]
        assert summary.results[0].status == "ok"
        assert summary.results[1].status == "blocked"
        assert "CAPTCHA" in summary.results[1].detail


def test_load_businesses_csv(tmp_path: Path):
    csv_file = tmp_path / "businesses.csv"
    csv_file.write_text(
        "business_id,business_url,business_name,location,raw_category,raw_secondary_categories\n"
        "ChIJ_csv_1,https://www.google.com/maps/place/Csv/?utm_source=x,CSV Cafe,dad,Cafe,Coffee shop|Bakery\n",
        encoding="utf-8",
    )
    items = load_businesses_from_file(csv_file)
    assert len(items) == 1
    assert items[0].location == "DAD"
    assert items[0].business_url == "https://www.google.com/maps/place/Csv/"
    assert items[0].raw_secondary_categories == ["Coffee shop", "Bakery"]


def _load_cli_module():
    script_path = Path(__file__).resolve().parents[1] / "scripts" / "refresh_reviews.py"
    spec = importlib.util.spec_from_file_location("refresh_reviews_cli", script_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_make_snapshot_fetcher_discovers_by_place_metadata_and_skips_reports(tmp_path: Path):
    # Noise files that must be skipped
    (tmp_path / "rpc_index.json").write_text("[]", encoding="utf-8")
    (tmp_path / "manifest.json").write_text('{"place": {"business_id": "ChIJ_meta_1"}}', encoding="utf-8")
    (tmp_path / "any_ingest_report.json").write_text(
        json.dumps({"place": {"business_id": "ChIJ_meta_1"}, "reviews": [{"rating": 1}]}),
        encoding="utf-8",
    )
    (tmp_path / "corrupt.json").write_text("{not-json", encoding="utf-8")

    # Non-matching snapshot + matching snapshot named by human slug
    (tmp_path / "other_cafe_reviews_raw.json").write_text(
        json.dumps(
            {
                "place": {"business_id": "ChIJ_other", "place_id": "ChIJ_other"},
                "reviews": [{"rating": 2, "text_original": "Wrong shop"}],
            }
        ),
        encoding="utf-8",
    )
    (tmp_path / "sample_shop_reviews_raw.json").write_text(
        json.dumps(
            {
                "place": {"place_id": "ChIJ_meta_1", "business_name": "Sample Shop"},
                "reviews": [{"rating": 5, "text_original": REVIEW_EN_1}],
            }
        ),
        encoding="utf-8",
    )

    fetcher = make_snapshot_fetcher(tmp_path)
    place, reviews = fetcher(
        TrackedBusiness(
            business_id="ChIJ_meta_1",
            business_url=None,
            business_name="Sample Shop",
            location="HCM",
            raw_category="Cafe",
        ),
        5,
    )
    assert place["place_id"] == "ChIJ_meta_1"
    assert len(reviews) == 1
    assert reviews[0]["text_original"] == REVIEW_EN_1

    # Direct <business_id>.json still takes precedence over metadata scan
    (tmp_path / "ChIJ_meta_1.json").write_text(
        json.dumps(
            {
                "place": {"business_id": "ChIJ_meta_1"},
                "reviews": [{"rating": 4, "text_original": "Direct file wins"}],
            }
        ),
        encoding="utf-8",
    )
    _, direct_reviews = fetcher(
        TrackedBusiness(
            business_id="ChIJ_meta_1",
            business_url=None,
            business_name="Sample Shop",
            location="HCM",
            raw_category="Cafe",
        ),
        5,
    )
    assert direct_reviews[0]["text_original"] == "Direct file wins"


def test_fetch_businesses_validation_max_pages_and_scenario_url_override(tmp_path: Path):
    with _make_client(tmp_path) as client:
        for bad_size in (0, 201, -5, True):
            with pytest.raises(ValueError, match="page_size"):
                fetch_businesses_from_api(client, page_size=bad_size)

        # Seed a review with initial URL and two scenarios overriding URL
        init = client.post(
            "/v1/ingest/reviews",
            json={
                "items": [
                    {
                        "place_id": "ChIJ_ovr_1",
                        "business_id": "ChIJ_ovr_1",
                        "business_url": "https://www.google.com/maps/place/Initial/",
                        "business_name": "Override Cafe",
                        "location": "HCM",
                        "raw_category": "Cafe",
                        "text_original": REVIEW_EN_1,
                        "rating": 5,
                    }
                ]
            },
        )
        assert init.status_code == 200
        rev_id = init.json()["outcomes"][0]["raw_review_id"]

        s_old = client.post(
            "/v1/scenarios",
            json={
                "scenario_title": "Kịch bản cũ với URL cũ",
                "business_name": "Override Cafe",
                "business_id": "ChIJ_ovr_1",
                "business_url": "https://www.google.com/maps/place/CuratedOld/?utm_source=x",
                "primary_category_code": "gcid:cafe",
                "location": "HCM",
                "scenario_description": (
                    "Trải nghiệm quán cà phê tầng trên với nhân viên chào đón niềm nở, "
                    "phục vụ nhanh gọn và chất lượng đồ uống ổn định."
                ),
                "sentiment": "positive",
                "raw_review_ids": [rev_id],
            },
        )
        assert s_old.status_code == 201

        s_new = client.post(
            "/v1/scenarios",
            json={
                "scenario_title": "Kịch bản mới cập nhật URL chuẩn",
                "business_name": "Override Cafe",
                "business_id": "ChIJ_ovr_1",
                "business_url": "https://www.google.com/maps/place/CuratedNew/?hl=vi",
                "primary_category_code": "gcid:cafe",
                "location": "HCM",
                "scenario_description": (
                    "Trải nghiệm buổi sáng yên tĩnh với cà phê pha máy cân bằng, "
                    "nhân viên hỗ trợ tận tâm và không gian sạch sẽ thoáng đãng."
                ),
                "sentiment": "positive",
                "raw_review_ids": [rev_id],
            },
        )
        assert s_new.status_code == 201

        businesses = fetch_businesses_from_api(client, page_size=1)
        assert len(businesses) == 1
        assert businesses[0].business_url == "https://www.google.com/maps/place/CuratedNew/"

        # max_pages bound must raise RuntimeError instead of looping forever
        def infinite_handler(req: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                json=[
                    {
                        "business_id": f"ChIJ_{req.url.params['offset']}",
                        "business_name": "Loop Cafe",
                        "location": "HCM",
                        "raw_category": "Cafe",
                    }
                ],
            )

        with httpx.Client(base_url="http://mock.test", transport=httpx.MockTransport(infinite_handler)) as mock_client:
            with pytest.raises(RuntimeError, match="max_pages"):
                fetch_businesses_from_api(mock_client, page_size=1, max_pages=3)


def test_load_businesses_dedupes_and_rejects_string_secondary_categories(tmp_path: Path):
    dup_json = tmp_path / "dups.json"
    dup_json.write_text(
        json.dumps(
            [
                {
                    "business_id": "ChIJ_dup",
                    "business_name": "First",
                    "location": "HCM",
                    "raw_category": "Cafe",
                },
                {
                    "business_id": "ChIJ_dup",
                    "business_name": "Second",
                    "location": "HAN",
                    "raw_category": "Cafe",
                },
            ]
        ),
        encoding="utf-8",
    )
    items = load_businesses_from_file(dup_json)
    assert len(items) == 1
    assert items[0].business_name == "First"

    dup_csv = tmp_path / "dups.csv"
    dup_csv.write_text(
        "business_id,business_name,location,raw_category\n"
        "ChIJ_c,FirstCSV,HCM,Cafe\n"
        "ChIJ_c,SecondCSV,HAN,Cafe\n",
        encoding="utf-8",
    )
    csv_items = load_businesses_from_file(dup_csv)
    assert len(csv_items) == 1
    assert csv_items[0].business_name == "FirstCSV"

    bad_sec_json = tmp_path / "bad_sec.json"
    bad_sec_json.write_text(
        json.dumps(
            [
                {
                    "business_id": "ChIJ_bad",
                    "business_name": "Bad",
                    "location": "HCM",
                    "raw_category": "Cafe",
                    "raw_secondary_categories": "Bakery",
                }
            ]
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="raw_secondary_categories"):
        load_businesses_from_file(bad_sec_json)


def test_run_refresh_validation_adapter_error_isolation_and_api_status_distinction(tmp_path: Path):
    businesses = [
        TrackedBusiness("ChIJ_bad_loc", None, "Bad Loc", "SGN", "Cafe"),
        TrackedBusiness("ChIJ_api_422", None, "Api 422", "HCM", "Cafe"),
        TrackedBusiness("ChIJ_api_ok", None, "Api OK", "HCM", "Cafe"),
    ]

    def fetcher(biz, _max_reviews):
        return (
            {
                "business_name": biz.business_name,
                "place_id": biz.business_id,
                "location": biz.location,
                "raw_category": biz.raw_category,
            },
            [{"rating": 5, "text_original": REVIEW_EN_1}],
        )

    def api_handler(req: httpx.Request) -> httpx.Response:
        body = json.loads(req.content)
        bid = body["items"][0]["business_id"]
        if bid == "ChIJ_api_422":
            return httpx.Response(422, json={"detail": "validation error"})
        return httpx.Response(
            200,
            json={"total": 1, "accepted": 1, "rejected": 0, "quarantined": 0, "duplicates": 0},
        )

    with httpx.Client(base_url="http://mock.test", transport=httpx.MockTransport(api_handler)) as mock_client:
        for bad_max in (0, -2, False):
            with pytest.raises(ValueError, match="max_reviews"):
                run_refresh(api_client=mock_client, businesses=businesses, fetcher=fetcher, max_reviews=bad_max)

        summary = run_refresh(
            api_client=mock_client,
            businesses=businesses,
            fetcher=fetcher,
            rate_limit_seconds=0,
        )
        assert summary.halted_due_to_block is False
        assert [r.status for r in summary.results] == ["error", "error", "ok"]
        assert "SGN" in summary.results[0].detail
        assert "422" in summary.results[1].detail

    # API 500 -> error and continues; API 429 -> blocked and halts
    def api_500_then_429(req: httpx.Request) -> httpx.Response:
        bid = json.loads(req.content)["items"][0]["business_id"]
        if bid == "ChIJ_1":
            return httpx.Response(500, text="server error")
        if bid == "ChIJ_2":
            return httpx.Response(429, text="rate limited")
        raise AssertionError("ChIJ_3 must not be called after 429")

    biz3 = [
        TrackedBusiness("ChIJ_1", None, "One", "HCM", "Cafe"),
        TrackedBusiness("ChIJ_2", None, "Two", "HCM", "Cafe"),
        TrackedBusiness("ChIJ_3", None, "Three", "HCM", "Cafe"),
    ]
    with httpx.Client(base_url="http://mock.test", transport=httpx.MockTransport(api_500_then_429)) as mock_client:
        s_block = run_refresh(api_client=mock_client, businesses=biz3, fetcher=fetcher, rate_limit_seconds=0)
        assert s_block.halted_due_to_block is True
        assert [r.status for r in s_block.results] == ["error", "blocked"]

    # API network error -> blocked and halts immediately
    def api_net_err(req: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=req)

    with httpx.Client(base_url="http://mock.test", transport=httpx.MockTransport(api_net_err)) as mock_client:
        s_net = run_refresh(api_client=mock_client, businesses=biz3, fetcher=fetcher, rate_limit_seconds=0)
        assert s_net.halted_due_to_block is True
        assert [r.status for r in s_net.results] == ["blocked"]
        assert "network error" in s_net.results[0].detail.lower()


def test_cli_exit_codes_for_error_and_invalid_max_reviews(tmp_path: Path):
    cli = _load_cli_module()
    biz_file = tmp_path / "biz.json"
    biz_file.write_text(
        json.dumps(
            [
                {
                    "business_id": "ChIJ_corrupt",
                    "business_name": "Corrupt Cafe",
                    "location": "HCM",
                    "raw_category": "Cafe",
                }
            ]
        ),
        encoding="utf-8",
    )
    snap_dir = tmp_path / "snaps"
    snap_dir.mkdir()
    (snap_dir / "ChIJ_corrupt.json").write_text("{bad json", encoding="utf-8")

    # Corrupted snapshot -> status='error' -> exit 1
    rc = cli.main(
        [
            "--businesses-file",
            str(biz_file),
            "--source-dir",
            str(snap_dir),
            "--dry-run",
            "--rate-limit-seconds",
            "0",
        ]
    )
    assert rc == 1

    # Invalid --max-reviews <= 0 -> argparse error exit 2
    with pytest.raises(SystemExit) as exc:
        cli.main(
            [
                "--businesses-file",
                str(biz_file),
                "--source-dir",
                str(snap_dir),
                "--max-reviews",
                "0",
                "--dry-run",
            ]
        )
    assert exc.value.code == 2

    # Invalid --batch-size outside 1..MAX_INGEST_BATCH_SIZE -> argparse error exit 2
    for bad_bs in ("0", str(MAX_INGEST_BATCH_SIZE + 1)):
        with pytest.raises(SystemExit) as exc:
            cli.main(
                [
                    "--businesses-file",
                    str(biz_file),
                    "--source-dir",
                    str(snap_dir),
                    "--batch-size",
                    bad_bs,
                    "--dry-run",
                ]
            )
        assert exc.value.code == 2


def test_run_refresh_chunks_large_payload_and_aggregates_counts():
    biz = TrackedBusiness("ChIJ_bulk", None, "Bulk Cafe", "HCM", "Cafe")
    total_items = 1203
    batch_sizes_seen: list[int] = []

    def fetcher(b, _max_reviews):
        return (
            {
                "business_name": b.business_name,
                "place_id": b.business_id,
                "location": b.location,
                "raw_category": b.raw_category,
            },
            [{"rating": 5, "text_original": f"Mock review #{i} {REVIEW_EN_1}"} for i in range(total_items)],
        )

    def api_handler(req: httpx.Request) -> httpx.Response:
        body = json.loads(req.content)
        n = len(body["items"])
        batch_sizes_seen.append(n)
        return httpx.Response(
            200,
            json={
                "total": n,
                "accepted": n - 3,
                "rejected": 1,
                "quarantined": 1,
                "duplicates": 1,
            },
        )

    with httpx.Client(base_url="http://mock.test", transport=httpx.MockTransport(api_handler)) as mock_client:
        for bad_bs in (0, -5, MAX_INGEST_BATCH_SIZE + 1, True):
            with pytest.raises(ValueError, match="batch_size"):
                run_refresh(
                    api_client=mock_client,
                    businesses=[biz],
                    fetcher=fetcher,
                    max_reviews=total_items,
                    batch_size=bad_bs,
                )

        summary = run_refresh(
            api_client=mock_client,
            businesses=[biz],
            fetcher=fetcher,
            max_reviews=total_items,
            rate_limit_seconds=0,
        )

    assert batch_sizes_seen == [500, 500, 203]
    assert summary.halted_due_to_block is False
    assert summary.results[0].status == "ok"
    assert summary.results[0].detail == "batches=3"
    assert summary.totals == {
        "fetched": 1203,
        "new_accepted": 1194,
        "rejected": 3,
        "quarantined": 3,
        "duplicates": 3,
    }


def test_run_refresh_chunks_end_to_end_with_dedupe(tmp_path: Path):
    snap_dir = tmp_path / "snaps"
    reviews = [
        {"rating": 5, "text_original": f"Visit #{i}: {REVIEW_EN_1}"}
        for i in range(5)
    ]
    _write_snapshot(snap_dir, "ChIJ_e2e_chunk", reviews)
    businesses = [
        TrackedBusiness("ChIJ_e2e_chunk", None, "Mock Cafe HCM", "HCM", "Cafe"),
    ]
    with _make_client(tmp_path) as client:
        s1 = run_refresh(
            api_client=client,
            businesses=businesses,
            fetcher=make_snapshot_fetcher(snap_dir),
            max_reviews=20,
            batch_size=2,
            rate_limit_seconds=0,
        )
        assert s1.results[0].status == "ok"
        assert s1.results[0].detail == "batches=3"
        assert s1.totals == {
            "fetched": 5,
            "new_accepted": 5,
            "rejected": 0,
            "quarantined": 0,
            "duplicates": 0,
        }

        s2 = run_refresh(
            api_client=client,
            businesses=businesses,
            fetcher=make_snapshot_fetcher(snap_dir),
            max_reviews=20,
            batch_size=2,
            rate_limit_seconds=0,
        )
        assert s2.totals == {
            "fetched": 5,
            "new_accepted": 0,
            "rejected": 0,
            "quarantined": 0,
            "duplicates": 5,
        }
        assert len(client.get("/v1/raw-reviews").json()) == 5


def test_run_refresh_chunk_partial_error_and_midstream_block():
    biz_list = [
        TrackedBusiness("ChIJ_partial", None, "Partial Cafe", "HCM", "Cafe"),
        TrackedBusiness("ChIJ_after_partial", None, "After Cafe", "HCM", "Cafe"),
    ]

    def fetcher(b, _max_reviews):
        n = 6 if b.business_id == "ChIJ_partial" else 1
        return (
            {
                "business_name": b.business_name,
                "place_id": b.business_id,
                "location": b.location,
                "raw_category": b.raw_category,
            },
            [{"rating": 5, "text_original": f"Mock #{i} {REVIEW_EN_1}"} for i in range(n)],
        )

    calls: list[tuple[str, int]] = []

    def partial_error_handler(req: httpx.Request) -> httpx.Response:
        items = json.loads(req.content)["items"]
        bid = items[0]["business_id"]
        calls.append((bid, len(items)))
        if bid == "ChIJ_partial" and len(calls) == 2:
            return httpx.Response(422, text="bad item in batch 2")
        return httpx.Response(
            200,
            json={"total": len(items), "accepted": len(items), "rejected": 0, "quarantined": 0, "duplicates": 0},
        )

    with httpx.Client(base_url="http://mock.test", transport=httpx.MockTransport(partial_error_handler)) as c1:
        s_err = run_refresh(
            api_client=c1,
            businesses=biz_list,
            fetcher=fetcher,
            batch_size=2,
            rate_limit_seconds=0,
        )
    assert calls == [("ChIJ_partial", 2), ("ChIJ_partial", 2), ("ChIJ_partial", 2), ("ChIJ_after_partial", 1)]
    assert s_err.halted_due_to_block is False
    assert [r.status for r in s_err.results] == ["error", "ok"]
    assert s_err.results[0].fetched == 4
    assert s_err.results[0].new_accepted == 4
    assert "batch 2/3" in s_err.results[0].detail
    assert "ingested 4/6" in s_err.results[0].detail

    # Mid-stream 429 must halt immediately and keep counts from committed batch 1
    calls_429: list[str] = []

    def block_midstream_handler(req: httpx.Request) -> httpx.Response:
        items = json.loads(req.content)["items"]
        calls_429.append(items[0]["business_id"])
        if len(calls_429) == 2:
            return httpx.Response(429, text="rate limited")
        return httpx.Response(
            200,
            json={"total": len(items), "accepted": len(items), "rejected": 0, "quarantined": 0, "duplicates": 0},
        )

    with httpx.Client(base_url="http://mock.test", transport=httpx.MockTransport(block_midstream_handler)) as c2:
        s_blk = run_refresh(
            api_client=c2,
            businesses=biz_list,
            fetcher=fetcher,
            batch_size=2,
            rate_limit_seconds=0,
        )
    assert calls_429 == ["ChIJ_partial", "ChIJ_partial"]
    assert s_blk.halted_due_to_block is True
    assert len(s_blk.results) == 1
    assert s_blk.results[0].status == "blocked"
    assert s_blk.results[0].fetched == 2
    assert s_blk.results[0].new_accepted == 2
    assert "batch 2/3" in s_blk.results[0].detail
    assert "ingested 2/6" in s_blk.results[0].detail

    # Mid-stream network error must halt immediately and keep counts from committed batch 1
    calls_net: list[str] = []

    def net_midstream_handler(req: httpx.Request) -> httpx.Response:
        items = json.loads(req.content)["items"]
        calls_net.append(items[0]["business_id"])
        if len(calls_net) == 2:
            raise httpx.ConnectError("connection reset", request=req)
        return httpx.Response(
            200,
            json={"total": len(items), "accepted": len(items), "rejected": 0, "quarantined": 0, "duplicates": 0},
        )

    with httpx.Client(base_url="http://mock.test", transport=httpx.MockTransport(net_midstream_handler)) as c3:
        s_net = run_refresh(
            api_client=c3,
            businesses=biz_list,
            fetcher=fetcher,
            batch_size=2,
            rate_limit_seconds=0,
        )
    assert calls_net == ["ChIJ_partial", "ChIJ_partial"]
    assert s_net.halted_due_to_block is True
    assert len(s_net.results) == 1
    assert s_net.results[0].status == "blocked"
    assert s_net.results[0].fetched == 2
    assert s_net.results[0].new_accepted == 2
    assert "batch 2/3" in s_net.results[0].detail
    assert "ingested 2/6" in s_net.results[0].detail
