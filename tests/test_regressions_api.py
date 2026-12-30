from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import event

from fnb_scenario_api.config import Settings
from fnb_scenario_api.db.models import RawReview
from fnb_scenario_api.main import create_app
from fnb_scenario_api.services import create_scenario
from fnb_scenario_api.schemas import ScenarioCreate

CAFE_GOOD_EN = (
    "I visited the workshop for the need of good coffee and randomly found this place. "
    "Walked up the staircase and greeted by their staff who will seat you and bring over menus. "
    "My orders were quick and they tasted good. "
    "Good price for a place like this and it does get busier as the day progressed."
)

CAFE_GOOD_VI = (
    "Nhóm mình tình cờ ghé quán cà phê này buổi tối cuối tuần để làm việc và trò chuyện. "
    "Nhân viên chào đón nhiệt tình, xếp bàn nhanh và gợi ý đồ uống khá hợp khẩu vị. "
    "Tuy nhiên giờ cao điểm hơi ồn và món bánh hơi khô, giá cả hợp lý nên sẽ cân nhắc quay lại."
)

VALID_DESC = (
    "Khách đánh giá nhân viên phục vụ chu đáo, xếp bàn nhanh và tư vấn đồ uống hợp khẩu vị. "
    "Tuy nhiên không gian giờ cao điểm hơi ồn và món bánh còn hơi khô, tổng thể giá hợp lý."
)


def _make_client(tmp_path: Path, name: str = "reg.db") -> TestClient:
    cfg = Settings(
        database_url=f"sqlite:///{tmp_path / name}",
        auto_create_schema=True,
        auto_seed_categories=True,
    )
    return TestClient(create_app(cfg))


def test_category_alias_collisions_and_bulk_import_semantics(tmp_path: Path):
    # CHK1-01, CHK3-01, CHK1-03, CHK2-09, CHK3-13
    with _make_client(tmp_path) as client:
        r_ramen = client.post(
            "/v1/categories",
            json={"category_code": "gcid:ramen_test", "name_en": "Ramen", "name_vi": "Ramen"},
        )
        assert r_ramen.status_code == 201

        r_banh = client.post(
            "/v1/categories",
            json={"category_code": "gcid:banh_mi", "name_en": "Banh mi", "name_vi": "Bánh mì"},
        )
        assert r_banh.status_code == 201

        # category_code > 100 chars rejected 422
        too_long = "gcid:" + "a" * 100
        assert (
            client.post(
                "/v1/categories",
                json={"category_code": too_long, "name_en": "Long", "name_vi": "Dài"},
            ).status_code
            == 422
        )

        # bulk-import: duplicate category_code + Pho bo/Phở bò + conflict alias + source update/default
        bulk = client.post(
            "/v1/categories/bulk-import",
            json={
                "items": [
                    {"category_code": "gcid:pho_bo", "name_en": "Pho bo", "name_vi": "Phở bò"},
                    {
                        "category_code": "gcid:dup_a",
                        "name_en": "Ramen",
                        "name_vi": "Mì ramen đặc biệt",
                        "source": "custom_src_1",
                    },
                    {
                        "category_code": "gcid:dup_a",
                        "name_en": "Ramen Special",
                        "name_vi": "Mì ramen đặc biệt",
                    },
                    {
                        "category_code": "gcid:cafe",
                        "name_en": "Cafe",
                        "name_vi": "Quán cà phê",
                        "places_api_type": "cafe",
                        "source": "gbp_bulk_import",
                    },
                ]
            },
        )
        assert bulk.status_code == 200
        body = bulk.json()
        assert body["total_received"] == 4
        assert body["created"] == 2  # gcid:pho_bo, gcid:dup_a
        assert body["updated"] == 1  # gcid:cafe
        assert body["aliases_skipped_conflict"] >= 1

        cats = {c["category_code"]: c for c in client.get("/v1/categories").json()}
        assert cats["gcid:pho_bo"]["source"] == "gbp_bulk_import"
        assert cats["gcid:dup_a"]["source"] == "custom_src_1"
        assert cats["gcid:cafe"]["source"] == "gbp_bulk_import"


