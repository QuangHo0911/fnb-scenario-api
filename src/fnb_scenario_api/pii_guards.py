from __future__ import annotations

import re
import unicodedata

# Matches Unicode format/zero-width characters (ZWSP, ZWNJ, ZWJ, BOM, soft hyphen, bidi marks, etc.).
_URL_RE = re.compile(
    r"(?:"
    r"\b(?:https?|hxxps?|ftp)\s*:\s*/\s*/[^\s<>\"']+"
    r"|\bwww\s*\.\s*[A-Za-z0-9-]+(?:\s*\.\s*[A-Za-z0-9-]+)+(?:\s*/[^\s<>\"']*)?"
    r"|(?<![A-Za-z0-9])(?:bit\s*\.\s*ly|tinyurl\s*\.\s*com|shorturl\s*\.\s*at)"
    r"(?:\s*/\s*[A-Za-z0-9._~%+-]+)*"
    r"(?![A-Za-z0-9])"
    r"|(?<![A-Za-z0-9])(?:t\s*\.\s*me|zalo\s*\.\s*me|goo\s*\.\s*gl|fb\s*\.\s*com|fb\s*\.\s*me)"
    r"\s*/\s*[A-Za-z0-9._~%+-]*"
    r")",
    re.IGNORECASE,
)

_EMAIL_RE = re.compile(
    r"\b(?:"
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+(?:\.|\s*(?:\[dot\]|\(dot\))\s*)[A-Za-z]{2,}"
    r"|[A-Za-z0-9._%+-]+\s*(?:\[at\]|\(at\))\s*[A-Za-z0-9.-]+"
    r"(?:\.|\s*(?:\[dot\]|\(dot\))\s*)[A-Za-z]{2,}"
    r")\b",
    re.IGNORECASE,
)

_HANDLE_RE = re.compile(
    r"\b(?:zalo|telegram|tele|tg|whatsapp|inbox|ib|dm|contact|liên\s*hệ|lien\s*he)\b"
    r"[^@\n]{0,24}(?<![A-Za-z0-9._%+-])(?P<handle>@[A-Za-z0-9_]{3,}\b)",
    re.IGNORECASE,
)

# Real Vietnamese mobile (03/05/07/08/09 + 8 digits), landline (02x + 8 digits),
# international (+84 / 84 with optional (0)), parenthesized prefix, and 1800/1900 hotlines.
# Avoids false positives on receipt/order IDs like 0000123456 or 010220260.
_PHONE_RE = re.compile(
    r"(?<!\d)(?:"
    r"\+?84[\s.\-]?(?:\(0\)[\s.\-]?)?(?:2\d|[35789])(?:[\s.\-]?\d){8,9}"
    r"|\(0(?:2\d|[35789]\d)\)[\s.\-]?\d(?:[\s.\-]?\d){6,7}"
    r"|0(?:2\d(?:[\s.\-]?\d){8}|[35789](?:[\s.\-]?\d){8})"
    r"|1[89]00(?:[\s.\-]?\d){4,6}"
    r")(?!\d)"
)

_PROMO_SPAM_RE = re.compile(
    r"(?:"
    r"\bdm\s+us\b"
    r"|\binbox\s+ngay\b"
    r"|\b(?:ib|inbox)\s+(?:minh|shop|page|ngay)\b"
    r"|\b(?:ib|inbox)\s+(?:de\s+)?nhan\b"
    r"|\bib\s+minh\s+nhan\b"
    r"|\bma\s+giam\s+gia\b"
    r"|\bvoucher\b"
    r"|\bpromo\s+code\b"
    r"|\bfree\s+(?:drink|item|dish|coffee|tea|dessert|meal)s?\s+for\s+(?:a\s+)?5[\s\-]?star\b"
    r"|\b(?:review|danh\s+gia)\s+5\s+sao\s+(?:duoc\s+)?(?:tang|nhan|free)\b"
    r"|\btang\s+nuoc\s+danh\s+gia\b"
    r")",
    re.IGNORECASE,
)


def strip_invisible_chars(text: str) -> str:
    """Remove Unicode format/zero-width characters (category 'Cf')."""
    if not text:
        return ""
    return "".join(ch for ch in text if unicodedata.category(ch) != "Cf")


def _normalize_for_promo(text: str) -> str:
    replaced = strip_invisible_chars(text).replace("đ", "d").replace("Đ", "D")
    nfd = unicodedata.normalize("NFD", replaced)
    ascii_ish = "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", ascii_ish).strip().lower()


def detect_pii_and_links(text: str) -> list[str]:
    """Return list of detected contact/link leak kinds: 'url', 'email', 'handle', 'phone'."""
    cleaned = unicodedata.normalize("NFC", strip_invisible_chars(text or ""))
    if not cleaned:
        return []
    hits: list[str] = []
    if _URL_RE.search(cleaned):
        hits.append("url")
    if _EMAIL_RE.search(cleaned):
        hits.append("email")
    if _HANDLE_RE.search(cleaned):
        hits.append("handle")
    if _PHONE_RE.search(cleaned):
        hits.append("phone")
    return hits


def has_promo_spam(text: str) -> bool:
    norm = _normalize_for_promo(text or "")
    if not norm:
        return False
    return bool(_PROMO_SPAM_RE.search(norm))


def redact_pii_and_links(text: str) -> str:
    """Redact matched URL, email, messaging handle, and phone spans after stripping invisible chars."""
    redacted = unicodedata.normalize("NFC", strip_invisible_chars(text or ""))
    if not redacted:
        return ""
    redacted = _URL_RE.sub("[REDACTED_URL]", redacted)
    redacted = _EMAIL_RE.sub("[REDACTED_EMAIL]", redacted)
    redacted = _HANDLE_RE.sub(
        lambda m: m.group(0).replace(m.group("handle"), "[REDACTED_HANDLE]"),
        redacted,
    )
    redacted = _PHONE_RE.sub("[REDACTED_PHONE]", redacted)
    return redacted
