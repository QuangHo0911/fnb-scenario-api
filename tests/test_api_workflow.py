from pathlib import Path

from fastapi.testclient import TestClient

from fnb_scenario_api.config import Settings
from fnb_scenario_api.main import create_app

CAFE_MIXED_EN = (
    "The food is really bad, do not recommend you come to this place. "
    "The rotational coffee specials are interesting, e.g. the milk wash rooibos tea, "
    "but not to everyone’s palate. "
    "The service was attentive, he could give recommendations upon request. "
    "The pesto chicken was dry, lemon ricotta pancake was moist and soggy within, "
    "the pork sausage tasted like Taiwan sausage. "
    "Generally, would not recommend coming again."
)

CAFE_JOURNEY_EN = (
    "I visited the workshop for the need of good coffee and randomly found this place. "
    "Walked up the staircase and greeted by their staff who will seat you and bring over menus. "
    "My orders were quick and they tasted good. "
    "Good price for a place like this and it does get busier as the day progressed."
)

BAR_LOUD_VI = (
    "Nhóm mình ghé quán bar nhạc sống ở quận 1 tối thứ bảy để nghe ban nhạc acoustic. "
    "Nhân viên chào đón lịch sự và xếp bàn nhanh, nhưng từ 21h âm thanh loa quá ồn khiến gọi món rất khó. "
    "Thời gian chờ tính tiền gần 20 phút dù đã nhắc hai lần, giá đồ uống ở mức cao nhưng không gian khá đẹp."
)

IZAKAYA_VI = (
    "Mình tình cờ ghé quán izakaya này buổi tối cuối tuần vì thèm đồ nướng kiểu Nhật. "
    "Bước vào quán nhân viên chào đón nhiệt tình, đưa menu và gợi ý món xiên nướng rất kỹ. "
    "Đồ ăn lên hơi chậm vào giờ cao điểm nhưng thịt nướng tươi, vị đậm đà và giá hợp lý, chắc chắn sẽ quay lại."
)


def _make_client(tmp_path: Path) -> TestClient:
    db_path = tmp_path / "api_test.db"
    cfg = Settings(
        database_url=f"sqlite:///{db_path}",
        auto_create_schema=True,
        auto_seed_categories=True,
    )
    app = create_app(cfg)
    return TestClient(app)