def test_timezone_utc_normalization_and_mixed_session_scenario(tmp_path: Path):
    # CHK1-02
    with _make_client(tmp_path) as client:
        ing = client.post(
            "/v1/ingest/reviews",
            json={
                "items": [
                    {
                        "business_name": "Cafe TZ",
                        "location": "HCM",
                        "raw_category": "Cafe",
                        "review_external_id": "tz_1",
                        "text_original": CAFE_GOOD_EN,
                        "published_at": "2026-12-01T17:00:00+07:00",
                    },
                    {
                        "business_name": "Cafe TZ",
                        "location": "HCM",
                        "raw_category": "Cafe",
                        "review_external_id": "tz_2",
                        "text_original": CAFE_GOOD_VI,
                        "published_at": "2026-12-01T10:00:00Z",
                    },
                ]
            },
        )
        assert ing.status_code == 200
        ids = [o["raw_review_id"] for o in ing.json()["outcomes"]]
        r1 = client.get(f"/v1/raw-reviews/{ids[0]}").json()
        assert r1["published_at"].endswith("Z") or r1["published_at"].endswith("+00:00")
        assert r1["published_at"].startswith("2026-12-01T10:00:00")

        scn = client.post(
            "/v1/scenarios",
            json={
                "scenario_title": "Kịch bản kiểm tra UTC không lệch 7 giờ",
                "business_name": "Cafe TZ",
                "primary_category_code": "gcid:cafe",
                "location": "HCM",
                "scenario_description": VALID_DESC,
                "sentiment": "mixed",
                "raw_review_ids": ids,
            },
        )
        assert scn.status_code == 201
        src = scn.json()["source"]
        assert src["published_from"] == src["published_to"]

        # Mixed in-memory aware object + reloaded DB row inside create_scenario must not raise TypeError.
        sf = client.app.state.session_factory
        with sf() as s:
            in_mem = RawReview(
                id="rev_aware_mem",
                business_name="Cafe TZ",
                location="HCM",
                raw_category="Cafe",
                primary_category_code="gcid:cafe",
                dedupe_key="d_aware_mem",
                text_original=CAFE_GOOD_EN,
                published_at=datetime(2026, 12, 2, 12, 0, tzinfo=timezone(timedelta(hours=7))),
                filter_status="accepted",
                quality_score=80,
            )
            s.add(in_mem)
            s.commit()
            created = create_scenario(
                s,
                ScenarioCreate(
                    scenario_title="Scenario aware mixed session test",
                    business_name="Cafe TZ",
                    primary_category_code="gcid:cafe",
                    location="HCM",
                    scenario_description=VALID_DESC,
                    sentiment="mixed",
                    raw_review_ids=[ids[0], "rev_aware_mem"],
                ),
            )
            assert created.published_from == datetime(2026, 12, 1, 10, 0, tzinfo=UTC)
            assert created.published_to == datetime(2026, 12, 2, 5, 0, tzinfo=UTC)


