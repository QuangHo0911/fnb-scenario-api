from datetime import UTC, datetime, timedelta

from fnb_scenario_api.enums import ReviewLanguage
from fnb_scenario_api.pii_guards import redact_pii_and_links
from fnb_scenario_api.review_quality import evaluate_review_quality

EXAMPLE_MIXED_CAFE_REVIEW = (
    "The food is really bad, do not recommend you come to this place. "
    "The rotational coffee specials are interesting, e.g. the milk wash rooibos tea, "
    "but not to everyone’s palate. "
    "The service was attentive, he could give recommendations upon request. "
    "The pesto chicken was dry, lemon ricotta pancake was moist and soggy within, "
    "the pork sausage tasted like Taiwan sausage. "
    "Generally, would not recommend coming again."
)

EXAMPLE_JOURNEY_CAFE_REVIEW = (
    "I visited the workshop for the need of good coffee and randomly found this place. "
    "Walked up the staircase and greeted by their staff who will seat you and bring over menus. "
    "My orders were quick and they tasted good. "
    "Good price for a place like this and it does get busier as the day progressed."
)


def test_user_example_1_passes_with_high_score():
    res = evaluate_review_quality(EXAMPLE_MIXED_CAFE_REVIEW)
    assert res.language == ReviewLanguage.EN
    assert res.passed_hard_filters is True
    assert res.accepted is True
    assert res.quality_score >= 60
    assert "food_quality" in res.detected_aspects
    assert "beverage" in res.detected_aspects
    assert "service" in res.detected_aspects
    assert "post_visit" in res.detected_journey_stages


def test_user_example_2_passes_with_high_score():
    res = evaluate_review_quality(EXAMPLE_JOURNEY_CAFE_REVIEW)
    assert res.language == ReviewLanguage.EN
    assert res.passed_hard_filters is True
    assert res.accepted is True
    assert res.quality_score >= 60
    assert len(res.detected_journey_stages) >= 4
    assert "pricing_value" in res.detected_aspects
    assert "seating_flow" in res.detected_aspects


def test_vietnamese_detailed_review_passes():
    vi_review = (
        "Mình ghé quán tối thứ sáu vì muốn nghe nhạc sống và thử cocktail. "
        "Lúc bước vào nhân viên chào đón nhiệt tình, xếp chỗ khá nhanh và tư vấn đồ uống hợp khẩu vị. "
        "Tuy nhiên âm thanh loa hơi ồn sau 21h nên khó nói chuyện, chờ tính tiền gần 15 phút. "
        "Giá hơi cao nhưng không gian ổn, có thể sẽ quay lại vào ngày thường."
    )
    res = evaluate_review_quality(vi_review)
    assert res.language == ReviewLanguage.VI
    assert res.accepted is True
    assert res.quality_score >= 60
    assert "music_acoustic" in res.detected_aspects
    assert "service" in res.detected_aspects


def test_reject_empty_and_non_textual():
    for text in ("", "   ", "\u200b\u200c\u200d\ufeff", "⭐⭐⭐⭐⭐", "10/10 !!!"):
        res = evaluate_review_quality(text)
        assert res.accepted is False
        assert any("HG-REV-01" in r for r in res.reject_reasons)


def test_reject_too_short_review():
    res = evaluate_review_quality("Đồ ăn ngon lắm, sẽ quay lại.")
    assert res.accepted is False
    assert any("HG-REV-02" in r for r in res.reject_reasons)

    # CHK2-13: minimal absolute word floor (7 words, 120 chars, 2 clauses) fails HG-REV-02.
    long_word_junk = "coffee " + "x" * 45 + " good. staff " + "y" * 45 + " nice nice"
    res_floor = evaluate_review_quality(long_word_junk)
    assert res_floor.accepted is False
    assert any("HG-REV-02" in r for r in res_floor.reject_reasons)


