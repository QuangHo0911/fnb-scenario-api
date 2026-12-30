from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from .enums import AspectTag, JourneyStage, ReviewLanguage
from .normalize import (
    count_clauses,
    count_words,
    detect_language,
    normalize_search_text,
    normalize_whitespace,
)
from .pii_guards import detect_pii_and_links, has_promo_spam

MIN_WORDS = 25
MIN_WORDS_ABSOLUTE = 12
MIN_CHARS = 120
MIN_CLAUSES = 2
MIN_NON_LATIN_CHARS = 10
DEFAULT_MIN_SCORE = 50
DEFAULT_MAX_AGE_DAYS = 730
MAX_FUTURE_SKEW = timedelta(days=1)

# Languages scored directly without requiring Vietnamese translation first.
_DIRECT_SCORE_LANGUAGES: frozenset[ReviewLanguage] = frozenset(
    {ReviewLanguage.VI, ReviewLanguage.EN, ReviewLanguage.MIXED}
)

# Each keyword group matches at most once and uses strict Unicode word boundaries.
# Short/ambiguous Vietnamese terms are kept in accented NFC lowercase form so unrelated
# words (bạn/bàn/bẩn, do/dở, đang/đắng, người/nguội, giá/gia, chờ/cho, ôn/ồn, mặn/man) do not collide.
# Unaccented multi-word phrases remain allowed as fallback for unaccented Vietnamese reviews.
KeywordGroup = tuple[str, ...]

