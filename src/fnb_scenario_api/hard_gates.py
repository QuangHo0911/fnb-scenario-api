from __future__ import annotations

import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .normalize import count_clauses, count_words, normalize_search_text, normalize_whitespace
from .pii_guards import detect_pii_and_links
from .review_quality import MIN_CHARS, MIN_CLAUSES, MIN_WORDS, MIN_WORDS_ABSOLUTE

MAX_SECONDARY_CATEGORIES = 9
MAX_CATEGORY_CODE_LENGTH = 100
MAX_BUSINESS_ID_LENGTH = 160
MAX_BUSINESS_URL_LENGTH = 500
_GCID_RE = re.compile(r"^gcid:[a-z][a-z0-9_]*$")
_PLACEHOLDER_VALUES = {"n/a", "na", "none", "null", "tbd", "todo", "khong co", "khac", "..."}
_PLACEHOLDER_PREFIX_RE = re.compile(r"^(?:tbd|todo)\b")
_ALNUM_RE = re.compile(r"[A-Za-zÀ-ỹĐđ0-9]")
_TRACKING_PARAM_PREFIXES = ("utm_",)
_TRACKING_PARAMS = {"fbclid", "gclid", "igsh", "ref", "mc_cid", "mc_eid", "si"}
_SENSITIVE_QUERY_PARAMS = {
    "token",
    "access_token",
    "api_key",
    "apikey",
    "key",
    "signature",
    "sig",
    "cookie",
    "auth",
    "password",
    "secret",
}


class HardGateError(ValueError):
    def __init__(self, gate_id: str, field: str, message: str) -> None:
        self.gate_id = gate_id
        self.field = field
        self.message = message
        super().__init__(f"[{gate_id}] {field}: {message}")


def _is_placeholder_or_degenerate(cleaned: str) -> bool:
    if not cleaned:
        return True
    norm = normalize_search_text(cleaned)
    if norm in _PLACEHOLDER_VALUES or _PLACEHOLDER_PREFIX_RE.match(norm):
        return True
    return len(_ALNUM_RE.findall(cleaned)) < 2


def validate_no_pii_text(value: str, field: str) -> str:
    cleaned = normalize_whitespace(value)
    if cleaned and detect_pii_and_links(cleaned):
        raise HardGateError(
            "HG-SCN-03",
            field,
            f"{field} không được chứa URL, email, handle liên hệ hoặc số điện thoại cá nhân",
        )
    return cleaned


def validate_category_code(code: str, field: str = "category_code") -> str:
    cleaned = normalize_whitespace(code).lower()
    if len(cleaned) > MAX_CATEGORY_CODE_LENGTH or not _GCID_RE.match(cleaned):
        raise HardGateError(
            "HG-CAT-01",
            field,
            (
                f"category_code phải có định dạng 'gcid:<slug>' bắt đầu bằng chữ cái thường "
                f"và tối đa {MAX_CATEGORY_CODE_LENGTH} ký tự (nhận: '{code}')"
            ),
        )
    return cleaned


def validate_secondary_categories(codes: list[str]) -> list[str]:
    deduped: list[str] = []
    for raw in codes:
        c = validate_category_code(raw, field="secondary_categories")
        if c not in deduped:
            deduped.append(c)
    if len(deduped) > MAX_SECONDARY_CATEGORIES:
        raise HardGateError(
            "HG-CAT-02",
            "secondary_categories",
            f"Google Maps/GBP chỉ cho phép tối đa {MAX_SECONDARY_CATEGORIES} secondary category",
        )
    return deduped


def validate_scenario_title(title: str) -> str:
    cleaned = normalize_whitespace(title)
    if _is_placeholder_or_degenerate(cleaned) or len(cleaned) < 6 or len(cleaned) > 160:
        raise HardGateError(
            "HG-SCN-01",
            "scenario_title",
            "scenario_title phải dài 6–160 ký tự và không được dùng giá trị giữ chỗ",
        )
    return validate_no_pii_text(cleaned, "scenario_title")


def validate_business_name(name: str) -> str:
    cleaned = normalize_whitespace(name)
    if _is_placeholder_or_degenerate(cleaned):
        raise HardGateError(
            "HG-SCN-02",
            "business_name",
            "business_name bắt buộc khác rỗng và không phải placeholder",
        )
    return validate_no_pii_text(cleaned, "business_name")


