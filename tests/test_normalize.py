import unicodedata

from fnb_scenario_api.enums import ReviewLanguage
from fnb_scenario_api.normalize import (
    compute_review_dedupe_key,
    count_clauses,
    count_words,
    detect_language,
    normalize_category_key,
    normalize_search_text,
    strip_accents,
)


def test_strip_accents_and_search_text():
    assert strip_accents("Nhà hàng Đậm Đà") == "Nha hang Dam Da"
    assert normalize_search_text("  Quán   Bít   Tết  Đà Nẵng ") == "quan bit tet da nang"


def test_normalize_category_key_preserves_gcid():
    assert normalize_category_key("  GCID:Live_Music_Bar ") == "gcid:live_music_bar"
    assert normalize_category_key("  gcid:  cafe") == "gcid:cafe"
    assert normalize_category_key("Quán bar nhạc sống") == "quan bar nhac song"


def test_language_detection():
    assert detect_language("The food was good and the staff greeted us warmly at the menu.") == ReviewLanguage.EN
    assert detect_language("Nhân viên phục vụ chu đáo nhưng món gà hơi khô, giá hợp lý.") == ReviewLanguage.VI
    assert (
        detect_language("Quán decor rất xinh nhưng pesto chicken was dry and the service was slow.")
        == ReviewLanguage.MIXED
    )
    assert detect_language("   ") == ReviewLanguage.UNKNOWN


def test_language_detection_diacritic_and_loanword_regressions():
    # CHK2-07 + multilingual expansion (0004): French/German/Korean/Chinese/Japanese/Thai/Russian detected accurately.
    assert detect_language("Très bien, la nourriture est délicieuse.") == ReviewLanguage.FR
    assert (
        detect_language("The Workshop Coffee ist nicht nur für Specialty Coffee bekannt. Fazit: super lecker.")
        == ReviewLanguage.DE
    )
    assert detect_language("금액대비 아쉬움이 많이 남던 스페셜티") == ReviewLanguage.KO
    assert detect_language("店員好可愛，很細心介紹") == ReviewLanguage.ZH
    assert detect_language("とても美味しいコーヒーでした。") == ReviewLanguage.JA
    assert detect_language("กาแฟอร่อยมาก บรรยากาศดี") == ReviewLanguage.TH
    assert detect_language("Очень вкусный кофе и уютное место.") == ReviewLanguage.RU
    assert detect_language("Great phở and cà phê!") == ReviewLanguage.EN
    assert (
        detect_language("Great café with nice coffee and friendly staff, would recommend again.")
        == ReviewLanguage.EN
    )
    assert (
        detect_language("The crème brûlée was delicious, coffee was great, service was fast.")
        == ReviewLanguage.EN
    )
    assert detect_language("Tasty latte, cozy ambiance, friendly barista.") == ReviewLanguage.EN
    long_vi_with_en = (
        "Quán cà phê này rất đẹp và thoáng mát, nhân viên thân thiện phục vụ nhiệt tình "
        "đồ ăn tạm ổn nhưng chỗ ngồi hơi chật và mình thấy the coffee was good."
    )
    assert detect_language(long_vi_with_en) == ReviewLanguage.MIXED


def test_word_and_clause_counts():
    sample = "Nhân viên chào đón niềm nở, dẫn vào bàn và đưa menu rất nhanh."
    assert count_words(sample) >= 12
    assert count_clauses(sample) >= 2
    # CHK2-13: decimals and times do not split clauses; VN 3-word comma chunks count.
    assert count_clauses("Giá 4.5 triệu.") == 1
    assert count_clauses("Mở cửa 10:30 sáng.") == 1
    assert (
        count_clauses("Cà phê ngon, quán rất đẹp, nhân viên tốt, giá cũng rẻ, chỗ ngồi thoáng, nên ghé thử.")
        >= 3
    )


def test_dedupe_key_prefers_external_id():
    k1 = compute_review_dedupe_key(
        platform="google_maps",
        place_id="ChIJ123",
        business_name="Cafe A",
        external_id="rev_abc",
        text_original="Text one",
    )
    k2 = compute_review_dedupe_key(
        platform="google_maps",
        place_id="ChIJ123",
        business_name="Cafe A",
        external_id="rev_abc",
        text_original="Text slightly edited",
    )
    k3 = compute_review_dedupe_key(
        platform="google_maps",
        place_id="ChIJ123",
        business_name="Cafe A",
        external_id=None,
        text_original="  Same   Text  ",
    )
    k4 = compute_review_dedupe_key(
        platform="google_maps",
        place_id="ChIJ123",
        business_name="Cafe A",
        external_id=None,
        text_original="same text",
    )
    assert k1 == k2
    assert k3 == k4


def test_dedupe_key_nfc_nfd_and_collision_regressions():
    # CHK2-08 / CHK3-15c
    nfc_text = unicodedata.normalize("NFC", "Quán cà phê ngon lắm, nhân viên thân thiện.")
    nfd_text = unicodedata.normalize("NFD", nfc_text)
    assert compute_review_dedupe_key(
        platform="google_maps", place_id="P1", business_name="Quán A", external_id=None, text_original=nfc_text
    ) == compute_review_dedupe_key(
        platform="google_maps", place_id="P1", business_name="Quán A", external_id=None, text_original=nfd_text
    )

    # Same external_id across different place_id must NOT collide.
    assert compute_review_dedupe_key(
        platform="google_maps", place_id="place_1", business_name="A", external_id="ext_1", text_original="x"
    ) != compute_review_dedupe_key(
        platform="google_maps", place_id="place_2", business_name="B", external_id="ext_1", text_original="y"
    )

    # Accent-colliding business names ("Quán Đỏ" vs "Quán Dở") must NOT collide.
    assert compute_review_dedupe_key(
        platform="google_maps", place_id=None, business_name="Quán Đỏ", external_id=None, text_original="ok text"
    ) != compute_review_dedupe_key(
        platform="google_maps", place_id=None, business_name="Quán Dở", external_id=None, text_original="ok text"
    )

    # place_id vs business_name namespaces must NOT collide.
    assert compute_review_dedupe_key(
        platform="google_maps", place_id="Cafe A", business_name="Cafe X", external_id=None, text_original="ok text"
    ) != compute_review_dedupe_key(
        platform="google_maps", place_id=None, business_name="Cafe A", external_id=None, text_original="ok text"
    )
