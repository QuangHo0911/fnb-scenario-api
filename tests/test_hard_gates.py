import pytest
from pydantic import ValidationError

from fnb_scenario_api.enums import LocationCode, MappingStatus, Sentiment
from fnb_scenario_api.hard_gates import (
    HardGateError,
    validate_business_name,
    validate_category_code,
    validate_highlights,
    validate_no_pii_text,
    validate_raw_review_ids,
    validate_scenario_description,
    validate_scenario_title,
    validate_secondary_categories,
)
from fnb_scenario_api.schemas import (
    CategoryBulkImportItem,
    CategoryBulkImportRequest,
    CategoryCreate,
    CategoryMappingUpdate,
    CategoryUpdate,
    IngestReviewsRequest,
    OwnerResponseEntry,
    OwnerResponsePayload,
    PreviewScoreRequest,
    QuarantineReprocessRequest,
    RawReviewIngestItem,
    ScenarioCreate,
    ScenarioHighlights,
    ScenarioReviewLinkInput,
    ScenarioUpdate,
)


def test_category_code_and_secondary_limits():
    assert validate_category_code(" GCID:Steak_House ") == "gcid:steak_house"
    for bad in ("steak_house", "gcid:123", "gcid:__", "gcid:" + "a" * 100):
        with pytest.raises(HardGateError) as exc:
            validate_category_code(bad)
        assert exc.value.gate_id == "HG-CAT-01"

    # CHK2-12: case duplicates dedupe before checking max 9.
    deduped_9 = validate_secondary_categories(
        ["gcid:cafe", "GCID:cafe", *[f"gcid:cat_{i}" for i in range(8)]]
    )
    assert len(deduped_9) == 9

    with pytest.raises(HardGateError) as exc2:
        validate_secondary_categories([f"gcid:cat_{i}" for i in range(10)])
    assert exc2.value.gate_id == "HG-CAT-02"


def test_scenario_gates():
    assert validate_scenario_title("  Phục vụ tốt nhưng món mặn chưa đạt  ") == "Phục vụ tốt nhưng món mặn chưa đạt"
    for bad_title in ("TBD", "Không có", "\u200b" * 6, "......", "TBD - update later"):
        with pytest.raises(HardGateError) as exc:
            validate_scenario_title(bad_title)
        assert exc.value.gate_id == "HG-SCN-01"

    for bad_biz in ("N/A", "không có", "\u200b", "..."):
        with pytest.raises(HardGateError) as exc2:
            validate_business_name(bad_biz)
        assert exc2.value.gate_id == "HG-SCN-02"

    # CHK2-03 & CHK2-05: shared PII/URL detector on title, business_name, highlights, description.
    for pii_str in (
        "Cafe h\u200bttps://evil.com/a",
        "Call 090\u200b1234567 today",
        "Mail me\u200b@domain.com",
        "Check bit.ly/promo123",
        "Check tinyurl.com/promo123",
        "Join t.me/fnb_vn",
        "Chat zalo.me/quancafe",
        "Call +84 (0) 912 345 678",
        "Mail support [at] example [dot] com",
    ):
        with pytest.raises(HardGateError) as pexc:
            validate_scenario_title(f"Cafe title {pii_str}")
        assert pexc.value.gate_id == "HG-SCN-03"

        with pytest.raises(HardGateError) as pexc2:
            validate_scenario_description(
                "Khách đánh giá nhân viên phục vụ chu đáo và lên món nhanh chóng tại chi nhánh trung tâm. "
                f"Tuy nhiên chi tiết tại {pii_str} cần kiểm tra lại."
            )
        assert pexc2.value.gate_id == "HG-SCN-03"

    with pytest.raises(HardGateError):
        validate_business_name("Cafe 0901234567")
    with pytest.raises(HardGateError):
        validate_highlights(["Gọi 0901234567"], [])
    with pytest.raises(HardGateError):
        validate_no_pii_text("Quận 1 zalo.me/abc", "district")

    with pytest.raises(HardGateError) as exc3:
        validate_scenario_description("Quá ngắn.")
    assert exc3.value.gate_id == "HG-SCN-03"

    # CHK2-12: strip BEFORE dedupe.
    assert validate_raw_review_ids(["rev_1", " rev_1 ", "rev_2", "   "]) == ["rev_1", "rev_2"]
    with pytest.raises(HardGateError) as exc5:
        validate_raw_review_ids(["   ", ""])
    assert exc5.value.gate_id == "HG-SCN-04"


def test_pii_fields_forbidden_on_all_input_schemas():
    # CHK2-04: extra="forbid" enforced across all 13 input schemas.
    cases = [
        (CategoryCreate, {"category_code": "gcid:a", "name_en": "A", "name_vi": "A"}),
        (CategoryBulkImportItem, {"category_code": "gcid:a", "name_en": "A", "name_vi": "A"}),
        (
            CategoryBulkImportRequest,
            {"items": [{"category_code": "gcid:a", "name_en": "A", "name_vi": "A"}]},
        ),
        (CategoryUpdate, {}),
        (CategoryMappingUpdate, {"status": MappingStatus.PENDING}),
        (
            RawReviewIngestItem,
            {
                "business_name": "Cafe Mẫu",
                "location": LocationCode.HCM,
                "raw_category": "Cafe",
                "text_original": "Long enough review text.",
            },
        ),
        (
            IngestReviewsRequest,
            {
                "items": [
                    {
                        "business_name": "Cafe Mẫu",
                        "location": LocationCode.HCM,
                        "raw_category": "Cafe",
                        "text_original": "Long enough review text.",
                    }
                ]
            },
        ),
        (PreviewScoreRequest, {"text_original": "Sample"}),
        (QuarantineReprocessRequest, {}),
        (ScenarioHighlights, {}),
        (ScenarioReviewLinkInput, {"raw_review_id": "rev_1"}),
        (
            ScenarioCreate,
            {
                "scenario_title": "Valid Title",
                "business_name": "Cafe A",
                "primary_category_code": "gcid:cafe",
                "location": LocationCode.HCM,
                "scenario_description": "Desc",
                "sentiment": Sentiment.MIXED,
            },
        ),
        (ScenarioUpdate, {}),
        (OwnerResponseEntry, {"text": "Thanks for visiting."}),
        (OwnerResponsePayload, {"text": "Thanks for visiting."}),
    ]
    for model_cls, base_kwargs in cases:
        with pytest.raises(ValidationError, match="author_name"):
            model_cls(**base_kwargs, author_name="Hidden Reviewer")