def test_pii_redaction_strict_inputs_and_metadata_gates(tmp_path: Path):
    # CHK2-04, CHK2-05, CHK3-03, CHK3-07, CHK3-14, CHK3-15d
    with _make_client(tmp_path) as client:
        # Whitespace/ZWSP required fields rejected 422
        assert (
            client.post(
                "/v1/categories",
                json={"category_code": "gcid:ws_test", "name_en": "   ", "name_vi": "\u200b\u200b"},
            ).status_code
            == 422
        )
        assert (
            client.post(
                "/v1/ingest/reviews",
                json={
                    "items": [
                        {
                            "business_name": "N/A",
                            "location": "HCM",
                            "raw_category": "Cafe",
                            "text_original": CAFE_GOOD_EN,
                        }
                    ]
                },
            ).status_code
            == 422
        )
        assert (
            client.post(
                "/v1/ingest/reviews",
                json={
                    "items": [
                        {
                            "business_name": "Cafe A",
                            "location": "HCM",
                            "district": "Quận 1 zalo.me/abc",
                            "raw_category": "Cafe",
                            "text_original": CAFE_GOOD_EN,
                        }
                    ]
                },
            ).status_code
            == 422
        )
        assert (
            client.post(
                "/v1/ingest/reviews",
                json={
                    "items": [
                        {
                            "business_name": "Cafe A",
                            "location": "HCM",
                            "review_external_id": "id_0901234567",
                            "raw_category": "Cafe",
                            "text_original": CAFE_GOOD_EN,
                        }
                    ]
                },
            ).status_code
            == 422
        )

        # Rejected PII review is redacted in DB & GET response, while still deduping & keeping public address.
        leaky_text = CAFE_GOOD_EN + " Call 0901234567 or mail leaky@example.com or https://evil.test/x."
        ing1 = client.post(
            "/v1/ingest/reviews",
            json={
                "items": [
                    {
                        "business_name": "Cafe Leak",
                        "location": "HCM",
                        "address": "123 Lê Lợi, Quận 1, TP.HCM",
                        "raw_category": "Cafe",
                        "raw_secondary_categories": ["Cafe", "Steak house", "Steak house", "  "],
                        "text_original": leaky_text,
                    }
                ]
            },
        ).json()
        assert ing1["rejected"] == 1
        rej_id = ing1["outcomes"][0]["raw_review_id"]
        fetched = client.get(f"/v1/raw-reviews/{rej_id}").json()
        assert "0901234567" not in fetched["text_original"]
        assert "leaky@example.com" not in fetched["text_original"]
        assert "evil.test" not in fetched["text_original"]
        assert "[REDACTED_PHONE]" in fetched["text_original"]
        assert "[REDACTED_EMAIL]" in fetched["text_original"]
        assert "[REDACTED_URL]" in fetched["text_original"]
        assert fetched["address"] == "123 Lê Lợi, Quận 1, TP.HCM"
        assert fetched["raw_secondary_categories"] == ["Cafe", "Steak house"]

        # Repeat ingest still dedupes via original NFC text hash.
        ing2 = client.post(
            "/v1/ingest/reviews",
            json={
                "items": [
                    {
                        "business_name": "Cafe Leak",
                        "location": "HCM",
                        "raw_category": "Cafe",
                        "text_original": leaky_text,
                    }
                ]
            },
        ).json()
        assert ing2["duplicates"] == 1

        # PreviewScoreRequest max_length=8000
        assert (
            client.post("/v1/raw-reviews/preview-score", json={"text_original": "a" * 8001}).status_code
            == 422
        )

        # extra="forbid" on outer ingest & categories & scenarios
        assert (
            client.post(
                "/v1/categories",
                json={
                    "category_code": "gcid:xtra",
                    "name_en": "Xtra",
                    "name_vi": "Thừa",
                    "author_name": "Bad",
                },
            ).status_code
            == 422
        )
        assert (
            client.post(
                "/v1/ingest/reviews",
                json={
                    "author_name": "Bad",
                    "items": [
                        {
                            "business_name": "Cafe OK",
                            "location": "HCM",
                            "raw_category": "Cafe",
                            "text_original": CAFE_GOOD_EN,
                        }
                    ],
                },
            ).status_code
            == 422
        )