_ASPECT_KEYWORDS: dict[AspectTag, tuple[KeywordGroup, ...]] = {
    AspectTag.FOOD_QUALITY: (
        ("food",), ("dish", "dishes"), ("menu", "menus"), ("steak", "steaks"),
        ("chicken",), ("pork",), ("sausage", "sausages"), ("pancake", "pancakes"),
        ("seafood",), ("taste", "tasted", "flavor", "flavors"), ("dry",), ("soggy",),
        ("moist",), ("raw",), ("burnt",), ("fresh",), ("overcooked",), ("undercooked",),
        ("delicious",), ("bland",), ("portion", "portions"),
        ("món ăn", "mon an"), ("đồ ăn", "do an"), ("thịt",), ("bít tết", "bit tet"),
        ("hải sản", "hai san"), ("bánh",), ("ngon",), ("dở",), ("mặn",), ("nhạt",),
        ("khô",), ("nhão",), ("nguội",), ("tươi",), ("cháy",), ("khẩu vị", "khau vi"),
        ("phần ăn", "phan an"), ("đậm đà", "dam da"),
    ),
    AspectTag.BEVERAGE: (
        ("coffee",), ("espresso",), ("latte",), ("tea",), ("cocktail", "cocktails"),
        ("wine",), ("beer",), ("drink", "drinks"), ("palate",), ("milk wash",),
        ("rooibos",), ("mocktail", "mocktails"), ("barista",), ("bartender",),
        ("selection", "selections"),
        ("cà phê", "ca phe"), ("trà",), ("đồ uống", "do uong"), ("rượu",), ("bia",),
        ("nước uống", "nuoc uong"), ("nước ép", "nuoc ep"), ("pha chế", "pha che"),
        ("vị đặc trưng", "vi dac trung"),
    ),
    AspectTag.SERVICE: (
        ("service",), ("staff",), ("waiter",), ("waitress",), ("server",),
        ("attentive",), ("rude",), ("friendly",), ("greeted",),
        ("recommendation", "recommendations"), ("host",), ("manager",),
        ("nhân viên", "nhan vien"), ("phục vụ", "phuc vu"), ("chu đáo", "chu dao"),
        ("nhiệt tình", "nhiet tinh"), ("thờ ơ", "tho o"), ("thái độ", "thai do"),
        ("gợi ý", "goi y"), ("chào đón", "chao don"), ("tư vấn", "tu van"),
    ),
    AspectTag.WAIT_TIME: (
        ("wait", "waited", "waiting"), ("quick",), ("fast",), ("slow",),
        ("delay", "delayed"), ("minutes",), ("queue",), ("line",), ("busy",),
        ("took forever",), ("served fast",),
        ("chờ",), ("đợi",), ("nhanh",), ("lâu",), ("phút",),
        ("xếp hàng", "xep hang"), ("lên món", "len mon"), ("tính tiền lâu", "tinh tien lau"),
    ),
    AspectTag.AMBIENCE: (
        ("ambience", "ambiance"), ("atmosphere",), ("vibe",), ("decor",),
        ("lighting",), ("natural light",), ("cozy",), ("loud",), ("noisy",),
        ("quiet",), ("spacious",), ("crowded",), ("loft",), ("chill",),
        ("air conditioning",), ("smell",), ("view",),
        ("không gian", "khong gian"), ("ánh sáng", "anh sang"),
        ("ánh sáng tự nhiên", "anh sang tu nhien"), ("ồn", "ồn ào"),
        ("yên tĩnh", "yen tinh"), ("rộng thoáng", "rong thoang"), ("thoáng mát", "thoang mat"),
        ("đông đúc", "đông khách", "quán đông", "khach dong"),
        ("ấm cúng", "am cung"), ("ngột ngạt", "ngot ngat"),
    ),
    AspectTag.MUSIC_ACOUSTIC: (
        ("live music",), ("band",), ("singer",), ("acoustic",), ("music",),
        ("speaker", "speakers"), ("sound",), ("volume",), ("dj",), ("gig",), ("stage",),
        ("nhạc sống", "nhac song"), ("âm nhạc", "am nhac"), ("ca sĩ", "ca si"),
        ("âm thanh", "am thanh"), ("loa",), ("ồn quá", "on qua"),
        ("hát live", "hat live"), ("sân khấu", "san khau"),
    ),
    AspectTag.PRICING_VALUE: (
        ("price", "prices"), ("expensive",), ("cheap",), ("affordable",),
        ("overpriced",), ("worth",), ("bill",), ("value",), ("fee",),
        ("cover charge",), ("service charge",), ("vat",),
        ("giá",), ("giá cả", "gia ca"), ("đắt",), ("rẻ",),
        ("hợp lý", "hop ly"), ("xứng đáng", "xung dang"), ("phụ thu", "phu thu"),
        ("hóa đơn", "hoa don"), ("thanh toán", "thanh toan"),
    ),
    AspectTag.SEATING_FLOW: (
        ("seat", "seated", "seating"), ("table", "tables"),
        ("staircase", "stairs"), ("upstairs",), ("climbing up", "climb up"),
        ("difficult to find", "hard to find", "obscure entrance", "entrance"),
        ("parking",), ("walked up",),
        ("layout",), ("indoor",), ("outdoor",), ("rooftop",),
        ("xếp chỗ", "xep cho"), ("chỗ ngồi", "cho ngoi"), ("bàn",),
        ("cầu thang", "cau thang"), ("tầng lầu", "tang lau"), ("trên lầu", "tren lau"),
        ("tầng 2", "tầng 3"), ("khu chung cư", "chung cư", "chung cu"),
        ("khó tìm", "kho tim", "dễ tìm", "de tim"), ("trong hẻm", "ngõ nhỏ"),
        ("gửi xe", "gui xe"), ("bãi xe", "bai xe"),
        ("ngoài trời", "ngoai troi"), ("sân thượng", "san thuong"),
    ),
    AspectTag.HYGIENE: (
        ("clean",), ("dirty",), ("hygiene",), ("restroom",), ("toilet",),
        ("bathroom",), ("hair",), ("bug", "bugs"), ("fly", "flies"),
        ("sạch", "sạch sẽ"), ("bẩn",), ("vệ sinh", "ve sinh"),
        ("nhà vệ sinh", "nha ve sinh"), ("tóc",), ("côn trùng", "con trung"), ("ruồi",),
    ),
    AspectTag.RESERVATION: (
        ("reservation", "reserved"), ("booking", "booked"), ("walk-in", "walk in"),
        ("confirm", "confirmed"),
        ("đặt bàn", "dat ban"), ("giữ bàn", "giu ban"), ("book bàn", "book ban"),
        ("xác nhận", "xac nhan"),
    ),
}