def test_reject_spam_phone_url_and_repetition():
    url_res = evaluate_review_quality(
        "The coffee was great and the staff greeted us warmly at the stairs. "
        "Check our promo page at https://bit.ly/fake-promo for discounts and free drinks today."
    )
    assert any("HG-REV-03" in r for r in url_res.reject_reasons)

    phone_res = evaluate_review_quality(
        "Quán ăn ngon và nhân viên phục vụ chu đáo lắm, đặt bàn nhanh chóng tại cửa. "
        "Liên hệ ngay 0901234567 để nhận ưu đãi bàn tiệc cuối tuần cho nhóm đông."
    )
    assert any("HG-REV-03" in r for r in phone_res.reject_reasons)

    rep_res = evaluate_review_quality(
        "ngon ngon ngon ngon ngon ngon ngon ngon ngon ngon ngon ngon. "
        "ngon ngon ngon ngon ngon ngon ngon ngon ngon ngon ngon ngon."
    )
    assert any("HG-REV-03" in r for r in rep_res.reject_reasons)

    # CHK2-14: tightened non-stopword single-token repetition cap (>25%).
    rep_ratio = evaluate_review_quality(
        "coffee " * 7 + "staff menu price vibe cold warm sour sweet dry fresh raw burnt dish table."
    )
    assert any("HG-REV-03: excessive token repetition" in r for r in rep_ratio.reject_reasons)


def test_reject_no_fnb_aspect():
    text = (
        "Today I walked down this street with my cousin after finishing our errands in the afternoon. "
        "The weather felt nice outside and we talked about our plans for next summer before heading home."
    )
    res = evaluate_review_quality(text)
    assert res.accepted is False
    assert any("HG-REV-04" in r for r in res.reject_reasons)

    # CHK2-01: Vietnamese diacritic collisions & English substring collisions must NOT pass.
    non_fnb_vi = (
        "Bạn mình do đang có việc gia đình khó khăn nên ghé chợ mua đồ chơi cho em nhỏ. "
        "Mọi người nhắc nhau đi đường dài, tuổi trẻ nhất định không nên bỏ cuộc nhé."
    )
    res_vi = evaluate_review_quality(non_fnb_vi)
    assert res_vi.accepted is False
    assert any("HG-REV-04" in r for r in res_vi.reject_reasons)

    non_fnb_en = (
        "I am writing a review about my husband who works online near a nice cloud park. "
        "My chair was comfortable and I read an update about a billionaire near the border."
    )
    res_en = evaluate_review_quality(non_fnb_en)
    assert res_en.accepted is False
    assert any("HG-REV-04" in r for r in res_en.reject_reasons)


def test_reject_keyword_stuffing_and_bland_boilerplate():
    # CHK2-02
    stuffing = (
        "food dish menu steak chicken coffee tea service staff wait quick ambience loud music band "
        "price bill. seat table clean dirty dry fresh sweet sour cold warm busy evening night weekend "
        "but recommend."
    )
    r_stuff = evaluate_review_quality(stuffing)
    assert r_stuff.accepted is False
    assert any("HG-REV-03" in r for r in r_stuff.reject_reasons)

    en_boiler = (
        "We visited this place and ordered food at the table, it was okay and we waited a bit. "
        "The price was fine, but I would recommend it if you are around on the weekend."
    )
    r_en_b = evaluate_review_quality(en_boiler)
    assert r_en_b.accepted is False
    assert r_en_b.quality_score < 50

    vi_boiler = (
        "Quán ăn nằm ở trung tâm thành phố, món ăn cũng bình thường không có gì đặc biệt lắm. "
        "Nhân viên phục vụ bình thường, nhưng giá cả cũng bình thường, nói chung là đáng thử."
    )
    r_vi_b = evaluate_review_quality(vi_boiler)
    assert r_vi_b.accepted is False
    assert r_vi_b.quality_score < 50

    # NEW-REG-01: stopword-padded stuffing must still be rejected.
    stuffed_padded = (
        "the food dish menu is steak chicken coffee tea, and service staff wait quick for "
        "ambience loud music band. the price bill seat table is clean dirty dry fresh sweet "
        "sour cold warm, but busy evening night weekend recommend."
    )
    r_pad = evaluate_review_quality(stuffed_padded)
    assert r_pad.accepted is False
    assert any("HG-REV-03" in r for r in r_pad.reject_reasons)