def test_inactive_category_and_quarantine_state_machine(tmp_path: Path):
    # CHK3-02, CHK3-05, CHK3-06, CHK3-14
    with _make_client(tmp_path) as client:
        client.post(
            "/v1/categories",
            json={
                "category_code": "gcid:temp_cat",
                "name_en": "Temp cat",
                "name_vi": "Danh mục tạm",
            },
        )
        # Ingest accepted review for temp_cat, create historical scenario, then deactivate.
        r_acc = client.post(
            "/v1/ingest/reviews",
            json={
                "items": [
                    {
                        "business_name": "Temp Biz",
                        "location": "HCM",
                        "raw_category": "Temp cat",
                        "text_original": CAFE_GOOD_EN,
                    }
                ]
            },
        ).json()
        assert r_acc["accepted"] == 1
        acc_id = r_acc["outcomes"][0]["raw_review_id"]

        hist = client.post(
            "/v1/scenarios",
            json={
                "scenario_title": "Kịch bản lịch sử trước khi tắt category",
                "business_name": "Temp Biz",
                "primary_category_code": "gcid:temp_cat",
                "location": "HCM",
                "scenario_description": VALID_DESC,
                "sentiment": "positive",
                "raw_review_ids": [acc_id],
            },
        )
        assert hist.status_code == 201
        hist_id = hist.json()["id"]

        assert (
            client.patch("/v1/categories/gcid:temp_cat", json={"is_active": False}).status_code == 200
        )
        # Historical scenario stays readable.
        assert client.get(f"/v1/scenarios/{hist_id}").status_code == 200

        # New ingest referencing inactive primary/secondary fail-closes.
        r_inact = client.post(
            "/v1/ingest/reviews",
            json={
                "items": [
                    {
                        "business_name": "Temp Biz 2",
                        "location": "HCM",
                        "raw_category": "Temp cat",
                        "text_original": CAFE_GOOD_VI,
                    },
                    {
                        "business_name": "Cafe With Inactive Sec",
                        "location": "HCM",
                        "raw_category": "Cafe",
                        "raw_secondary_categories": ["Temp cat"],
                        "text_original": CAFE_GOOD_VI,
                    },
                ]
            },
        ).json()
        assert r_inact["outcomes"][0]["status"] == "quarantined"
        assert "CATEGORY_INACTIVE" in r_inact["outcomes"][0]["reasons"]
        assert r_inact["outcomes"][1]["status"] == "accepted"
        sec_rev = client.get(f"/v1/raw-reviews/{r_inact['outcomes'][1]['raw_review_id']}").json()
        assert "gcid:temp_cat" not in sec_rev["secondary_category_codes"]

        # Quarantine reprocess with empty body leaves CATEGORY_INACTIVE open.
        rep_empty = client.post("/v1/quarantine/reprocess")
        assert rep_empty.status_code == 200
        assert rep_empty.json()["still_open"] == 1

        # Ingest unknown category with two whitespace/case/accent variants -> single summary row.
        client.post(
            "/v1/ingest/reviews",
            json={
                "items": [
                    {
                        "business_name": "Izakaya 1",
                        "location": "DAD",
                        "raw_category": "Izakaya   Quán",
                        "text_original": CAFE_GOOD_EN,
                    },
                    {
                        "business_name": "Izakaya 2",
                        "location": "DAD",
                        "raw_category": "izakaya quan",
                        "text_original": CAFE_GOOD_VI,
                    },
                ]
            },
        )
        summary = [g for g in client.get("/v1/quarantine/summary").json() if g["raw_category"].lower().startswith("izakaya")]
        assert len(summary) == 1
        assert summary[0]["open_count"] == 2
        mid = summary[0]["mapping_id"]

        # Reject approving mapping pointing to inactive category.
        assert (
            client.patch(
                f"/v1/category-mappings/{mid}",
                json={"status": "approved", "category_code": "gcid:temp_cat"},
            ).status_code
            == 422
        )

        # Ignore mapping -> reprocess reports resolved_ignored, keeps sum invariant,
        # and sets raw_review filter_status='rejected' with CATEGORY_IGNORED (NEW-04).
        assert client.patch(f"/v1/category-mappings/{mid}", json={"status": "ignored"}).status_code == 200
        rep_ign = client.post("/v1/quarantine/reprocess", json={"mapping_id": mid}).json()
        assert rep_ign["checked"] == 2
        assert rep_ign["resolved_ignored"] == 2
        assert (
            rep_ign["resolved_accepted"]
            + rep_ign["resolved_rejected"]
            + rep_ign["resolved_ignored"]
            + rep_ign["still_open"]
            == rep_ign["checked"]
        )
        ign_entries = client.get("/v1/quarantine", params={"status": "ignored", "mapping_id": mid}).json()
        assert len(ign_entries) == 2
        for entry in ign_entries:
            rev = client.get(f"/v1/raw-reviews/{entry['raw_review_id']}").json()
            assert rev["filter_status"] == "rejected"
            assert rev["reject_reasons"] == ["CATEGORY_IGNORED"]

        # New ingest matching ignored mapping becomes rejected CATEGORY_IGNORED (no open quarantine).
        r_ign = client.post(
            "/v1/ingest/reviews",
            json={
                "items": [
                    {
                        "business_name": "Izakaya 3",
                        "location": "DAD",
                        "raw_category": "Izakaya Quán",
                        "text_original": CAFE_GOOD_EN,
                    }
                ]
            },
        ).json()
        assert r_ign["outcomes"][0]["status"] == "rejected"
        assert "CATEGORY_IGNORED" in r_ign["outcomes"][0]["reasons"]

        # GET /v1/quarantine?status=all returns ignored & open rows.
        all_q = client.get("/v1/quarantine", params={"status": "all"}).json()
        assert any(e["status"] == "ignored" for e in all_q)
        assert any(e["status"] == "open" for e in all_q)

        # Re-approve ignored -> approved reopens ignored entries; reprocess accepts them.
        client.post(
            "/v1/categories",
            json={"category_code": "gcid:izakaya", "name_en": "Izakaya", "name_vi": "Quán nhậu Nhật"},
        )
        assert (
            client.patch(
                f"/v1/category-mappings/{mid}",
                json={"status": "approved", "category_code": "gcid:izakaya"},
            ).status_code
            == 200
        )
        rep_reopen = client.post("/v1/quarantine/reprocess", json={"mapping_id": mid}).json()
        assert rep_reopen["resolved_accepted"] == 2

        # Revert approved -> pending without category_code clears stale category_code.
        rev_m = client.patch(f"/v1/category-mappings/{mid}", json={"status": "pending"}).json()
        assert rev_m["status"] == "pending"
        assert rev_m["category_code"] is None