_JOURNEY_KEYWORDS: dict[JourneyStage, tuple[KeywordGroup, ...]] = {
    JourneyStage.DISCOVERY: (
        ("randomly found",), ("looking for",), ("for the need",), ("heard about",),
        ("visited",), ("came here",), ("stopped by",), ("first time",), ("found this place",),
        ("difficult to find", "hard to find", "hidden gem", "obscure entrance"),
        ("tình cờ", "tinh co"), ("tìm quán", "tim quan"),
        ("khó tìm", "kho tim", "dễ tìm", "de tim"), ("vị trí", "vi tri"),
        ("ghé thử", "ghe thu", "ghé quán", "ghe quan"), ("lần đầu", "lan dau"),
        ("được giới thiệu", "duoc gioi thieu"), ("thấy trên mạng", "thay tren mang"),
    ),
    JourneyStage.ARRIVAL_GREETING: (
        ("walked up",), ("staircase", "stairs"), ("upstairs",), ("climbing up", "climb up"),
        ("entered",), ("arrived",), ("greeted",), ("welcome", "welcomed"),
        ("door", "entrance"), ("parking",),
        ("bước vào", "buoc vao"), ("gửi xe", "gui xe"), ("chào đón", "chao don"),
        ("cầu thang", "cau thang"), ("tầng lầu", "tang lau"), ("trên lầu", "tren lau"),
        ("khu chung cư", "chung cư", "chung cu"),
        ("đón tiếp", "don tiep"), ("vừa đến", "vua den"),
    ),
    JourneyStage.SEATING: (
        ("seat you", "seated"), ("table",), ("brought over menu", "bring over menus", "menu", "menus"),
        ("xếp chỗ", "xep cho"), ("xếp bàn", "xep ban"), ("dẫn vào bàn", "dan vao ban"),
        ("đưa menu", "dua menu"), ("chọn bàn", "chon ban"), ("chỗ ngồi", "cho ngoi"),
    ),
    JourneyStage.ORDERING: (
        ("order", "ordered", "orders"), ("recommend", "recommendations"),
        ("asked",), ("suggest", "suggested"),
        ("gọi món", "goi mon"), ("đặt món", "dat mon"), ("tư vấn", "tu van"),
        ("gợi ý", "goi y"), ("chọn món", "chon mon"),
    ),
    JourneyStage.WAITING: (
        ("quick",), ("fast",), ("slow",), ("waited", "wait", "waiting"),
        ("minutes",), ("took forever",), ("arrived in",),
        ("chờ",), ("đợi",), ("lên món", "len mon"), ("phút",), ("nhanh",), ("lâu",),
    ),
    JourneyStage.CONSUMPTION: (
        ("taste", "tasted", "flavor"), ("dry",), ("soggy",), ("moist",),
        ("delicious",), ("really bad",), ("fresh",), ("ate",),
        ("ăn thử", "an thu"), ("nếm",), ("uống thử", "uong thu"), ("khẩu vị", "khau vi"),
        ("ngon",), ("tệ",), ("dở",), ("khô",), ("nhão",), ("đậm đà", "dam da"),
    ),
    JourneyStage.AMBIENCE_LIVE: (
        ("live music",), ("band",), ("singer",), ("music",), ("busier",),
        ("crowded",), ("vibe",), ("atmosphere",), ("nice place to work", "good for work"),
        ("nhạc sống", "nhac song"), ("ban nhạc", "ban nhac"), ("ca sĩ", "ca si"),
        ("đông dần", "dong dan"), ("không gian", "khong gian"),
        ("yên tĩnh", "yen tinh"), ("rộng thoáng", "rong thoang"),
        ("ánh sáng tự nhiên", "anh sang tu nhien"),
        ("âm thanh", "am thanh"), ("ồn ào", "on ao"),
    ),
    JourneyStage.PAYMENT: (
        ("bill",), ("paid", "pay"), ("check",), ("receipt",), ("overcharge",),
        ("vat",), ("service charge",),
        ("tính tiền", "tinh tien"), ("thanh toán", "thanh toan"),
        ("hóa đơn", "hoa don"), ("chuyển khoản", "chuyen khoan"), ("phụ thu", "phu thu"),
    ),
    JourneyStage.DEPARTURE: (
        ("left",), ("leaving",), ("walked out",), ("goodbye",), ("say bye",),
        ("ra về", "ra ve"), ("tiễn khách", "tien khach"),
        ("tạm biệt", "tam biet"), ("rời quán", "roi quan"),
    ),
    JourneyStage.POST_VISIT: (
        ("recommend", "not recommend", "would not recommend"),
        ("coming again", "come back", "return", "revisit", "will be back"),
        ("worth",), ("never again",),
        ("quay lại", "quay lai", "không quay lại", "khong quay lai"),
        ("giới thiệu", "gioi thieu"), ("đáng thử", "dang thu"), ("khuyến nghị", "khuyen nghi"),
    ),
}