def test_concise_vietnamese_and_dense_english_reviews_accepted():
    # NEW-REG-01: authentic concise VI & dense EN reviews must NOT be rejected as stuffing.
    real_reviews = (
        "Quán cà phê nằm ngay trung tâm, không gian ấm cúng, bàn ghế sạch sẽ. "
        "Cà phê pha đậm vị, bánh sừng trâu giòn thơm, nhân viên tư vấn nhiệt tình. "
        "Giá hợp lý, cuối tuần đông khách, đáng quay lại.",
        "Bít tết chín vừa ăn mềm, sốt tiêu đậm đà, nhân viên tư vấn kỹ. "
        "Giá hơi đắt, không gian ấm cúng, cuối tuần đông khách.",
        "Cà phê ngon, quán rất đẹp, nhân viên nhiệt tình, giá cả hợp lý, "
        "chỗ ngồi thoáng mát, nên ghé thử vào buổi sáng nhé.",
        "Nhạc sống hát hay, loa âm lượng vừa nghe, cocktail ngon mắt. "
        "Bàn gần sân khấu hơi chật, giá hợp lý, đáng thử cuối tuần.",
        "Great coffee, cozy vibe, attentive staff, quick service, fair price, "
        "clean tables, nice lighting, loved the warm croissant, would recommend coming back.",
    )
    for txt in real_reviews:
        res = evaluate_review_quality(txt)
        assert res.passed_hard_filters is True, f"False reject on: {txt!r} -> {res.reject_reasons}"
        assert res.accepted is True, f"Score too low on: {txt!r} -> score={res.quality_score}"
        assert res.quality_score >= 60


def test_obfuscated_pii_promo_and_phone_precision():
    # CHK2-03 & CHK2-11
    obfuscated_suffixes = (
        " bit . ly / abc123",
        " hxxps://spam-site.vn/deal",
        " t.me/fnbdeals",
        " zalo.me/quancafe",
        " me [at] domain [dot] com",
        " Zalo or Telegram @quan_cafe_abc",
        " h\u200bttps://evil.com/promo",
        " 090\u200b1234567",
        " me\u200b@domain.com",
        " Call (090) 123-4567",
        " Call +84 (0) 901 234 567",
        " Call 1900 6067",
        " Call 1800 5678",
        " free drink for 5-star review",
        " review 5 sao tang 1 ly",
        " ib minh nhan uu dai 50% ngay",
        " inbox để nhận giảm giá 50%",
        " ma giam gia 20%",
        " dung voucher nay",
    )
    for sfx in obfuscated_suffixes:
        res = evaluate_review_quality(EXAMPLE_JOURNEY_CAFE_REVIEW + sfx)
        assert res.accepted is False, f"Expected reject for suffix: {sfx!r}"
        assert any("HG-REV-03" in r for r in res.reject_reasons), f"Expected HG-REV-03 for: {sfx!r}"

    # NEW-03: legitimate discount mentions without inbox/promo solicitation remain allowed.
    for sfx in (" Giá giảm 20% vào ngày thường.", " Mình có hỏi giảm giá nhóm nhưng quán không áp dụng."):
        res = evaluate_review_quality(EXAMPLE_JOURNEY_CAFE_REVIEW + sfx)
        assert res.accepted is True, f"False positive for: {sfx!r} -> {res.reject_reasons}"

    # Receipt/order IDs must NOT false-positive as phone numbers.
    for sfx in (" My order receipt number was 0000123456.", " Ref id 010220260."):
        res = evaluate_review_quality(EXAMPLE_JOURNEY_CAFE_REVIEW + sfx)
        assert res.accepted is True, f"False positive for: {sfx!r}"

    redacted = redact_pii_and_links(
        "Visit h\u200bttps://evil.com/x mail me\u200b@domain.com Zalo @shop_abc call 090\u200b1234567"
    )
    assert "evil.com" not in redacted
    assert "me@domain.com" not in redacted
    assert "@shop_abc" not in redacted
    assert "0901234567" not in redacted
    assert "[REDACTED_URL]" in redacted
    assert "[REDACTED_EMAIL]" in redacted
    assert "[REDACTED_HANDLE]" in redacted
    assert "[REDACTED_PHONE]" in redacted


