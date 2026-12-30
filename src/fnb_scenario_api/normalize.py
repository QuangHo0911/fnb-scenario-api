from __future__ import annotations

import hashlib
import re
import unicodedata

from .enums import ReviewLanguage
from .pii_guards import strip_invisible_chars

_WHITESPACE_RE = re.compile(r"\s+")
_WORD_RE = re.compile(r"[A-Za-zÀ-ỹĐđ0-9]+(?:['’-][A-Za-zÀ-ỹĐđ0-9]+)?")
# Split sentence/clause delimiters (incl. CJK fullwidth punctuation) without breaking decimals (4.5) or times (10:30).
_CLAUSE_SPLIT_RE = re.compile(r"(?:(?<!\d)[.!?;:]|[.!?;:](?!\d)|[。！？；\n])")
_KO_RE = re.compile(r"[\uAC00-\uD7AF\u1100-\u11FF\u3130-\u318F]")
_JA_KANA_RE = re.compile(r"[\u3040-\u30FF]")
_CJK_HAN_RE = re.compile(r"[\u4E00-\u9FFF\u3400-\u4DBF]")
_TH_RE = re.compile(r"[\u0E00-\u0E7F]")
_RU_RE = re.compile(r"[\u0400-\u04FF]")
_DE_WORDS = {
    "der", "die", "das", "und", "ist", "ein", "eine", "einem", "einer", "einen",
    "nicht", "nur", "sondern", "auch", "beim", "war", "wirklich", "sehr", "dazu",
    "noch", "fazit", "ich", "hatte", "mit", "im", "von", "für", "fur", "aber",
    "guter", "super", "lecker", "leckeres", "kaffee", "frühstück", "fruhstuck",
}
_FR_WORDS = {
    "très", "tres", "est", "une", "des", "les", "la", "le", "pour", "avec",
    "dans", "nourriture", "délicieuse", "delicieuse", "merci", "bien", "pas",
    "plus", "vous", "nous", "qui", "que", "bon", "bonne", "café",
}
_VI_SPECIFIC_DIACRITIC_RE = re.compile(
    r"[ăđơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳýỷỹỵ]",
    re.IGNORECASE,
)
_VI_FUNCTION_WORDS = {
    "quán", "nhà", "hàng", "món", "ăn", "uống", "nhân", "viên", "phục", "vụ",
    "ngon", "dở", "nhưng", "không", "rất", "của", "mình", "khách", "giá",
    "nên", "quay", "lại", "nhạc", "bàn", "đắt", "lâu", "nhanh", "đẹp", "ghé",
    "đến", "đồ", "nước", "tuy", "nhiên", "hơi", "quá", "thì", "là", "và", "có",
    "được", "một", "cũng", "khá", "chỗ", "ngồi", "với", "bị", "này", "kia",
    "rồi", "chưa", "còn", "ở", "vào", "tại", "từ", "hết", "nữa", "luôn", "nhé",
    "lắm", "tệ", "ổn", "đợi", "chờ", "bạn", "tôi", "nhóm",
}
_VI_UNACCENTED_WORDS = {
    "quan", "nha", "hang", "mon", "nhan", "vien", "phuc", "vu", "ngon",
    "nhung", "khong", "rat", "cua", "minh", "khach", "gia", "nen", "quay",
    "lai", "nhac", "dat", "lau", "nhanh", "hoi", "chua", "ghe", "dep",
    "duoc", "cung", "nhien", "tuy", "ban",
}
# English core function & review words (excludes loanwords like menu/decor/coffee/latte/steak
# so pure Vietnamese reviews mentioning loanwords stay classified as VI).
_EN_STRONG_WORDS = {
    "the", "and", "was", "were", "with", "this", "that", "they", "their", "there",
    "place", "food", "good", "bad", "great", "nice", "tasty", "delicious", "cozy",
    "ambiance", "ambience", "staff", "friendly", "attentive", "service", "order",
    "ordered", "orders", "price", "recommend", "recommendations", "again", "tasted",
    "taste", "greeted", "seat", "very", "but", "not", "for", "from", "would", "will",
    "had", "have", "has", "really", "too", "little", "slow", "fast", "quick", "dry",
    "fresh", "sweet", "sour", "bitter", "warm", "cold", "loud", "quiet", "clean",
    "dirty", "table", "visit", "visited", "came", "here", "well", "also", "is", "are",
    "it", "its", "of", "to", "in", "on", "at", "we", "our", "my", "you", "your", "he",
    "she", "them", "us",
}
_EN_LOANWORD_HINTS = {"coffee", "latte", "espresso", "tea", "barista", "cocktail", "wine", "beer", "menu", "steak"}


def normalize_whitespace(text: str) -> str:
    cleaned = unicodedata.normalize("NFC", strip_invisible_chars(text))
    return _WHITESPACE_RE.sub(" ", cleaned).strip()


def strip_accents(text: str) -> str:
    replaced = strip_invisible_chars(text).replace("đ", "d").replace("Đ", "D")
    nfd = unicodedata.normalize("NFD", replaced)
    return "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")


def normalize_search_text(text: str) -> str:
    return normalize_whitespace(strip_accents(text).lower())


def normalize_category_key(raw: str) -> str:
    cleaned = normalize_whitespace(raw).lower()
    if cleaned.startswith("gcid:"):
        slug = normalize_whitespace(cleaned[5:])
        return f"gcid:{slug}"
    return normalize_search_text(cleaned)


def count_words(text: str) -> int:
    return len(_WORD_RE.findall(normalize_whitespace(text)))