# Concrete sensory/opinion specificity cues (canonical groups).
_SPECIFICITY_CUES: tuple[KeywordGroup, ...] = (
    ("dry",), ("moist",), ("soggy",), ("burnt",), ("raw",), ("fresh",),
    ("bland",), ("sour",), ("bitter",), ("sweet",), ("salty",), ("tender",),
    ("tough",), ("crispy",), ("cold",), ("warm",), ("attentive",), ("rude",),
    ("helpful",), ("interesting",), ("rotational",), ("palate",), ("specials",),
    ("tasted like",), ("really bad",), ("recommendation", "recommendations"),
    ("overcooked",), ("undercooked",),
    ("khô",), ("nhão",), ("ẩm",), ("cháy",), ("thịt sống", "đồ sống", "còn sống", "bị sống"),
    ("tươi",), ("nhạt",), ("chua",), ("đắng",), ("ngọt",), ("mặn",),
    ("mềm",), ("dai",), ("giòn",), ("nguội",), ("chu đáo", "chu dao"),
    ("thờ ơ", "tho o"), ("nhiệt tình", "nhiet tinh"), ("giống vị", "giong vi"),
    ("quá tay", "qua tay"), ("chuyên nghiệp", "chuyen nghiep"),
    ("hơi nóng", "hoi nong"), ("hơi lạnh", "hoi lanh"),
    ("không đồng đều", "khong dong deu"), ("kén khẩu vị", "ken khau vi"),
    ("đậm đà", "dam da"), ("hơi ồn", "quá ồn"), ("lịch sự", "lich su"),
    ("hơi chậm", "hoi cham"), ("hơi cao", "hoi cao"), ("ổn định", "on dinh"),
    ("difficult to find", "hard to find"), ("upstairs",), ("climbing up",),
    ("obscure entrance",), ("selection", "selections"), ("spacious",),
    ("natural light",), ("quiet",), ("worth climbing",),
    ("yên tĩnh", "yen tinh"), ("rộng thoáng", "rong thoang"), ("thoáng mát", "thoang mat"),
    ("ánh sáng tự nhiên", "anh sang tu nhien"), ("nhiều ánh sáng", "nhieu anh sang"),
    ("pha chế cẩn thận", "pha che can than"), ("cẩn thận", "can than"),
    ("tầng lầu", "tang lau"), ("trên lầu", "tren lau"), ("khó tìm", "kho tim"),
    ("dễ tìm", "de tim"), ("khu chung cư", "chung cu"), ("rất đẹp", "rat dep"),
    ("quá đẹp", "qua dep"),
)

_CONTEXT_CUES: tuple[KeywordGroup, ...] = (
    ("busier",), ("day progressed",), ("evening",), ("weekend",), ("lunch",),
    ("dinner",), ("morning",), ("night",), ("for a place like this",),
    ("price", "prices"), ("affordable",), ("expensive",), ("group",),
    ("friends",), ("date",), ("work",), ("study",), ("solo",), ("tourist",),
    ("downtown",), ("district",), ("need of",), ("randomly found",),
    ("buổi tối", "buoi toi", "tối thứ"), ("buổi trưa", "buoi trua"),
    ("buổi sáng", "buoi sang"), ("cuối tuần", "cuoi tuan"),
    ("giờ cao điểm", "gio cao diem"), ("đông dần", "dong dan"),
    ("giá",), ("hợp lý", "hop ly"), ("đắt",), ("đi nhóm", "di nhom"),
    ("hẹn hò", "hen ho"), ("làm việc", "lam viec"), ("học tập", "hoc tap"),
    ("gặp gỡ bạn bè", "gap go ban be"), ("trung tâm", "trung tam"),
    ("quận 1", "quan 1"), ("một mình", "mot minh"),
    ("du lịch", "du lich"), ("khách đông", "khach dong"), ("ngày thường", "ngay thuong"),
)

_CONTRAST_CUES: tuple[KeywordGroup, ...] = (
    ("but",), ("however",), ("although",), ("though",), ("except",),
    ("while",), ("unfortunately",), ("on the other hand",),
    ("nhưng",), ("tuy nhiên", "tuy nhien"), ("mặc dù", "mac du"),
    ("điểm trừ", "diem tru"), ("điểm cộng", "diem cong"), ("bù lại", "bu lai"),
    ("có điều", "co dieu"), ("tiếc",), ("tuy vậy", "tuy vay"), ("ngoại trừ", "ngoai tru"),
)

_VERDICT_CUES: tuple[KeywordGroup, ...] = (
    ("recommend", "not recommend", "would not recommend"),
    ("come back", "coming again", "return", "will be back"),
    ("worth",), ("avoid",), ("never again",), ("definitely",),
    ("quay lại", "quay lai", "không quay lại", "khong quay lai"),
    ("giới thiệu", "gioi thieu"), ("khuyến nghị", "khuyen nghi"),
    ("đáng thử", "dang thu"), ("không nên", "khong nen"),
    ("sẽ ghé", "se ghe"), ("tránh",), ("không đáng", "khong dang"),
    ("nên thử", "nen thu"), ("thích hợp", "thich hop"), ("phù hợp", "phu hop"),
    ("suitable for",), ("great for",), ("good for",),
)

_BLAND_FILLER_CUES: tuple[KeywordGroup, ...] = (
    ("okay", "ok"), ("fine",), ("average",), ("nothing special",), ("so-so",),
    ("bình thường", "binh thuong"), ("không có gì đặc biệt", "khong co gi dac biet"),
    ("cũng được", "cung duoc"), ("tạm được", "tam duoc"),
)

