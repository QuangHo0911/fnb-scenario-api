import importlib.util
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from fnb_scenario_api.config import Settings
from fnb_scenario_api.main import create_app
from fnb_scenario_api.scenario_candidates import (
    cluster_scenario_candidates,
    derive_review_sentiment,
    detect_theme,
    render_candidates_markdown,
)


def _load_cli():
    script_path = Path(__file__).resolve().parents[1] / "scripts" / "build_scenario_candidates.py"
    spec = importlib.util.spec_from_file_location("build_scenario_candidates", script_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_derive_sentiment_uses_sub_ratings_contrast():
    assert derive_review_sentiment(1, {}) == "negative"
    assert derive_review_sentiment(2, {"food": 5}) == "negative"
    assert derive_review_sentiment(3, {}) == "mixed"
    assert derive_review_sentiment(5, {"food": 5, "service": 5, "atmosphere": 5}) == "positive"
    # High overall rating with sharp low sub-rating reveals a mixed CX scenario
    assert derive_review_sentiment(5, {"food": 5, "service": 2, "atmosphere": 5}) == "mixed"
    assert derive_review_sentiment(4, {"food": 5, "service": 3, "atmosphere": 5}) == "mixed"
    assert derive_review_sentiment(None, {"food": 2, "service": 2}) == "negative"


def test_cluster_candidates_groups_prioritizes_and_renders_markdown():
    reviews = [
        {
            "id": "rev_1",
            "business_id": "ChIJ_1",
            "business_name": "Workshop Test",
            "business_url": "https://www.google.com/maps/place/Workshop/",
            "location": "HCM",
            "district": "Quận 1",
            "primary_category_code": "gcid:cafe",
            "rating": 3,
            "language": "vi",
            "quality_score": 82,
            "published_at": "2026-10-01T10:00:00+00:00",
            "detected_aspects": ["seating_flow", "ambience"],
            "detected_journey_stages": ["discovery", "seating"],
            "sub_ratings": {"atmosphere": 5, "service": 5, "food": 4},
            "review_attributes": {"meal_type": "Breakfast", "recommended_dishes": ["Iced Latte"]},
            "owner_response": None,
            "likes_count": 3,
            "text_vi": "Quán trên lầu 2 hơi khó tìm cầu thang, nhưng ngồi làm việc rất yên tĩnh và sáng.",
            "text_original": "Quán trên lầu 2 hơi khó tìm cầu thang, nhưng ngồi làm việc rất yên tĩnh và sáng.",
        },
        {
            "id": "rev_2",
            "business_id": "ChIJ_1",
            "business_name": "Workshop Test",
            "business_url": "https://www.google.com/maps/place/Workshop/",
            "location": "HCM",
            "district": "Quận 1",
            "primary_category_code": "gcid:cafe",
            "rating": 3,
            "language": "en",
            "quality_score": 75,
            "published_at": "2026-09-15T10:00:00+00:00",
            "detected_aspects": ["seating_flow"],
            "detected_journey_stages": ["discovery"],
            "sub_ratings": {"atmosphere": 4, "service": 4, "food": 4},
            "review_attributes": {"recommended_dishes": ["Iced Latte"]},
            "owner_response": {"text": "Thanks for the feedback!"},
            "likes_count": 1,
            "text_en": "Slightly hidden upstairs staircase, no elevator, but nice space once inside.",
            "text_original": "Slightly hidden upstairs staircase, no elevator, but nice space once inside.",
        },
        {
            "id": "rev_3",
            "business_id": "ChIJ_1",
            "business_name": "Workshop Test",
            "location": "HCM",
            "primary_category_code": "gcid:cafe",
            "rating": 1,
            "language": "vi",
            "quality_score": 88,
            "published_at": "2026-11-01T10:00:00+00:00",
            "detected_aspects": ["wait_time"],
            "detected_journey_stages": ["waiting"],
            "sub_ratings": {},
            "review_attributes": {},
            "owner_response": None,
            "likes_count": 0,
            "text_vi": "Chờ 35 phút chưa có cà phê, nhân viên quên đơn hàng.",
            "text_original": "Chờ 35 phút chưa có cà phê, nhân viên quên đơn hàng.",
        },
    ]

    theme_code, _ = detect_theme(reviews[0], "seating_flow")
    assert theme_code == "stairs_access"

    report = cluster_scenario_candidates(reviews, min_group_size=2, max_examples=5)
    assert report["total_input_reviews"] == 3
    assert report["total_candidates"] == 1
    assert report["clustered_reviews"] == 2
    assert report["skipped_small_groups"] == 1
    assert report["skipped_small_reviews"] == 1

    cand = report["candidates"][0]
    assert cand["candidate_id"] == "cand_001"
    assert cand["theme_code"] == "stairs_access"
    assert cand["has_owner_response_count"] == 1
    # Owner-response review ranks first in sample_reviews
    assert cand["sample_reviews"][0]["raw_review_id"] == "rev_2"
    assert cand["ready_for_post_payload"]["scenario_description"] == ""
    assert cand["common_attributes"]["recommended_dishes"] == {"Iced Latte": 2}

    md = render_candidates_markdown(report)
    assert "cand_001" in md
    assert "chưa ghi" in md

    with pytest.raises(ValueError, match="min_group_size"):
        cluster_scenario_candidates(reviews, min_group_size=0)


def test_build_scenario_candidates_cli_read_only(tmp_path: Path):
    db_file = tmp_path / "cand_test.db"
    db_url = f"sqlite:///{db_file}"
    app = create_app(Settings(database_url=db_url, auto_create_schema=True, auto_seed_categories=True))
    with TestClient(app) as client:
        ing = client.post(
            "/v1/ingest/reviews",
            json={
                "items": [
                    {
                        "business_name": "Workshop CLI",
                        "business_id": "ChIJ_cli_1",
                        "place_id": "ChIJ_cli_1",
                        "location": "HCM",
                        "raw_category": "Cafe",
                        "review_external_id": "gmr_11111111111111111111111111111111",
                        "text_original": (
                            "Quán nằm trên lầu 2 cầu thang hơi khó tìm nhưng không gian yên tĩnh, "
                            "ánh sáng tự nhiên nhiều và phù hợp làm việc laptop cả buổi sáng."
                        ),
                        "rating": 5,
                    },
                    {
                        "business_name": "Workshop CLI",
                        "business_id": "ChIJ_cli_1",
                        "place_id": "ChIJ_cli_1",
                        "location": "HCM",
                        "raw_category": "Cafe",
                        "review_external_id": "gmr_22222222222222222222222222222222",
                        "text_original": (
                            "Cầu thang lên quán khá dốc lúc đầu, bù lại chỗ ngồi rộng rãi, "
                            "ánh sáng tự nhiên đẹp và rất hợp làm việc laptop buổi chiều."
                        ),
                        "rating": 4,
                    },
                ],
                "max_age_days": None,
            },
        )
        assert ing.status_code == 200
        assert ing.json()["accepted"] == 2

    out_json = tmp_path / "candidates.json"
    out_md = tmp_path / "candidates.md"
    cli = _load_cli()
    rc = cli.main(
        [
            "--db-url",
            db_url,
            "--business-id",
            "ChIJ_cli_1",
            "--min-group-size",
            "2",
            "--output-json",
            str(out_json),
            "--output-md",
            str(out_md),
        ]
    )
    assert rc == 0
    data = json.loads(out_json.read_text(encoding="utf-8"))
    assert data["total_candidates"] == 1
    assert out_md.exists()

    # Must stay strictly read-only (zero scenarios created)
    with TestClient(app) as client:
        assert client.get("/v1/scenarios").json() == []


def test_detect_theme_fixes_homographs_upstairs_context_and_negation():
    # 1. Vietnamese 'bàn' (table) and 'không gian' (space) must NOT collide with 'bẩn'/'gián'
    chair_rev = {
        "rating": 2,
        "text_vi": "Cà phê tạm được nhưng ghế cứng không có tựa lưng, bàn cao ngồi rất đau lưng.",
    }
    assert detect_theme(chair_rev, "seating_flow")[0] == "seating_comfort"

    space_rev = {
        "rating": 5,
        "text_vi": "Không gian rộng rãi, bàn dài thoáng đãng, rất đáng quay lại.",
    }
    assert detect_theme(space_rev, "ambience")[0] != "hygiene_restroom_ac"

    # Real dirty/cockroach mention still matches hygiene_restroom_ac
    dirty_rev = {"rating": 1, "text_vi": "Nhà vệ sinh bẩn và có gián dưới gầm ghế."}
    assert detect_theme(dirty_rev, "hygiene")[0] == "hygiene_restroom_ac"

    # 2. Positive review mentioning upstairs stairs + workspace routes to work_study_friendly,
    #    not "hard to find"
    upstairs_work = {
        "rating": 5,
        "text_vi": "Đi cầu thang lên lầu 2, không gian yên tĩnh rất hợp làm việc với laptop và có ổ cắm.",
    }
    assert detect_theme(upstairs_work, "seating_flow")[0] == "work_study_friendly"

    # Positive review mentioning only upstairs loft atmosphere gets upstairs_loft_space
    upstairs_only = {
        "rating": 5,
        "text_vi": "Quán nằm ở tầng 2 tòa nhà cũ, đi qua cầu thang gỗ rất hoài niệm.",
    }
    assert detect_theme(upstairs_only, "ambience")[0] == "upstairs_loft_space"

    # Mixed/negative review mentioning stairs / hard to find still matches stairs_access
    hard_to_find = {
        "rating": 2,
        "text_vi": "Quán rất khó tìm, không có thang máy và không có biển chỉ dẫn rõ ràng.",
    }
    assert detect_theme(hard_to_find, "seating_flow")[0] == "stairs_access"

    # 3. Negation & mild caveat phrases must NOT trigger slow/crowded/expensive themes
    no_wait = {
        "rating": 5,
        "text_vi": "Không phải chờ lâu chút nào, cà phê pour over pha rất ngon.",
    }
    assert detect_theme(no_wait, "beverage")[0] == "specialty_coffee_craft"

    mild_busy = {
        "rating": 5,
        "text_en": "Great specialty coffee with pour over selection; it gets busier as the day progresses.",
    }
    assert detect_theme(mild_busy, "beverage")[0] == "specialty_coffee_craft"

    pricey_worth = {
        "rating": 5,
        "text_en": "A bit pricey for Saigon, but the cappuccino was delicious and totally worth it.",
    }
    assert detect_theme(pricey_worth, "pricing_value")[0] == "specialty_coffee_craft"