def validate_business_id(value: str) -> str:
    cleaned = normalize_whitespace(value)
    if _is_placeholder_or_degenerate(cleaned):
        raise HardGateError(
            "HG-BIZ-01",
            "business_id",
            "business_id không được để trống hoặc dùng giá trị giữ chỗ",
        )
    if len(cleaned) > MAX_BUSINESS_ID_LENGTH:
        raise HardGateError(
            "HG-BIZ-01",
            "business_id",
            f"business_id tối đa {MAX_BUSINESS_ID_LENGTH} ký tự",
        )
    if any(ch.isspace() for ch in cleaned):
        raise HardGateError(
            "HG-BIZ-01",
            "business_id",
            "business_id không được chứa khoảng trắng",
        )
    if "://" in cleaned or cleaned.lower().startswith("www."):
        raise HardGateError(
            "HG-BIZ-01",
            "business_id",
            "business_id không phải URL — hãy đặt đường dẫn vào trường business_url",
        )
    if detect_pii_and_links(cleaned):
        raise HardGateError(
            "HG-BIZ-01",
            "business_id",
            "business_id không được chứa email, handle liên hệ, URL hoặc số điện thoại cá nhân",
        )
    return cleaned


def validate_and_sanitize_business_url(url: str) -> str:
    cleaned = normalize_whitespace(url)
    if _is_placeholder_or_degenerate(cleaned):
        raise HardGateError(
            "HG-BIZ-02",
            "business_url",
            "business_url không được dùng giá trị giữ chỗ",
        )
    parts = urlsplit(cleaned)
    scheme = parts.scheme.lower()
    if scheme not in ("http", "https") or not parts.hostname:
        raise HardGateError(
            "HG-BIZ-02",
            "business_url",
            "business_url bắt buộc là URL hợp lệ dùng http:// hoặc https://",
        )
    if parts.username is not None or parts.password is not None:
        raise HardGateError(
            "HG-BIZ-02",
            "business_url",
            "business_url không được chứa thông tin đăng nhập (user:pass@)",
        )
    filtered_query: list[tuple[str, str]] = []
    for key, val in parse_qsl(parts.query, keep_blank_values=True):
        key_l = key.strip().lower()
        if key_l in _SENSITIVE_QUERY_PARAMS:
            raise HardGateError(
                "HG-BIZ-02",
                "business_url",
                f"business_url chứa tham số nhạy cảm bị chặn: '{key}'",
            )
        if key_l in _TRACKING_PARAMS or key_l.startswith(_TRACKING_PARAM_PREFIXES):
            continue
        filtered_query.append((key, val))

    sanitized = urlunsplit(
        (scheme, parts.netloc, parts.path, urlencode(filtered_query, doseq=True), "")
    )
    if len(sanitized) > MAX_BUSINESS_URL_LENGTH:
        raise HardGateError(
            "HG-BIZ-02",
            "business_url",
            f"business_url sau chuẩn hóa tối đa {MAX_BUSINESS_URL_LENGTH} ký tự",
        )
    return sanitized


def validate_highlights(likes: list[str], dislikes: list[str]) -> tuple[list[str], list[str]]:
    clean_likes: list[str] = []
    for item in likes:
        cleaned = validate_no_pii_text(item, "highlights.likes")
        if cleaned:
            clean_likes.append(cleaned)
    clean_dislikes: list[str] = []
    for item in dislikes:
        cleaned = validate_no_pii_text(item, "highlights.dislikes")
        if cleaned:
            clean_dislikes.append(cleaned)
    return clean_likes, clean_dislikes


def validate_scenario_description(desc: str) -> str:
    cleaned = normalize_whitespace(desc)
    words = count_words(cleaned)
    chars = len(cleaned)
    clauses = count_clauses(cleaned)
    if (
        words < MIN_WORDS_ABSOLUTE
        or (words < MIN_WORDS and chars < MIN_CHARS)
        or clauses < MIN_CLAUSES
    ):
        raise HardGateError(
            "HG-SCN-03",
            "scenario_description",
            f"scenario_description chưa đủ chi tiết (words={words}, chars={chars}, clauses={clauses})",
        )
    if detect_pii_and_links(cleaned):
        raise HardGateError(
            "HG-SCN-03",
            "scenario_description",
            "scenario_description không được chứa URL, email, handle liên hệ hoặc số điện thoại cá nhân",
        )
    return cleaned


def validate_raw_review_ids(ids: list[str]) -> list[str]:
    deduped = list(dict.fromkeys(cleaned for i in ids if i and (cleaned := normalize_whitespace(i))))
    if not deduped:
        raise HardGateError(
            "HG-SCN-04",
            "raw_review_ids",
            "Mỗi scenario bắt buộc liên kết ít nhất 1 raw_review_id đã được duyệt (accepted)",
        )
    return deduped
