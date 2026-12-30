import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from fnb_scenario_api.config import Settings
from fnb_scenario_api.main import create_app
from fnb_scenario_api.translate import (
    TranslationProviderError,
    export_pending_to_file,
    format_translate_summary,
    import_translations_from_file,
    make_gemini_translator,
    make_openai_translator,
    run_auto_translate,
)


def _make_client(tmp_path: Path) -> TestClient:
    cfg = Settings(
        database_url=f"sqlite:///{tmp_path / 'tr_test.db'}",
        auto_create_schema=True,
        auto_seed_categories=True,
    )
    return TestClient(create_app(cfg))


def test_export_and_import_translations_promote_quarantine(tmp_path: Path):
    ko_raw = (
        "가게를 못찾고 두리번거리면 워크숍커피라고 말씀해주신다. "
        "3층으로 계단 이용, 마시고 싶었던 블랜드는 품절이라고 함. 화장실 쾌적함."
    )
    zh_short = "店員好可愛，很細心介紹"

    with _make_client(tmp_path) as client:
        ing = client.post(
            "/v1/ingest/reviews",
            json={
                "items": [
                    {
                        "business_name": "Workshop Test",
                        "place_id": "ChIJ_tr_1",
                        "location": "HCM",
                        "raw_category": "Cafe",
                        "review_external_id": "ko_t1",
                        "text_original": ko_raw,
                        "rating": 2,
                    },
                    {
                        "business_name": "Workshop Test",
                        "place_id": "ChIJ_tr_1",
                        "location": "HCM",
                        "raw_category": "Cafe",
                        "review_external_id": "zh_t2",
                        "text_original": zh_short,
                        "rating": 5,
                    },
                ]
            },
        )
        assert ing.status_code == 200
        assert ing.json()["quarantined"] == 2

        export_file = tmp_path / "pending.json"
        cnt = export_pending_to_file(client, export_file, filter_status="quarantined")
        assert cnt == 2

        rows = json.loads(export_file.read_text(encoding="utf-8"))
        assert all(r["text_vi"] == "" for r in rows)

        # Fill translations: one substantive Korean -> accepted, one too-short Chinese -> rejected
        for r in rows:
            if r["language"] == "ko":
                r["text_vi"] = (
                    "Quán khó tìm nên nhân viên chỉ lối lên tầng 3 bằng cầu thang bộ. "
                    "Cà phê muốn uống đã hết hàng nhưng chưa ghi trên menu, bù lại nhà vệ sinh sạch sẽ."
                )
            else:
                r["text_vi"] = "Nhân viên dễ thương, giới thiệu tận tình."
        export_file.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

        # Dry-run leaves DB quarantined
        dry = import_translations_from_file(client, export_file, dry_run=True)
        assert dry.totals["dry_run"] == 2
        assert len(client.get("/v1/quarantine", params={"status": "open"}).json()) == 2

        # Real import promotes Korean -> accepted and Chinese -> rejected, closes both quarantine rows
        res = import_translations_from_file(client, export_file)
        assert res.halted_due_to_block is False
        assert res.totals["promoted_accepted"] == 1
        assert res.totals["became_rejected"] == 1
        assert client.get("/v1/quarantine", params={"status": "open"}).json() == []
        assert "TOTAL=2" in format_translate_summary(res)