def test_scenario_consistency_provenance_null_clear_sql_pagination_and_openapi(tmp_path: Path):
    # CHK3-04, CHK3-08, CHK3-09, CHK3-10, CHK3-12
    with _make_client(tmp_path) as client:
        ing = client.post(
            "/v1/ingest/reviews",
            json={
                "items": [
                    {
                        "platform": "tripadvisor",
                        "business_name": "Cafe TA",
                        "location": "HCM",
                        "raw_category": "Cafe",
                        "text_original": CAFE_GOOD_EN,
                    },
                    {
                        "platform": "facebook",
                        "business_name": "Cafe FB",
                        "location": "HCM",
                        "raw_category": "Cafe",
                        "text_original": CAFE_GOOD_VI,
                    },
                    {
                        "platform": "google_maps",
                        "business_name": "Cafe HAN",
                        "location": "HAN",
                        "raw_category": "Cafe",
                        "text_original": CAFE_GOOD_EN,
                    },
                    {
                        "platform": "google_maps",
                        "business_name": "Steak HCM",
                        "location": "HCM",
                        "raw_category": "Steak house",
                        "text_original": CAFE_GOOD_EN,
                    },
                ]
            },
        )
        assert ing.status_code == 200
        ids = [o["raw_review_id"] for o in ing.json()["outcomes"]]
        r_ta, r_fb, r_han, r_steak = ids

        # Approve non-google_maps mappings (tripadvisor, facebook) so r_ta & r_fb become accepted.
        for plat in ("tripadvisor", "facebook"):
            m_list = client.get("/v1/category-mappings", params={"platform": plat}).json()
            assert len(m_list) == 1
            assert (
                client.patch(
                    f"/v1/category-mappings/{m_list[0]['id']}",
                    json={"status": "approved", "category_code": "gcid:cafe"},
                ).status_code
                == 200
            )
        assert client.post("/v1/quarantine/reprocess").json()["resolved_accepted"] == 2

        # Cross-location & cross-category rejected 422
        assert (
            client.post(
                "/v1/scenarios",
                json={
                    "scenario_title": "Cross location scenario invalid",
                    "business_name": "Cafe TA",
                    "primary_category_code": "gcid:cafe",
                    "location": "HCM",
                    "scenario_description": VALID_DESC,
                    "sentiment": "mixed",
                    "raw_review_ids": [r_han],
                },
            ).status_code
            == 422
        )
        assert (
            client.post(
                "/v1/scenarios",
                json={
                    "scenario_title": "Cross category scenario invalid",
                    "business_name": "Cafe TA",
                    "primary_category_code": "gcid:cafe",
                    "location": "HCM",
                    "scenario_description": VALID_DESC,
                    "sentiment": "mixed",
                    "raw_review_ids": [r_steak],
                },
            ).status_code
            == 422
        )

        # Conflicting duplicate review_links rejected 422
        assert (
            client.post(
                "/v1/scenarios",
                json={
                    "scenario_title": "Conflicting review links test",
                    "business_name": "Cafe TA",
                    "primary_category_code": "gcid:cafe",
                    "location": "HCM",
                    "scenario_description": VALID_DESC,
                    "sentiment": "mixed",
                    "review_links": [
                        {"raw_review_id": r_ta, "role": "contrast"},
                        {"raw_review_id": r_ta, "role": "supporting"},
                    ],
                },
            ).status_code
            == 422
        )

        # Mixed platforms -> source.platform == "mixed"; first unmatched raw_review_ids gets "primary".
        scn = client.post(
            "/v1/scenarios",
            json={
                "scenario_title": "Mixed platform cafe scenario",
                "business_name": "Cafe Multi",
                "primary_category_code": "gcid:cafe",
                "location": "HCM",
                "district": "Quận 3",
                "scenario_description": VALID_DESC,
                "sentiment": "mixed",
                "raw_review_ids": [r_ta, r_fb],
                "review_links": [{"raw_review_id": r_ta, "role": "contrast"}],
            },
        )
        assert scn.status_code == 201
        d = scn.json()
        assert d["source"]["platform"] == "mixed"
        roles = {lr["raw_review_id"]: lr["role"] for lr in d["linked_reviews"]}
        assert roles[r_ta] == "contrast"
        assert roles[r_fb] == "primary"
        assert all(
            {"business_name", "location", "primary_category_code", "platform", "place_id"}.issubset(
                lr.keys()
            )
            for lr in d["linked_reviews"]
        )

        # CHK3-09: explicit JSON null clears district & places_api_type; omitted leaves untouched.
        sid = d["id"]
        assert client.patch(f"/v1/scenarios/{sid}", json={}).json()["district"] == "Quận 3"
        assert client.patch(f"/v1/scenarios/{sid}", json={"district": None}).json()["district"] is None
        assert client.patch(f"/v1/categories/gcid:cafe", json={}).json()["places_api_type"] == "cafe"
        assert (
            client.patch("/v1/categories/gcid:cafe", json={"places_api_type": None}).json()[
                "places_api_type"
            ]
            is None
        )

        # CHK3-03: PII in PATCH scenario highlights / district rejected 422
        assert (
            client.patch(
                f"/v1/scenarios/{sid}",
                json={"highlights": {"likes": ["0901234567"], "dislikes": []}},
            ).status_code
            == 422
        )
        assert (
            client.patch(f"/v1/scenarios/{sid}", json={"reviewer_id": "bad"}).status_code == 422
        )

        # CHK3-08: SQL LIMIT/OFFSET pushed when Python-only filters absent
        sql_seen: list[str] = []

        def _capture(_conn, _cursor, statement, _params, _ctx, _many):
            sql_seen.append(statement)

        event.listen(client.app.state.engine, "before_cursor_execute", _capture)
        try:
            client.get("/v1/raw-reviews", params={"limit": 1, "offset": 1})
            client.get("/v1/scenarios", params={"limit": 1, "offset": 0})
        finally:
            event.remove(client.app.state.engine, "before_cursor_execute", _capture)

        assert any("FROM raw_reviews" in s and "LIMIT" in s and "OFFSET" in s for s in sql_seen)
        assert any("FROM scenarios" in s and "LIMIT" in s and "OFFSET" in s for s in sql_seen)

        # CHK3-10: OpenAPI status codes, summaries, no dead ErrorDetail
        spec = client.app.openapi()
        assert "ErrorDetail" not in spec["components"]["schemas"]
        assert "409" in spec["paths"]["/v1/categories"]["post"]["responses"]
        for p, m in [
            ("/v1/categories/{category_code}", "patch"),
            ("/v1/category-mappings/{mapping_id}", "patch"),
            ("/v1/raw-reviews/{review_id}", "get"),
            ("/v1/scenarios/{scenario_id}", "get"),
            ("/v1/scenarios/{scenario_id}", "patch"),
        ]:
            assert "404" in spec["paths"][p][m]["responses"], f"Missing 404 on {m} {p}"
        for path_item in spec["paths"].values():
            for op in path_item.values():
                assert "Endpoint" not in op.get("summary", "")