# Grammar/function words expected in natural prose (used to detect keyword-stuffing).
_NATURAL_CONNECTORS: frozenset[str] = frozenset({
    "the", "a", "an", "is", "are", "was", "were", "be", "been", "to", "of", "in",
    "for", "on", "with", "at", "by", "from", "as", "this", "that", "it", "its",
    "i", "we", "my", "our", "you", "your", "they", "their", "he", "she", "who",
    "when", "while", "and", "or", "so", "very", "really", "not", "did", "do",
    "does", "had", "have", "has", "would", "will", "can", "could", "upon", "about",
    "here", "there",
    "là", "và", "của", "có", "không", "rất", "khá", "hơi", "quá", "lắm", "thì",
    "mà", "nên", "nhưng", "tuy", "mặc", "dù", "vì", "cho", "với", "trong", "ngoài",
    "trên", "dưới", "tại", "ở", "từ", "đến", "đã", "đang", "sẽ", "vẫn", "cũng",
    "chỉ", "hơn", "này", "kia", "đó", "đây", "mình", "tôi", "nhóm", "bạn", "họ",
    "anh", "chị", "em", "được", "bị", "khi", "lúc", "sau", "trước", "nhiều", "ít",
    "hết", "nữa", "rồi", "chưa", "còn", "đều", "mọi", "một", "hai", "ba", "về",
    "ra", "vào", "lên", "xuống",
    # Unaccented VI connectors
    "la", "va", "cua", "co", "khong", "rat", "kha", "hoi", "qua", "lam", "thi",
    "ma", "nen", "nhung", "mac", "du", "vi", "voi", "trong", "ngoai", "tren",
    "duoi", "tai", "tu", "den", "da", "dang", "se", "van", "cung", "chi", "hon",
    "nay", "do", "day", "minh", "toi", "nhom", "duoc", "khi", "luc", "sau", "truoc",
    "nhieu", "it", "roi", "chua", "con", "deu", "mot", "hai",
})


@dataclass(frozen=True)
class ReviewQualityResult:
    language: ReviewLanguage
    word_count: int
    char_count: int
    clause_count: int
    passed_hard_filters: bool
    accepted: bool
    needs_translation: bool = False
    quality_score: int = 0
    score_breakdown: dict[str, int] = field(default_factory=dict)
    detected_aspects: list[str] = field(default_factory=list)
    detected_journey_stages: list[str] = field(default_factory=list)
    reject_reasons: list[str] = field(default_factory=list)


def _compile_pattern(term: str) -> re.Pattern[str]:
    return re.compile(rf"(?<!\w){re.escape(term)}(?!\w)")


def _precompile_groups(groups: tuple[KeywordGroup, ...]) -> tuple[tuple[str, tuple[re.Pattern[str], ...]], ...]:
    compiled: list[tuple[str, tuple[re.Pattern[str], ...]]] = []
    for grp in groups:
        canonical = grp[0]
        compiled.append((canonical, tuple(_compile_pattern(term) for term in grp)))
    return tuple(compiled)


_COMPILED_ASPECTS = {tag: _precompile_groups(grps) for tag, grps in _ASPECT_KEYWORDS.items()}
_COMPILED_JOURNEY = {stage: _precompile_groups(grps) for stage, grps in _JOURNEY_KEYWORDS.items()}
_COMPILED_SPECIFICITY = _precompile_groups(_SPECIFICITY_CUES)
_COMPILED_CONTEXT = _precompile_groups(_CONTEXT_CUES)
_COMPILED_CONTRAST = _precompile_groups(_CONTRAST_CUES)
_COMPILED_VERDICT = _precompile_groups(_VERDICT_CUES)
_COMPILED_BLAND = _precompile_groups(_BLAND_FILLER_CUES)


def _match_groups(
    nfc_lower: str,
    compiled_groups: tuple[tuple[str, tuple[re.Pattern[str], ...]], ...],
) -> list[str]:
    hits: list[str] = []
    for canonical, patterns in compiled_groups:
        if any(p.search(nfc_lower) for p in patterns):
            hits.append(canonical)
    return hits


def _has_excessive_repetition(nfc_lower: str) -> bool:
    tokens = re.findall(r"\w+", nfc_lower, flags=re.UNICODE)
    if len(tokens) < 12:
        return False
    counts = Counter(tokens)
    unique_ratio = len(counts) / len(tokens)
    if unique_ratio < 0.30:
        return True
    non_stop_counts = Counter(tok for tok in tokens if tok not in _NATURAL_CONNECTORS)
    if non_stop_counts:
        most_common_ratio = non_stop_counts.most_common(1)[0][1] / len(tokens)
        if most_common_ratio > 0.25:
            return True
    return False


