import importlib.util
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from fnb_scenario_api.adapters.google_maps import GoogleMapsReviewAdapter
from fnb_scenario_api.config import Settings
from fnb_scenario_api.main import create_app
from fnb_scenario_api.schemas import RawReviewIngestItem


def _make_client(tmp_path: Path) -> TestClient:
    cfg = Settings(
        database_url=f"sqlite:///{tmp_path / 'v2_test.db'}",
        auto_create_schema=True,
        auto_seed_categories=True,
    )
    return TestClient(create_app(cfg))


def _load_converter():
    script_path = Path(__file__).resolve().parents[1] / "scripts" / "convert_google_reviews_cli.py"
    spec = importlib.util.spec_from_file_location("convert_google_reviews_cli", script_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _sample_v2_records() -> list[dict]:
    return [
        {
            "schema_version": 2,
            "review_id": "raw_id_en_1",
            "place_id": "0x31752f46a0eb2777:0x7b06383e4fde6eda",
            "author": "SHOULD BE DROPPED",
            "profile_url": "https://www.google.com/maps/contrib/999",
            "profile_picture": "https://lh3.googleusercontent.com/avatar.png",
            "author_review_count": 42,
            "author_is_local_guide": True,
            "rating": 5.0,
            "review_text": {
                "en": (
                    "Enjoy a great breakfast here with Eggs Benedict and salted iced coffee. "
                    "Staff were attentive and seating felt spacious, though prices are slightly high."
                )
            },
            "original_language": "en",
            "review_date": "2026-12-30T04:33:44+00:00",
            "review_updated_date": "2026-12-30T06:00:00+00:00",
            "likes": 4,
            "views": 120,
            "user_images": ["https://img.example/1.jpg", "https://img.example/2.jpg"],
            "sub_ratings": {"food": 5, "service": 5, "atmosphere": 4},
            "review_attributes": {
                "food": 5,
                "meal_type": "Breakfast",
                "price_per_person": "₫200–300K",
                "wait_time": "No wait",
                "noise_level": "Quiet, easy to talk",
                "recommended_dishes": ["Eggs Benedict", "Salted Coffee"],
                "tips_topics": ["Wheelchair accessibility"],
                "author_name": "Nested PII Must Drop",
            },
            "owner_responses": {
                "en": {
                    "text": "Thank you! Visit https://spam.example or call 0901234567.",
                    "date": "2026-12-30T07:00:00+00:00",
                },
                "vi": {
                    "text": "Cảm ơn bạn đã ghé quán và chia sẻ trải nghiệm!",
                    "date": "2026-12-30T07:05:00+00:00",
                },
            },
        },
        {
            "schema_version": 2,
            "review_id": "raw_id_ko_1",
            "place_id": "0x31752f46a0eb2777:0x7b06383e4fde6eda",
            "author": "DROP ME TOO",
            "author_is_local_guide": False,
            "rating": 4.0,
            "review_text": {
                "ko": "조용하고 작업하기 좋은 카페입니다. 커피 맛이 깔끔하고 직원들이 친절했습니다.",
                "en": "Quiet cafe great for working. Clean coffee taste and friendly staff.",
            },
            "original_language": "ko",
            "review_date": "2024-05-10T10:00:00+00:00",
            "review_updated_date": "2024-05-10T10:00:00+00:00",
            "likes": 1,
            "views": None,
            "user_images": [],
            "sub_ratings": {"food": 4, "service": 5, "atmosphere": 5},
            "review_attributes": {
                "meal_type": "Brunch",
                "price_per_person": "₫100–200K",
                "recommended_dishes": ["eggs benedict"],
            },
            "owner_responses": {},
        },
        {
            "schema_version": 2,
            "review_id": "raw_id_vi_1",
            "place_id": "0x31752f46a0eb2777:0x7b06383e4fde6eda",
            "author": "DROP VI",
            "author_is_local_guide": True,
            "rating": 2.0,
            "review_text": {
                "vi": (
                    "Đồ uống ổn nhưng phục vụ quá chậm, mình chờ 25 phút mới có ly cà phê. "
                    "Không gian trên lầu khá ồn vào cuối tuần và giá hơi cao."
                )
            },
            "original_language": "vi",
            "review_date": "2025-08-01T08:00:00+00:00",
            "review_updated_date": "2025-08-01T08:00:00+00:00",
            "likes": 2,
            "views": 50,
            "user_images": ["https://img.example/3.jpg"],
            "sub_ratings": {"food": 4, "service": 2, "atmosphere": 2},
            "review_attributes": {
                "wait_time": "10-30 min",
                "noise_level": "Loud, but you can still talk",
                "tips_topics": ["wheelchair accessibility"],
            },
            "owner_responses": {},
        },
        {
            "schema_version": 2,
            "review_id": "raw_id_empty",
            "place_id": "0x31752f46a0eb2777:0x7b06383e4fde6eda",
            "author": "DROP EMPTY",
            "author_is_local_guide": True,
            "rating": 5.0,
            "review_text": {},
            "original_language": None,
            "review_date": "2026-12-29T10:00:00+00:00",
            "review_updated_date": "2026-12-29T10:00:00+00:00",
            "likes": 0,
            "views": None,
            "user_images": [],
            "sub_ratings": {},
            "review_attributes": {},
            "owner_responses": {},
        },
    ]


def test_adapter_v2_preserves_enrichment_and_drops_pii():
    adapter = GoogleMapsReviewAdapter(
        place_defaults={
            "business_name": "The Workshop Coffee",
            "place_id": "ChIJdyfroEYvdTER2m7eTz44Bns",
            "business_id": "ChIJdyfroEYvdTER2m7eTz44Bns",
            "location": "HCM",
            "raw_category": "Cafe",
        }
    )
    recs = _sample_v2_records()
    item_en = adapter.to_ingest_item(recs[0])
    assert item_en.business_id == "ChIJdyfroEYvdTER2m7eTz44Bns"
    assert item_en.place_id == "ChIJdyfroEYvdTER2m7eTz44Bns"
    assert item_en.source_place_id == "0x31752f46a0eb2777:0x7b06383e4fde6eda"
    assert item_en.rating == 5
    assert item_en.original_language_raw == "en"
    assert item_en.text_en == item_en.text_original
    assert item_en.review_external_id is not None and item_en.review_external_id.startswith("gmr_")
    assert "raw_id_en_1" not in item_en.review_external_id
    assert item_en.is_local_guide is True
    assert item_en.sub_ratings == {"food": 5, "service": 5, "atmosphere": 4}
    assert "food" not in item_en.review_attributes  # deduped against sub_ratings
    assert "author_name" not in item_en.review_attributes
    assert item_en.likes_count == 4
    assert item_en.views_count == 120
    assert item_en.image_count == 2
    assert item_en.owner_response is not None
    assert item_en.owner_response.language == "vi"  # prefers Vietnamese when both exist
    assert "en" in item_en.owner_response.translations

    # Korean record carries bundled English translation and leaves text_vi pending
    item_ko = adapter.to_ingest_item(recs[1])
    assert item_ko.original_language_raw == "ko"
    assert item_ko.text_en == "Quiet cafe great for working. Clean coffee taste and friendly staff."
    assert item_ko.text_vi is None
    assert item_ko.is_local_guide is False

    # Native Vietnamese leaves text_vi None so ingestion marks translation_status='not_needed'
    item_vi = adapter.to_ingest_item(recs[2])
    assert item_vi.original_language_raw == "vi"
    assert item_vi.text_vi is None
    assert item_vi.rating == 2

    # Schema validation rejects bool/out-of-range sub_ratings and raw author_is_local_guide
    with pytest.raises(ValidationError):
        RawReviewIngestItem(
            business_name="Cafe",
            location="HCM",
            raw_category="Cafe",
            text_original="Sample",
            sub_ratings={"food": 6},
        )
    with pytest.raises(ValidationError):
        RawReviewIngestItem(
            business_name="Cafe",
            location="HCM",
            raw_category="Cafe",
            text_original="Sample",
            sub_ratings={"food": True},  # type: ignore[dict-item]
        )
    with pytest.raises(ValidationError, match="author_is_local_guide"):
        RawReviewIngestItem(
            business_name="Cafe",
            location="HCM",
            raw_category="Cafe",
            text_original="Sample",
            author_is_local_guide=True,  # type: ignore[call-arg]
        )


def test_converter_filters_and_business_summary_end_to_end(tmp_path: Path):
    converter = _load_converter()
    raw_file = tmp_path / "raw_v2.json"
    raw_file.write_text(json.dumps(_sample_v2_records(), ensure_ascii=False), encoding="utf-8")
    out_file = tmp_path / "clean_v2.json"
    place_meta = {
        "business_name": "The Workshop Coffee",
        "place_id": "ChIJdyfroEYvdTER2m7eTz44Bns",
        "business_id": "ChIJdyfroEYvdTER2m7eTz44Bns",
        "source_place_id": "0x31752f46a0eb2777:0x7b06383e4fde6eda",
        "business_url": "https://www.google.com/maps/place/The+Workshop+Coffee/",
        "location": "HCM",
        "district": "Quận 1",
        "raw_category": "Cafe",
    }
    meta_file = tmp_path / "meta.json"
    meta_file.write_text(json.dumps(place_meta, ensure_ascii=False), encoding="utf-8")

    rc = converter.main(["--input", str(raw_file), "--output", str(out_file), "--place-meta", str(meta_file)])
    assert rc == 0
    snapshot = json.loads(out_file.read_text(encoding="utf-8"))
    assert snapshot["conversion_stats"] == {
        "total_input": 4,
        "written": 3,
        "skipped_empty_text": 1,
        "skip_empty_text": True,
    }
    raw_text = out_file.read_text(encoding="utf-8")
    for leak in ("SHOULD BE DROPPED", "DROP ME TOO", "contrib/999", "avatar.png", "raw_id_en_1"):
        assert leak not in raw_text

    # Ingest via API with max_age_days=None so 2024 review is kept
    adapter = GoogleMapsReviewAdapter(place_defaults=snapshot["place"])
    items = [adapter.to_ingest_item(r).model_dump(mode="json") for r in snapshot["reviews"]]
    with _make_client(tmp_path) as client:
        resp = client.post("/v1/ingest/reviews", json={"items": items, "max_age_days": None})
        assert resp.status_code == 200
        body = resp.json()
        assert body["total"] == 3
        assert body["accepted"] == 1  # native vi accepted directly
        assert body["quarantined"] == 1  # ko pending Vietnamese translation
        assert body["rejected"] == 1  # concise en fixture below min_score=50

        # Owner response PII in EN translation must be redacted
        has_or = client.get("/v1/raw-reviews", params={"has_owner_response": True}).json()
        assert len(has_or) == 1
        en_reply = has_or[0]["owner_response"]["translations"]["en"]["text"]
        assert "0901234567" not in en_reply
        assert "spam.example" not in en_reply
        assert "[REDACTED_" in en_reply

        # New filters
        assert len(client.get("/v1/raw-reviews", params={"has_text_en": True}).json()) == 2
        assert len(client.get("/v1/raw-reviews", params={"has_sub_ratings": True}).json()) == 3
        assert len(client.get("/v1/raw-reviews", params={"has_attributes": True}).json()) == 3
        assert len(client.get("/v1/raw-reviews", params={"is_local_guide": True}).json()) == 2
        assert len(client.get("/v1/raw-reviews", params={"min_likes": 2}).json()) == 2
        assert len(client.get("/v1/raw-reviews", params={"min_images": 2}).json()) == 1
        assert (
            len(
                client.get(
                    "/v1/raw-reviews",
                    params={"published_from": "2025-01-01T00:00:00Z"},
                ).json()
            )
            == 2
        )

        # Business summary endpoint
        bid = "ChIJdyfroEYvdTER2m7eTz44Bns"
        s_all = client.get(f"/v1/businesses/{bid}/summary").json()
        assert s_all["total_reviews"] == 3
        assert s_all["source_place_ids"] == ["0x31752f46a0eb2777:0x7b06383e4fde6eda"]
        assert s_all["avg_rating"] == round((5 + 4 + 2) / 3, 3)
        assert s_all["star_distribution"] == {"1": 0, "2": 1, "3": 0, "4": 1, "5": 1}
        assert s_all["reviews_by_year"] == {"2024": 1, "2025": 1, "2026": 1}
        assert s_all["sub_ratings_avg"] == {
            "atmosphere": round((4 + 5 + 2) / 3, 3),
            "food": round((5 + 4 + 4) / 3, 3),
            "service": round((5 + 5 + 2) / 3, 3),
        }
        assert s_all["with_owner_response_count"] == 1
        assert s_all["with_images_count"] == 2
        assert s_all["total_images_count"] == 3
        assert s_all["total_likes"] == 7
        assert s_all["edited_reviews_count"] == 1
        assert s_all["local_guide_count"] == 2
        assert s_all["top_recommended_dishes"][0] == {"name": "Eggs Benedict", "count": 2}
        assert s_all["top_tips_topics"][0] == {"topic": "Wheelchair accessibility", "count": 2}

        # Filtered summary by date
        s_recent = client.get(
            f"/v1/businesses/{bid}/summary",
            params={"published_from": "2025-01-01T00:00:00Z"},
        ).json()
        assert s_recent["total_reviews"] == 2
        assert s_recent["reviews_by_year"] == {"2025": 1, "2026": 1}

        assert client.get("/v1/businesses/ChIJ_missing/summary").status_code == 404

        # Hashed gmr_<32 hex> IDs containing phone-like digit substrings must not false-positive HG-SCN-03
        fp_resp = client.post(
            "/v1/ingest/reviews",
            json={
                "items": [
                    {
                        "business_name": "The Workshop Coffee",
                        "business_id": bid,
                        "place_id": bid,
                        "location": "HCM",
                        "raw_category": "Cafe",
                        "review_external_id": "gmr_a0318127577e5b7661afc4f3412628d4",
                        "text_original": (
                            "Đồ uống ổn nhưng phục vụ quá chậm, mình chờ 25 phút mới có ly cà phê. "
                            "Không gian trên lầu khá ồn vào cuối tuần và giá hơi cao."
                        ),
                        "rating": 5,
                    }
                ],
                "max_age_days": None,
            },
        )
        assert fp_resp.status_code == 200
        assert fp_resp.json()["accepted"] == 1

        # Non-hash external IDs containing phone numbers must still be rejected
        bad_ext = client.post(
            "/v1/ingest/reviews",
            json={
                "items": [
                    {
                        "business_name": "The Workshop Coffee",
                        "business_id": bid,
                        "location": "HCM",
                        "raw_category": "Cafe",
                        "review_external_id": "user_0901234567",
                        "text_original": "Đồ uống ngon và phục vụ rất tốt.",
                        "rating": 5,
                    }
                ]
            },
        )
        assert bad_ext.status_code == 422