def test_full_two_layer_workflow(tmp_path: Path):
    with _make_client(tmp_path) as client:
        # 1. Health & 3 starter core VN categories
        r = client.get("/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"

        cats = client.get("/v1/categories").json()
        assert {c["category_code"] for c in cats} == {
            "gcid:cafe",
            "gcid:live_music_bar",
            "gcid:steak_house",
        }

        # 2. Preview score stateless endpoint
        preview = client.post("/v1/raw-reviews/preview-score", json={"text_original": CAFE_MIXED_EN})
        assert preview.status_code == 200
        assert preview.json()["accepted"] is True
        assert preview.json()["quality_score"] >= 60

        # 3. Ingest batch: 2 accepted cafe, 1 accepted live music bar, 1 rejected short, 1 quarantined unknown, 1 duplicate
        ingest = client.post(
            "/v1/ingest/reviews",
            json={
                "items": [
                    {
                        "business_name": "Cafe Thử Nghiệm 1",
                        "location": "HCM",
                        "district": "Quận 1",
                        "raw_category": "Coffee shop",
                        "raw_secondary_categories": ["Cafe"],
                        "review_external_id": "gmap_001",
                        "text_original": CAFE_MIXED_EN,
                        "rating": 2,
                    },
                    {
                        "business_name": "Cafe Thử Nghiệm 1",
                        "location": "HCM",
                        "district": "Quận 1",
                        "raw_category": "Cafe",
                        "review_external_id": "gmap_002",
                        "text_original": CAFE_JOURNEY_EN,
                        "rating": 5,
                    },
                    {
                        "business_name": "Live Music Bar Mẫu",
                        "location": "HCM",
                        "raw_category": "Quán bar nhạc sống",
                        "review_external_id": "gmap_003",
                        "text_original": BAR_LOUD_VI,
                        "rating": 3,
                    },
                    {
                        "business_name": "Quán Ngắn",
                        "location": "HAN",
                        "raw_category": "Steak house",
                        "review_external_id": "gmap_004",
                        "text_original": "Ngon lắm ok!",
                        "rating": 5,
                    },
                    {
                        "business_name": "Izakaya Mẫu",
                        "location": "DAD",
                        "raw_category": "Izakaya restaurant",
                        "review_external_id": "gmap_005",
                        "text_original": IZAKAYA_VI,
                        "rating": 4,
                    },
                    {
                        "business_name": "Cafe Thử Nghiệm 1",
                        "location": "HCM",
                        "raw_category": "Coffee shop",
                        "review_external_id": "gmap_001",
                        "text_original": CAFE_MIXED_EN,
                        "rating": 2,
                    },
                ]
            },
        )
        assert ingest.status_code == 200
        body = ingest.json()
        assert body["total"] == 6
        assert body["accepted"] == 3
        assert body["rejected"] == 1
        assert body["quarantined"] == 1
        assert body["duplicates"] == 1

        rev1_id = body["outcomes"][0]["raw_review_id"]
        rev2_id = body["outcomes"][1]["raw_review_id"]
        rev_short_id = body["outcomes"][3]["raw_review_id"]
        rev_izakaya_id = body["outcomes"][4]["raw_review_id"]

        # 4. Quarantine summary -> create category -> approve mapping -> reprocess
        summary = client.get("/v1/quarantine/summary").json()
        assert len(summary) == 1
        assert summary[0]["raw_category"] == "Izakaya restaurant"
        assert summary[0]["open_count"] == 1
        mapping_id = summary[0]["mapping_id"]

        # Cannot create scenario from quarantined or rejected review (HG-SCN-04)
        bad_scn = client.post(
            "/v1/scenarios",
            json={
                "scenario_title": "Kịch bản thử từ review chưa duyệt",
                "business_name": "Izakaya Mẫu",
                "primary_category_code": "gcid:cafe",
                "location": "DAD",
                "scenario_description": (
                    "Khách nhận xét món ăn lên hơi chậm vào giờ cao điểm cuối tuần nhưng chất lượng thịt tươi. "
                    "Nhân viên nhiệt tình tư vấn món nên tổng thể vẫn tích cực."
                ),
                "sentiment": "mixed",
                "raw_review_ids": [rev_izakaya_id],
            },
        )
        assert bad_scn.status_code == 422

        bad_scn2 = client.post(
            "/v1/scenarios",
            json={
                "scenario_title": "Kịch bản thử từ review bị loại",
                "business_name": "Quán Ngắn",
                "primary_category_code": "gcid:steak_house",
                "location": "HAN",
                "scenario_description": (
                    "Khách chỉ khen chung chung không có thông tin cụ thể về món ăn hay trải nghiệm. "
                    "Review này phải bị chặn ở cổng kiểm tra liên kết Lớp 1."
                ),
                "sentiment": "positive",
                "raw_review_ids": [rev_short_id],
            },
        )
        assert bad_scn2.status_code == 422

        created_cat = client.post(
            "/v1/categories",
            json={
                "category_code": "gcid:izakaya_restaurant",
                "name_en": "Izakaya restaurant",
                "name_vi": "Quán nhậu kiểu Nhật",
                "places_api_type": "japanese_restaurant",
            },
        )
        assert created_cat.status_code == 201

        approved = client.patch(
            f"/v1/category-mappings/{mapping_id}",
            json={"status": "approved", "category_code": "gcid:izakaya_restaurant"},
        )
        assert approved.status_code == 200

        reproc = client.post("/v1/quarantine/reprocess", json={"mapping_id": mapping_id})
        assert reproc.status_code == 200
        assert reproc.json()["resolved_accepted"] == 1
        assert client.get("/v1/quarantine/summary").json() == []

        izakaya_rev = client.get(f"/v1/raw-reviews/{rev_izakaya_id}").json()
        assert izakaya_rev["filter_status"] == "accepted"
        assert izakaya_rev["primary_category_code"] == "gcid:izakaya_restaurant"

        # 5. Create 1-1 scenario (Vietnamese normalized)
        scn_1 = client.post(
            "/v1/scenarios",
            json={
                "scenario_title": "Phục vụ tận tình nhưng món mặn & bánh chưa đạt kỳ vọng",
                "business_name": "Cafe Thử Nghiệm 1",
                "primary_category_code": "gcid:cafe",
                "location": "HCM",
                "district": "Quận 1",
                "scenario_description": (
                    "Khách đánh giá đồ ăn tệ và không khuyến nghị quay lại dù cà phê theo mùa khá thú vị nhưng kén vị. "
                    "Nhân viên phục vụ chu đáo, chủ động gợi ý món khi được hỏi. "
                    "Tuy nhiên gà pesto bị khô, bánh pancake bị ẩm nhão bên trong và xúc xích heo có vị lạ."
                ),
                "sentiment": "mixed",
                "highlights": {
                    "likes": ["Nhân viên chu đáo, biết gợi ý món", "Cà phê theo mùa thú vị"],
                    "dislikes": ["Gà pesto khô", "Bánh pancake ẩm nhão"],
                },
                "raw_review_ids": [rev1_id],
            },
        )
        assert scn_1.status_code == 201
        d1 = scn_1.json()
        assert d1["source"]["review_count_used"] == 1
        assert d1["source"]["is_synthesized"] is False
        assert d1["rating_avg"] == 2.0
        assert len(d1["linked_reviews"]) == 1

        # 6. Create N-1 synthesized scenario linked to 2 cafe reviews
        scn_2 = client.post(
            "/v1/scenarios",
            json={
                "scenario_title": "Trải nghiệm cà phê trái chiều giữa chất lượng đồ uống và món ăn",
                "business_name": "Cafe Thử Nghiệm 1",
                "primary_category_code": "gcid:cafe",
                "location": "HCM",
                "scenario_description": (
                    "Tổng hợp hai lượt ghé cho thấy quy trình đón tiếp từ cầu thang, xếp chỗ đến đưa menu đều thân thiện và nhanh gọn. "
                    "Tuy nhiên phản hồi về món ăn phân hóa mạnh: đồ uống cà phê ổn và giá hợp lý, còn các món mặn và bánh chưa ổn định."
                ),
                "sentiment": "mixed",
                "review_links": [
                    {"raw_review_id": rev1_id, "role": "contrast"},
                    {"raw_review_id": rev2_id, "role": "primary"},
                ],
            },
        )
        assert scn_2.status_code == 201
        d2 = scn_2.json()
        assert d2["source"]["review_count_used"] == 2
        assert d2["source"]["is_synthesized"] is True
        assert d2["rating_avg"] == 3.5
        assert len(d2["linked_reviews"]) == 2

        # 7. Filter accent-insensitive Vietnamese search + synthesized filter
        search = client.get("/v1/scenarios", params={"location": "HCM", "q": "phan hoa manh"})
        assert search.status_code == 200
        assert len(search.json()) == 1
        assert search.json()[0]["id"] == d2["id"]

        # 8. Bulk-import Phase 2 hook idempotency
        bulk = client.post(
            "/v1/categories/bulk-import",
            json={
                "items": [
                    {
                        "category_code": "gcid:seafood_restaurant",
                        "name_en": "Seafood restaurant",
                        "name_vi": "Nhà hàng hải sản",
                        "places_api_type": "seafood_restaurant",
                        "source": "gbp_bulk_import",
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
        assert bulk.json()["created"] == 1
        assert bulk.json()["updated"] == 1

        # 9. Reject PII field at API boundary with 422
        pii_resp = client.post(
            "/v1/ingest/reviews",
            json={
                "items": [
                    {
                        "business_name": "Cafe Thử Nghiệm 1",
                        "location": "HCM",
                        "raw_category": "Cafe",
                        "text_original": CAFE_JOURNEY_EN,
                        "author_name": "Hidden Name",
                    }
                ]
            },
        )
        assert pii_resp.status_code == 422