def test_startup_auto_create_schema_false_after_migration(tmp_path: Path):
    db_file = tmp_path / "prod_boot.db"
    db_url = f"sqlite:///{db_file}"
    cfg = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(cfg, "head")

    app = create_app(
        Settings(database_url=db_url, auto_create_schema=False, auto_seed_categories=True)
    )
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        cats = client.get("/v1/categories").json()
        assert {c["category_code"] for c in cats} == {
            "gcid:cafe",
            "gcid:steak_house",
            "gcid:live_music_bar",
        }


def test_business_id_and_url_validation_derivation_and_filter(tmp_path: Path):
    with _make_client(tmp_path) as client:
        # 1. Invalid business_id / business_url rejected with 422 (atomic batch rollback)
        for bad_item in [
            {
                "business_id": "https://maps.google.com/place/abc",
                "business_name": "Cafe Biz Test",
                "location": "HCM",
                "raw_category": "Cafe",
                "text_original": CAFE_GOOD_EN,
            },
            {
                "business_id": "biz with space",
                "business_name": "Cafe Biz Test",
                "location": "HCM",
                "raw_category": "Cafe",
                "text_original": CAFE_GOOD_EN,
            },
            {
                "business_id": "ChIJ_bad_url",
                "business_url": "javascript:alert(1)",
                "business_name": "Cafe Biz Test",
                "location": "HCM",
                "raw_category": "Cafe",
                "text_original": CAFE_GOOD_EN,
            },
            {
                "business_id": "ChIJ_secret_key",
                "business_url": "https://www.google.com/maps/place/Test/?cid=123&api_key=SECRET",
                "business_name": "Cafe Biz Test",
                "location": "HCM",
                "raw_category": "Cafe",
                "text_original": CAFE_GOOD_EN,
            },
            {
                "business_id": "ChIJ_creds",
                "business_url": "https://user:pass@www.google.com/maps/place/Test/",
                "business_name": "Cafe Biz Test",
                "location": "HCM",
                "raw_category": "Cafe",
                "text_original": CAFE_GOOD_EN,
            },
        ]:
            resp = client.post("/v1/ingest/reviews", json={"items": [bad_item]})
            assert resp.status_code == 422, f"Expected 422 for {bad_item}, got {resp.status_code}"

        # 2. Tracking params stripped & place_id fallback to business_id
        ingest = client.post(
            "/v1/ingest/reviews",
            json={
                "items": [
                    {
                        "place_id": "ChIJ_workshop_01",
                        "business_url": (
                            "https://www.google.com/maps/place/The+Workshop/"
                            "?cid=999&utm_source=share&fbclid=abc#reviews"
                        ),
                        "business_name": "The Workshop Coffee",
                        "location": "HCM",
                        "raw_category": "Cafe",
                        "review_external_id": "ext_biz_1",
                        "text_original": CAFE_GOOD_EN,
                        "rating": 5,
                    },
                    {
                        "place_id": "ChIJ_other_02",
                        "business_id": "biz_custom_02",
                        "business_url": "https://maps.app.goo.gl/SampleCafe?gclid=xyz",
                        "business_name": "Cafe Khác",
                        "location": "HCM",
                        "raw_category": "Cafe",
                        "review_external_id": "ext_biz_2",
                        "text_original": CAFE_GOOD_VI,
                        "rating": 4,
                    },
                ]
            },
        )
        assert ingest.status_code == 200
        r1_id = ingest.json()["outcomes"][0]["raw_review_id"]
        r2_id = ingest.json()["outcomes"][1]["raw_review_id"]

        r1 = client.get(f"/v1/raw-reviews/{r1_id}").json()
        assert r1["business_id"] == "ChIJ_workshop_01"
        assert r1["business_url"] == "https://www.google.com/maps/place/The+Workshop/?cid=999"

        r2 = client.get(f"/v1/raw-reviews/{r2_id}").json()
        assert r2["business_id"] == "biz_custom_02"
        assert r2["business_url"] == "https://maps.app.goo.gl/SampleCafe"

        # 3. Filter raw-reviews by business_id
        filtered_rr = client.get("/v1/raw-reviews", params={"business_id": "ChIJ_workshop_01"}).json()
        assert [x["id"] for x in filtered_rr] == [r1_id]

        # 4. Scenario auto-derives business_id & business_url from linked review
        scn = client.post(
            "/v1/scenarios",
            json={
                "scenario_title": "Trải nghiệm cà phê có sẵn mã quán và đường dẫn",
                "business_name": "The Workshop Coffee",
                "primary_category_code": "gcid:cafe",
                "location": "HCM",
                "scenario_description": (
                    "Khách tìm quán cà phê ngon, bước lên cầu thang được nhân viên chào đón và đưa menu nhanh. "
                    "Đồ uống lên nhanh, hương vị ổn và mức giá hợp lý dù càng về sau càng đông."
                ),
                "sentiment": "positive",
                "raw_review_ids": [r1_id],
            },
        )
        assert scn.status_code == 201
        d = scn.json()
        assert d["source"]["business_id"] == "ChIJ_workshop_01"
        assert d["source"]["business_url"] == "https://www.google.com/maps/place/The+Workshop/?cid=999"
        assert d["linked_reviews"][0]["business_id"] == "ChIJ_workshop_01"
        assert (
            d["linked_reviews"][0]["business_url"]
            == "https://www.google.com/maps/place/The+Workshop/?cid=999"
        )

        # 5. Filter scenarios by business_id & PATCH update/null-clear
        filtered_scn = client.get("/v1/scenarios", params={"business_id": "ChIJ_workshop_01"}).json()
        assert [x["id"] for x in filtered_scn] == [d["id"]]

        patched = client.patch(
            f"/v1/scenarios/{d['id']}",
            json={
                "business_id": "biz_override_99",
                "business_url": "https://www.google.com/maps/place/Workshop+Updated/?utm_medium=cpc&cid=999",
            },
        )
        assert patched.status_code == 200
        assert patched.json()["source"]["business_id"] == "biz_override_99"
        assert (
            patched.json()["source"]["business_url"]
            == "https://www.google.com/maps/place/Workshop+Updated/?cid=999"
        )

        cleared = client.patch(
            f"/v1/scenarios/{d['id']}",
            json={"business_id": None, "business_url": None},
        )
        assert cleared.status_code == 200
        assert cleared.json()["source"]["business_id"] is None
        assert cleared.json()["source"]["business_url"] is None