def count_clauses(text: str) -> int:
    cleaned = normalize_whitespace(text)
    is_cjk_or_th = bool(_CJK_HAN_RE.search(cleaned) or _JA_KANA_RE.search(cleaned) or _TH_RE.search(cleaned))
    if is_cjk_or_th:
        parts = [p.strip() for p in re.split(r"[。！？；.!?;，,、\n]+", cleaned) if any(ch.isalpha() for ch in p)]
        return len(parts)
    parts = [p.strip() for p in _CLAUSE_SPLIT_RE.split(cleaned) if count_words(p) >= 2]
    if len(parts) >= 2:
        return len(parts)
    # Fallback: count comma-separated substantive clauses (common in concise Vietnamese reviews).
    comma_parts_4 = [p.strip() for p in cleaned.split(",") if count_words(p) >= 4]
    if len(comma_parts_4) >= 2:
        return max(len(parts), len(comma_parts_4))
    comma_parts_3 = [p.strip() for p in cleaned.split(",") if count_words(p) >= 3]
    if len(comma_parts_3) >= 3:
        return max(len(parts), len(comma_parts_3))
    return len(parts)


def _has_contiguous_en_run(tokens: list[str], min_run: int = 3) -> bool:
    run = 0
    for tok in tokens:
        if tok in _EN_STRONG_WORDS or tok in _EN_LOANWORD_HINTS:
            run += 1
            if run >= min_run:
                return True
        else:
            run = 0
    return False


def detect_language(text: str) -> ReviewLanguage:
    cleaned = normalize_whitespace(text)
    if not cleaned:
        return ReviewLanguage.UNKNOWN

    # Non-Latin scripts take unambiguous precedence when dominant.
    ko_hits = len(_KO_RE.findall(cleaned))
    ja_hits = len(_JA_KANA_RE.findall(cleaned))
    zh_hits = len(_CJK_HAN_RE.findall(cleaned))
    th_hits = len(_TH_RE.findall(cleaned))
    ru_hits = len(_RU_RE.findall(cleaned))
    alpha_total = sum(1 for ch in cleaned if ch.isalpha())
    if alpha_total == 0:
        return ReviewLanguage.UNKNOWN

    if ko_hits >= 2 and ko_hits / alpha_total >= 0.20:
        return ReviewLanguage.KO
    if ja_hits >= 2 and (ja_hits + zh_hits) / alpha_total >= 0.20:
        return ReviewLanguage.JA
    if zh_hits >= 2 and zh_hits / alpha_total >= 0.20:
        return ReviewLanguage.ZH
    if th_hits >= 2 and th_hits / alpha_total >= 0.20:
        return ReviewLanguage.TH
    if ru_hits >= 2 and ru_hits / alpha_total >= 0.20:
        return ReviewLanguage.RU

    tokens = [t.lower() for t in _WORD_RE.findall(cleaned)]
    if not tokens:
        return ReviewLanguage.OTHER

    has_vi_specific = bool(_VI_SPECIFIC_DIACRITIC_RE.search(cleaned))
    vi_func_hits = sum(1 for tok in tokens if tok in _VI_FUNCTION_WORDS)
    vi_unacc_hits = sum(1 for tok in tokens if strip_accents(tok) in _VI_UNACCENTED_WORDS)
    en_strong_hits = sum(1 for tok in tokens if tok in _EN_STRONG_WORDS)
    en_total_hits = en_strong_hits + sum(1 for tok in tokens if tok in _EN_LOANWORD_HINTS)
    de_hits = sum(1 for tok in tokens if tok in _DE_WORDS)
    fr_hits = sum(1 for tok in tokens if tok in _FR_WORDS)

    is_vi_signal = (has_vi_specific and vi_func_hits >= 1) or vi_func_hits >= 2 or vi_unacc_hits >= 3

    if is_vi_signal:
        has_mixed_en = (
            en_strong_hits >= 3
            and (en_strong_hits / max(len(tokens), 1) >= 0.09 or _has_contiguous_en_run(tokens, 3))
        )
        if has_mixed_en:
            return ReviewLanguage.MIXED
        return ReviewLanguage.VI

    if de_hits >= 3 and de_hits > en_strong_hits:
        return ReviewLanguage.DE
    if fr_hits >= 3 and fr_hits > en_strong_hits:
        return ReviewLanguage.FR

    if en_strong_hits >= 2 or (en_strong_hits >= 1 and en_total_hits >= 3):
        return ReviewLanguage.EN

    if de_hits >= 2:
        return ReviewLanguage.DE
    if fr_hits >= 2:
        return ReviewLanguage.FR

    return ReviewLanguage.OTHER


def compute_review_dedupe_key(
    *,
    platform: str,
    place_id: str | None,
    business_name: str,
    external_id: str | None,
    text_original: str,
) -> str:
    plat = normalize_whitespace(platform).lower()
    ext = normalize_whitespace(external_id) if external_id else ""
    pid = normalize_whitespace(place_id) if place_id else ""
    if ext:
        if pid:
            anchor = f"{plat}|pid:{pid}|ext:{ext}"
        else:
            anchor = f"{plat}|ext:{ext}"
    else:
        if pid:
            venue = f"pid:{pid}"
        else:
            venue = f"biz:{normalize_whitespace(business_name).lower()}"
        body = normalize_whitespace(text_original).lower()
        anchor = f"{plat}|{venue}|txt:{body}"
    return hashlib.sha256(anchor.encode("utf-8")).hexdigest()