def test_auto_translate_mock_providers_and_missing_key_fail_fast(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(TranslationProviderError):
        make_gemini_translator()
    with pytest.raises(TranslationProviderError):
        make_openai_translator()

    def gemini_handler(req: httpx.Request) -> httpx.Response:
        assert req.headers.get("x-goog-api-key") == "test-key"
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "text": (
                                        "Quán cà phê trên lầu 3 hơi khó tìm nhưng không gian yên tĩnh, "
                                        "ánh sáng tự nhiên nhiều và pha chế rất cẩn thận, phù hợp làm việc."
                                    )
                                }
                            ]
                        }
                    }
                ]
            },
        )

    def openai_429(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(429, text="rate limited")

    gemini_http = httpx.Client(transport=httpx.MockTransport(gemini_handler))
    openai_http = httpx.Client(transport=httpx.MockTransport(openai_429))
    try:
        translator = make_gemini_translator(api_key="test-key", http_client=gemini_http)
        with _make_client(tmp_path) as client:
            client.post(
                "/v1/ingest/reviews",
                json={
                    "items": [
                        {
                            "business_name": "Workshop Test",
                            "place_id": "ChIJ_tr_2",
                            "location": "HCM",
                            "raw_category": "Cafe",
                            "review_external_id": "de_1",
                            "text_original": (
                                "Das Cafe liegt im Obergeschoss und ist etwas schwer zu finden, "
                                "aber die Atmosphäre ist ruhig mit viel Tageslicht und tollem Kaffee."
                            ),
                            "rating": 5,
                        }
                    ]
                },
            )
            dry = run_auto_translate(client, mode="gemini", translator=translator, dry_run=True)
            assert dry.totals["dry_run"] == 1

            ok = run_auto_translate(client, mode="gemini", translator=translator, rate_limit_seconds=0)
            assert ok.totals["promoted_accepted"] == 1

            # Blocked provider stops cleanly with halted_due_to_block=True
            client.post(
                "/v1/ingest/reviews",
                json={
                    "items": [
                        {
                            "business_name": "Workshop Test",
                            "place_id": "ChIJ_tr_2",
                            "location": "HCM",
                            "raw_category": "Cafe",
                            "review_external_id": "zh_1",
                            "text_original": "不愧是得過獎的咖啡廳，他的手沖很厲害，空間跟氛圍很棒。",
                            "rating": 5,
                        }
                    ]
                },
            )
            oai_tr = make_openai_translator(api_key="test-oai", http_client=openai_http)
            blocked = run_auto_translate(client, mode="openai", translator=oai_tr, rate_limit_seconds=0)
            assert blocked.halted_due_to_block is True
            assert blocked.totals["blocked"] == 1
    finally:
        gemini_http.close()
        openai_http.close()


def test_export_includes_text_en_and_auto_translate_pivots_on_text_en(tmp_path: Path):
    seen_calls: list[tuple[str, str]] = []

    def fake_translator(src_text: str, src_lang: str) -> str:
        seen_calls.append((src_lang, src_text))
        return (
            "Quán cà phê trên lầu 3 hơi khó tìm nhưng không gian yên tĩnh, "
            "ánh sáng tự nhiên nhiều và pha chế rất cẩn thận, phù hợp làm việc."
        )

    with _make_client(tmp_path) as client:
        ing = client.post(
            "/v1/ingest/reviews",
            json={
                "items": [
                    {
                        "business_name": "Workshop Pivot",
                        "place_id": "ChIJ_piv_1",
                        "location": "HCM",
                        "raw_category": "Cafe",
                        "review_external_id": "ja_piv_1",
                        "text_original": "少し見つけにくいですが、静かで仕事に最適なカフェです。",
                        "text_en": "Slightly hard to find, quiet cafe ideal for working.",
                        "rating": 5,
                    }
                ]
            },
        )
        assert ing.status_code == 200
        assert ing.json()["quarantined"] == 1

        exp_path = tmp_path / "pending_en.json"
        assert export_pending_to_file(client, exp_path, filter_status="quarantined") == 1
        exported = json.loads(exp_path.read_text(encoding="utf-8"))
        assert exported[0]["text_en"] == "Slightly hard to find, quiet cafe ideal for working."

        res = run_auto_translate(
            client,
            mode="mock",
            translator=fake_translator,
            filter_status="quarantined",
            prefer_text_en=True,
            rate_limit_seconds=0,
        )
        assert res.totals["promoted_accepted"] == 1
        assert seen_calls == [("en", "Slightly hard to find, quiet cafe ideal for working.")]