def test_reject_stale_and_future_review_with_naive_reference():
    now = datetime.now(UTC)
    old_date = now - timedelta(days=900)
    res = evaluate_review_quality(EXAMPLE_JOURNEY_CAFE_REVIEW, published_at=old_date, reference_time=now)
    assert res.accepted is False
    assert any("HG-REV-05" in r for r in res.reject_reasons)

    # CHK2-06: naive reference_time must not raise TypeError; future > 1d rejected even when max_age_days=None.
    naive_ref = datetime(2026, 12, 30, 10, 0)
    naive_pub_ok = datetime(2026, 12, 1, 10, 0)
    res_naive = evaluate_review_quality(
        EXAMPLE_JOURNEY_CAFE_REVIEW, published_at=naive_pub_ok, reference_time=naive_ref
    )
    assert res_naive.accepted is True

    future_pub = now + timedelta(days=5)
    res_future = evaluate_review_quality(
        EXAMPLE_JOURNEY_CAFE_REVIEW, published_at=future_pub, reference_time=now, max_age_days=None
    )
    assert res_future.accepted is False
    assert any("future" in r for r in res_future.reject_reasons)


def test_single_touchpoint_cx_reviews_and_multilingual_translation_flow():
    # User-approved real reviews describing >= 1 CX touch point (wayfinding/upstairs, quiet, workspace, natural light)
    en_upstairs = (
        "This place is little bit difficult to find is upstairs, however it’s worth climbing up the stairs. "
        "Great atmosphere a lost selections of Coffee. Highly recommend this place."
    )
    r_en = evaluate_review_quality(en_upstairs)
    assert r_en.passed_hard_filters is True
    assert r_en.accepted is True
    assert r_en.quality_score >= 50
    assert "seating_flow" in r_en.detected_aspects
    assert "discovery" in r_en.detected_journey_stages

    vi_workspace = (
        "Nằm ở vị trí quá đẹp, ngay trung tâm quận 1 góc Đồng Khởi và Ngô Đức Kế, "
        "The Workshop Coffee tuy nằm trên tầng lầu khu chung cư nhưng rất đẹp, yên tĩnh, thích hợp làm việc. "
        "Cà phê pha chế cẩn thận, không gian rộng thoáng với nhiều ánh sáng tự nhiên, "
        "phù hợp để học tập, làm việc hoặc gặp gỡ bạn bè tại trung tâm Sài Gòn."
    )
    r_vi = evaluate_review_quality(vi_workspace)
    assert r_vi.passed_hard_filters is True
    assert r_vi.accepted is True
    assert r_vi.quality_score >= 50
    assert "ambience" in r_vi.detected_aspects
    assert "beverage" in r_vi.detected_aspects

    # Non-VI/EN substantive review queues for Vietnamese translation instead of failing HG-REV-01/02
    ko_text = (
        "가게를 못찾고 두리번거리면 워크숍커피라고 말씀해주신다. "
        "3층으로 계단 이용, 마시고 싶었던 블랜드는 품절이라고 함. 화장실 쾌적함."
    )
    r_ko_pending = evaluate_review_quality(ko_text)
    assert r_ko_pending.language == ReviewLanguage.KO
    assert r_ko_pending.accepted is False
    assert r_ko_pending.needs_translation is True
    assert "TRANSLATION_PENDING_VI" in r_ko_pending.reject_reasons

    # Once Vietnamese translation is provided, score directly on the VI 1-touchpoint rubric
    ko_vi = (
        "Khó tìm quán nên nếu nhìn quanh nhân viên sẽ chỉ lối lên lầu 3 bằng cầu thang. "
        "Món cà phê muốn thử đã hết hàng nhưng chưa ghi trên menu, bù lại nhà vệ sinh sạch sẽ."
    )
    r_ko_translated = evaluate_review_quality(ko_text, text_vi=ko_vi)
    assert r_ko_translated.language == ReviewLanguage.KO
    assert r_ko_translated.needs_translation is False
    assert r_ko_translated.accepted is True
    assert r_ko_translated.quality_score >= 50

    # Ultra-short CJK snippet stays rejected by HG-REV-02 (< 10 alpha chars)
    r_zh_short = evaluate_review_quality("提拉米蘇很好吃")
    assert r_zh_short.language == ReviewLanguage.ZH
    assert r_zh_short.needs_translation is False
    assert any("HG-REV-02" in r for r in r_zh_short.reject_reasons)