def test_multilingual_ingest_and_translation_promotion_endpoint(tmp_path: Path):
    with _make_client(tmp_path) as client:
        ko_raw = (
            "가게를 못찾고 두리번거리면 워크숍커피라고 말씀해주신다. "
            "3층으로 계단 이용, 마시고 싶었던 블랜드는 품절이라고 함. 화장실 쾌적함."
        )
        de_raw = (
            "The Workshop Coffee in der Ngô Đức Kế im District 1 ist nicht nur für Specialty Coffee bekannt. "
            "Ich hatte ein warmes Croissant mit Rührei und einen guten Cold Brew im coolen Loftambiente im Obergeschoss. "
            "Fazit: sehr leckeres Frühstück und erstklassiger Kaffee."
        )
        ingest = client.post(
            "/v1/ingest/reviews",
            json={
                "items": [
                    {
                        "business_name": "The Workshop Coffee",
                        "place_id": "ChIJ_multi",
                        "location": "HCM",
                        "raw_category": "Cafe",
                        "review_external_id": "ko_1",
                        "text_original": ko_raw,
                        "rating": 2,
                    },
                    {
                        "business_name": "The Workshop Coffee",
                        "place_id": "ChIJ_multi",
                        "location": "HCM",
                        "raw_category": "Cafe",
                        "review_external_id": "de_1",
                        "text_original": de_raw,
                        "rating": 5,
                    },
                ]
            },
        )
        assert ingest.status_code == 200
        body = ingest.json()
        assert body["quarantined"] == 2
        ko_id = body["outcomes"][0]["raw_review_id"]
        de_id = body["outcomes"][1]["raw_review_id"]

        pending = client.get("/v1/raw-reviews", params={"translation_status": "pending"}).json()
        assert {r["id"] for r in pending} == {ko_id, de_id}
        assert {r["language"] for r in pending} == {"ko", "de"}

        # PII inside text_vi rejected with 422
        bad_tr = client.patch(
            f"/v1/raw-reviews/{ko_id}/translation",
            json={"text_vi": "Liên hệ 0901234567 hoặc https://bit.ly/spam để nhận voucher."},
        )
        assert bad_tr.status_code == 422

        # Valid Vietnamese translation promotes quarantined review -> accepted & closes quarantine entry
        ko_vi = (
            "Quán hơi khó tìm nên nhân viên chỉ lối lên tầng 3 bằng cầu thang. "
            "Món cà phê muốn thử đã hết nhưng chưa ghi trên menu, bù lại nhà vệ sinh sạch sẽ."
        )
        ok_tr = client.patch(f"/v1/raw-reviews/{ko_id}/translation", json={"text_vi": ko_vi})
        assert ok_tr.status_code == 200
        row = ok_tr.json()
        assert row["translation_status"] == "translated"
        assert row["text_vi"] == ko_vi
        assert row["text_original"] == ko_raw  # Original preserved untouched
        assert row["filter_status"] == "accepted"
        assert row["quality_score"] >= 50

        open_q = client.get("/v1/quarantine", params={"status": "open"}).json()
        assert [q["raw_review_id"] for q in open_q] == [de_id]

        # Can filter by translated text via q (accent-insensitive)
        found = client.get("/v1/raw-reviews", params={"q": "nha ve sinh sach se"}).json()
        assert [r["id"] for r in found] == [ko_id]