def _is_keyword_stuffing(nfc_lower: str, aspect_count: int) -> bool:
    """Detect bag-of-keywords dumps without penalizing concise Vietnamese or dense English prose.

    Raw single-syllable connector ratios falsely reject authentic Vietnamese reviews (compound words
    omit English-style articles/prepositions) and can be bypassed with a few random stopwords.
    Instead, compute how many tokens belong to matched review-lexicon entries vs independent prose
    words (dishes, descriptors, places, verbs outside the rubric lexicon).
    """
    tokens = [(m.group(0), m.start(), m.end()) for m in re.finditer(r"\w+", nfc_lower, flags=re.UNICODE)]
    if len(tokens) < 15 or aspect_count < 5:
        return False

    aspect_token_indices: set[int] = set()
    lex_token_indices: set[int] = set()

    def _mark(compiled_groups: tuple[tuple[str, tuple[re.Pattern[str], ...]], ...], is_aspect: bool) -> None:
        for _canonical, patterns in compiled_groups:
            for pat in patterns:
                for m in pat.finditer(nfc_lower):
                    ms, me = m.start(), m.end()
                    for idx, (_tok, ts, te) in enumerate(tokens):
                        if te > ms and ts < me:
                            lex_token_indices.add(idx)
                            if is_aspect:
                                aspect_token_indices.add(idx)

    for grps in _COMPILED_ASPECTS.values():
        _mark(grps, is_aspect=True)
    for grps in _COMPILED_JOURNEY.values():
        _mark(grps, is_aspect=False)
    for grps in (_COMPILED_SPECIFICITY, _COMPILED_CONTEXT, _COMPILED_CONTRAST, _COMPILED_VERDICT):
        _mark(grps, is_aspect=False)

    total = len(tokens)
    lex_ratio = len(lex_token_indices) / total
    aspect_density = len(aspect_token_indices) / total
    non_lex_count = sum(
        1
        for idx, (tok, _s, _e) in enumerate(tokens)
        if idx not in lex_token_indices and tok not in _NATURAL_CONNECTORS
    )
    prose_ratio = non_lex_count / total

    max_chunk_lex = max(
        (
            sum(
                1
                for idx, (_tok, ts, te) in enumerate(tokens)
                if ts >= cm.start() and te <= cm.end() and idx in lex_token_indices
            )
            for cm in re.finditer(r"[^.!?;,\n]+", nfc_lower)
        ),
        default=0,
    )
    # Jammed run-on lexicon dump (including lightly stopword-padded or VI bag-of-keywords dumps).
    if lex_ratio >= 0.78 and max_chunk_lex >= 10:
        return True
    # Comma-separated bare noun/aspect list dump without prose context.
    if aspect_density >= 0.70 and lex_ratio >= 0.85 and prose_ratio < 0.10:
        return True
    return prose_ratio < 0.08 and aspect_density >= 0.45 and max_chunk_lex >= 7


def _is_all_caps_shouting(text: str) -> bool:
    letters = [ch for ch in text if ch.isalpha()]
    if len(letters) < 25:
        return False
    upper_ratio = sum(1 for ch in letters if ch.isupper()) / len(letters)
    return upper_ratio > 0.85


