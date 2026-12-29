from __future__ import annotations

import re

from .normalize import count_clauses, count_words, normalize_search_text, normalize_whitespace
from .pii_guards import detect_pii_and_links
from .review_quality import MIN_CHARS, MIN_CLAUSES, MIN_WORDS, MIN_WORDS_ABSOLUTE

MAX_SECONDARY_CATEGORIES = 9
MAX_CATEGORY_CODE_LENGTH = 100
_GCID_RE = re.compile(r"^gcid:[a-z][a-z0-9_]*$")
_PLACEHOLDER_VALUES = {"n/a", "na", "none", "null", "tbd", "todo", "khong co", "khac", "..."}
_PLACEHOLDER_PREFIX_RE = re.compile(r"^(?:tbd|todo)\b")
_ALNUM_RE = re.compile(r"[A-Za-zÀ-ỹĐđ0-9]")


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