def evaluate_review_quality(
    text_original: str,
    *,
    text_vi: str | None = None,
    published_at: datetime | None = None,
    reference_time: datetime | None = None,
    min_score: int = DEFAULT_MIN_SCORE,
    max_age_days: int | None = DEFAULT_MAX_AGE_DAYS,
) -> ReviewQualityResult:
    raw_cleaned = normalize_whitespace(text_original or "")
    lang = detect_language(raw_cleaned)
    vi_cleaned = normalize_whitespace(text_vi) if text_vi else ""

    # Run HG-REV-01/03/05 on raw text (always verify source isn't empty, spam, PII, or stale).
    reject_reasons: list[str] = []

    # HG-REV-01: non-empty real text in ANY human script (Latin, Vietnamese, CJK, Hangul, Thai, Cyrillic...)
    if not raw_cleaned or not any(ch.isalpha() for ch in raw_cleaned):
        reject_reasons.append("HG-REV-01: empty or non-textual review content")
        return ReviewQualityResult(
            language=lang,
            word_count=count_words(raw_cleaned),
            char_count=len(raw_cleaned),
            clause_count=count_clauses(raw_cleaned),
            passed_hard_filters=False,
            accepted=False,
            needs_translation=False,
            quality_score=0,
            score_breakdown={
                "specificity_likes_dislikes": 0,
                "journey_progression": 0,
                "context_signals": 0,
                "balance_and_verdict": 0,
                "natural_depth": 0,
            },
            reject_reasons=reject_reasons,
        )

    # Check PII/spam/URL/promo on original text (and on translation if provided).
    check_text = raw_cleaned if not vi_cleaned else f"{raw_cleaned}\n{vi_cleaned}"
    pii_hits = detect_pii_and_links(check_text)
    if "url" in pii_hits:
        reject_reasons.append("HG-REV-03: contains URL/link")
    if "email" in pii_hits:
        reject_reasons.append("HG-REV-03: contains email address")
    if "handle" in pii_hits:
        reject_reasons.append("HG-REV-03: contains messaging handle")
    if "phone" in pii_hits:
        reject_reasons.append("HG-REV-03: contains phone number")
    if has_promo_spam(check_text):
        reject_reasons.append("HG-REV-03: promotional/voucher spam signal")

    # When evaluating non-VI/EN/MIXED review WITHOUT a Vietnamese translation yet,
    # accept substantive texts into `TRANSLATION_PENDING_VI` quarantine instead of dropping them.
    if not vi_cleaned and lang not in _DIRECT_SCORE_LANGUAGES:
        alpha_chars = sum(1 for ch in raw_cleaned if ch.isalpha())
        raw_words = count_words(raw_cleaned)
        raw_clauses = count_clauses(raw_cleaned)
        is_cjk_like = lang in (ReviewLanguage.ZH, ReviewLanguage.JA, ReviewLanguage.KO, ReviewLanguage.TH)
        if is_cjk_like:
            if alpha_chars < MIN_NON_LATIN_CHARS:
                reject_reasons.append(
                    f"HG-REV-02: insufficient non-Latin length (alpha_chars={alpha_chars} < {MIN_NON_LATIN_CHARS})"
                )
        elif raw_words < MIN_WORDS_ABSOLUTE or (raw_words < MIN_WORDS and len(raw_cleaned) < MIN_CHARS):
            reject_reasons.append(
                f"HG-REV-02: insufficient length/structure (words={raw_words}, chars={len(raw_cleaned)}, clauses={raw_clauses})"
            )

        if _has_excessive_repetition(raw_cleaned.lower()):
            reject_reasons.append("HG-REV-03: excessive token repetition")
        if _is_all_caps_shouting(raw_cleaned):
            reject_reasons.append("HG-REV-03: all-caps low-signal text")

        if published_at is not None:
            ref = reference_time or datetime.now(UTC)
            now = ref if ref.tzinfo is not None else ref.replace(tzinfo=UTC)
            pub = published_at if published_at.tzinfo is not None else published_at.replace(tzinfo=UTC)
            now_utc = now.astimezone(UTC)
            pub_utc = pub.astimezone(UTC)
            if (pub_utc - now_utc) > MAX_FUTURE_SKEW:
                future_days = (pub_utc - now_utc).days
                reject_reasons.append(f"HG-REV-05: published_at is in the future ({future_days} days ahead)")
            elif max_age_days is not None:
                age_days = (now_utc - pub_utc).days
                if age_days > max_age_days:
                    reject_reasons.append(
                        f"HG-REV-05: review too old ({age_days} days > {max_age_days} days)"
                    )

        passed_pre = len(reject_reasons) == 0
        if passed_pre:
            reject_reasons.append("TRANSLATION_PENDING_VI")
        return ReviewQualityResult(
            language=lang,
            word_count=raw_words,
            char_count=len(raw_cleaned),
            clause_count=raw_clauses,
            passed_hard_filters=passed_pre,
            accepted=False,
            needs_translation=passed_pre,
            quality_score=0,
            score_breakdown={
                "specificity_likes_dislikes": 0,
                "journey_progression": 0,
                "context_signals": 0,
                "balance_and_verdict": 0,
                "natural_depth": 0,
            },
            reject_reasons=reject_reasons,
        )

    # Score using Vietnamese translation (`text_vi`) whenever provided, otherwise original VI/EN/MIXED text.
    cleaned = vi_cleaned or raw_cleaned
    nfc_lower = cleaned.lower()
    word_count = count_words(cleaned)
    char_count = len(cleaned)
    clause_count = count_clauses(cleaned)

    # HG-REV-02: pragmatic minimum length & structure
    if (
        word_count < MIN_WORDS_ABSOLUTE
        or (word_count < MIN_WORDS and char_count < MIN_CHARS)
        or clause_count < MIN_CLAUSES
    ):
        reject_reasons.append(
            f"HG-REV-02: insufficient length/structure (words={word_count}, chars={char_count}, clauses={clause_count})"
        )

    if _has_excessive_repetition(nfc_lower):
        reject_reasons.append("HG-REV-03: excessive token repetition")
    if _is_all_caps_shouting(cleaned):
        reject_reasons.append("HG-REV-03: all-caps low-signal text")

    # Detect aspects & journey stages (canonical groups matched with word boundaries)
    detected_aspects: list[str] = []
    aspect_terms_unique: set[str] = set()
    for tag, compiled_grps in _COMPILED_ASPECTS.items():
        hits = _match_groups(nfc_lower, compiled_grps)
        if hits:
            detected_aspects.append(tag.value)
            aspect_terms_unique.update(hits)

    detected_stages: list[str] = []
    for stage, compiled_grps in _COMPILED_JOURNEY.items():
        if _match_groups(nfc_lower, compiled_grps):
            detected_stages.append(stage.value)

    if _is_keyword_stuffing(nfc_lower, len(detected_aspects)):
        reject_reasons.append("HG-REV-03: keyword-stuffing or non-natural prose")

    # HG-REV-04: at least one concrete F&B aspect
    if not detected_aspects:
        reject_reasons.append("HG-REV-04: no concrete F&B experience aspect detected")

    # HG-REV-05: freshness window + future-date guard
    if published_at is not None:
        ref = reference_time or datetime.now(UTC)
        now = ref if ref.tzinfo is not None else ref.replace(tzinfo=UTC)
        pub = published_at if published_at.tzinfo is not None else published_at.replace(tzinfo=UTC)
        now_utc = now.astimezone(UTC)
        pub_utc = pub.astimezone(UTC)
        if (pub_utc - now_utc) > MAX_FUTURE_SKEW:
            future_days = (pub_utc - now_utc).days
            reject_reasons.append(f"HG-REV-05: published_at is in the future ({future_days} days ahead)")
        elif max_age_days is not None:
            age_days = (now_utc - pub_utc).days
            if age_days > max_age_days:
                reject_reasons.append(
                    f"HG-REV-05: review too old ({age_days} days > {max_age_days} days)"
                )

    # Quality rubric scoring (0..100) — avoid double-counting identical tokens across spec & aspect hits.
    spec_terms = set(_match_groups(nfc_lower, _COMPILED_SPECIFICITY))
    spec_hits = len(spec_terms)
    non_spec_aspect_terms = aspect_terms_unique - spec_terms
    has_bland_filler = bool(_match_groups(nfc_lower, _COMPILED_BLAND))

    if spec_hits > 0:
        specificity_score = min(30, spec_hits * 5 + min(15, len(non_spec_aspect_terms) * 2))
    elif has_bland_filler:
        specificity_score = min(4, len(non_spec_aspect_terms))
    else:
        specificity_score = min(10, len(non_spec_aspect_terms) * 2)

    stage_count = len(detected_stages)
    if stage_count >= 4:
        journey_score = 30
    elif stage_count == 3:
        journey_score = 26
    elif stage_count == 2:
        journey_score = 22
    elif stage_count == 1:
        journey_score = 15
    else:
        journey_score = 0

    if spec_hits == 0 and has_bland_filler:
        journey_score = min(journey_score, 15)

    ctx_hits = len(_match_groups(nfc_lower, _COMPILED_CONTEXT))
    context_score = min(15, ctx_hits * 5)

    has_contrast = bool(_match_groups(nfc_lower, _COMPILED_CONTRAST))
    has_verdict = bool(_match_groups(nfc_lower, _COMPILED_VERDICT))
    balance_score = 0
    if has_contrast:
        balance_score += 8
    if has_verdict:
        balance_score += 7
    if spec_hits == 0 and has_bland_filler:
        balance_score = min(balance_score, 5)

    if 45 <= word_count <= 250 and clause_count >= 3:
        depth_score = 10
    elif 30 <= word_count <= 350 and clause_count >= 2:
        depth_score = 7
    elif word_count >= MIN_WORDS:
        depth_score = 4
    else:
        depth_score = 0

    total_score = specificity_score + journey_score + context_score + balance_score + depth_score
    breakdown = {
        "specificity_likes_dislikes": specificity_score,
        "journey_progression": journey_score,
        "context_signals": context_score,
        "balance_and_verdict": balance_score,
        "natural_depth": depth_score,
    }

    passed_hard = len(reject_reasons) == 0
    accepted = passed_hard and total_score >= min_score
    if passed_hard and total_score < min_score:
        reject_reasons.append(f"SCORE_BELOW_THRESHOLD: quality_score={total_score} < min_score={min_score}")

    return ReviewQualityResult(
        language=lang,
        word_count=word_count,
        char_count=char_count,
        clause_count=clause_count,
        passed_hard_filters=passed_hard,
        accepted=accepted,
        quality_score=total_score,
        score_breakdown=breakdown,
        detected_aspects=detected_aspects,
        detected_journey_stages=detected_stages,
        reject_reasons=reject_reasons,
    )
