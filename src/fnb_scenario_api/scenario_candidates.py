from __future__ import annotations

import re
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime
from typing import Any

from .normalize import normalize_search_text

# Order prioritizes concrete operational pain/touchpoints over generic beverage/ambience tags.
_ASPECT_PRIORITY: tuple[str, ...] = (
    "wait_time",
    "hygiene",
    "reservation",
    "music_acoustic",
    "seating_flow",
    "pricing_value",
    "service",
    "food_quality",
    "beverage",
    "ambience",
)

_ASPECT_LABELS_VI: dict[str, str] = {
    "wait_time": "thời gian chờ",
    "hygiene": "vệ sinh",
    "reservation": "đặt bàn / tiếp cận",
    "music_acoustic": "âm thanh / độ ồn",
    "seating_flow": "chỗ ngồi & lối đi",
    "pricing_value": "giá cả & giá trị",
    "service": "phục vụ / nhân viên",
    "food_quality": "chất lượng đồ ăn",
    "beverage": "chất lượng đồ uống",
    "ambience": "không gian & bầu không khí",
}

# Theme rules: (code, label_vi, norm_pattern, accented_pattern_or_None, check_negation).
# - `norm_pattern` matches accent-stripped lowercase text (EN + safe multi-word VI).
# - `accented_pattern` matches NFC accented lowercase text to avoid VI homograph collisions
#   (e.g. `bẩn` vs `bàn`, `gián` vs `không gian`, `chậm` vs `chăm`, `mắc` vs `mặc`).
_NEGATION_BEFORE_RE = re.compile(
    r"(?:\b(?:khong|chua|chang|ko|k|no|not|never|hardly|barely|without|isn't|wasn't|aren't|don't|didn't)\b"
    r"|không|chưa|chẳng)(?:\s+\w+){0,2}\s*$"
)

_THEME_RULES: tuple[tuple[str, str, re.Pattern[str] | None, re.Pattern[str] | None, bool], ...] = (
    (
        "seating_comfort",
        "ghế ngồi / độ thoải mái khi ngồi lâu",
        re.compile(
            r"\b(uncomfortable|hard seats?|no backrest|back pain|ghe cung|ghe kho chiu|khong co tua lung|dau lung)\b"
        ),
        None,
        True,
    ),
    (
        "stairs_access",
        "lối lên cầu thang / khó tìm quán",
        re.compile(
            r"\b(hard to find|difficult to find|no elevator|no lift|got lost|kho tim|bi lac|khong co thang may|chua co thang may)\b"
        ),
        re.compile(r"\b(khó tìm|bị lạc|không có thang máy|chưa có thang máy|lối vào.*khuất)\b"),
        True,
    ),
    (
        "work_study_friendly",
        "làm việc / học tập & Wi-Fi ổ cắm",
        re.compile(
            r"\b(laptop|lam viec|hoc tap|co working|coworking|remote work|work friendly|good for work|great for work|"
            r"working|study|studying|wifi|wi-fi|outlet|plug|power socket|o cam|ban dai|anh sang tu nhien|natural light)\b"
        ),
        None,
        False,
    ),
    (
        "slow_or_forgotten_order",
        "lên món chậm / chờ lâu / quên đơn",
        re.compile(
            r"\b(cho lau|qua lau|doi lau|quen order|quen don|long wait|waited|waiting|"
            r"25 min|30 min|40 min|45 min|1 hour|forgot|forgotten|took forever|delay|slow service|service is slow|service was slow)\b"
        ),
        re.compile(r"\b(chờ lâu|đợi lâu|quá lâu|phục vụ chậm|lên món chậm|ra món chậm|quên đơn|quên order)\b"),
        True,
    ),
    (
        "parking_traffic",
        "gửi xe / chỗ đậu xe",
        re.compile(r"\b(gui xe|dau xe|bai xe|do xe|parking|motorbike|xe may|ve xe|giu xe)\b"),
        None,
        False,
    ),
    (
        "crowded_noisy",
        "đông khách / ồn ào",
        re.compile(
            r"\b(too crowded|very crowded|really crowded|packed|super noisy|very noisy|quite noisy|too loud|"
            r"hard to find a seat|no seat|no tables|qua dong|rat dong|on ao|kha on|het cho|kin cho)\b"
        ),
        re.compile(r"\b(quá đông|rất đông|ồn ào|khá ồn|hết chỗ|kín chỗ)\b"),
        True,
    ),
    (
        "breakfast_brunch",
        "bữa sáng / brunch & đồ ăn",
        re.compile(
            r"\b(bua sang|an sang|brunch|breakfast|egg benedict|eggs benedict|croissant|pancake|bruschetta|"
            r"sourdough|banh mi|sandwich|salad|bacon|sausage|pasta|toast|burger)\b"
        ),
        None,
        False,
    ),
    (
        "specialty_coffee_craft",
        "cà phê đặc sản / pha chế thủ công",
        re.compile(
            r"\b(pour over|hand drip|cold brew|espresso|specialty coffee|ca phe dac san|rang xay|roast|"
            r"single origin|aeropress|chemex|v60|syphon|latte|cappuccino|flat white|salted coffee|ca phe muoi|brew bar|barista)\b"
        ),
        None,
        False,
    ),
    (
        "price_expensive",
        "giá cao so với kỳ vọng",
        re.compile(
            r"\b(gia cao|kha dat|hoi dat|rat dat|qua dat|expensive|overpriced|pricey|not worth|khong dang|a bit pricey|bit expensive)\b"
        ),
        re.compile(r"\b(giá cao|khá đắt|hơi đắt|rất đắt|quá đắt|hơi mắc|quá mắc|rất mắc|không đáng)\b"),
        True,
    ),
    (
        "price_reasonable",
        "giá hợp lý / xứng đáng",
        re.compile(
            r"\b(gia hop ly|gia on|gia phai chang|xung dang|reasonable price|good price|fair price|affordable|worth the price|worth it)\b"
        ),
        None,
        True,
    ),
    (
        "staff_attitude_issue",
        "thái độ phục vụ chưa tốt",
        re.compile(
            r"\b(thai do|kho chiu|tho o|khong than thien|tho lo|thieu chuyen nghiep|rude|unfriendly|"
            r"inattentive|ignored|dismissive|bad attitude|poor service|terrible service|bad service|unwelcoming)\b"
        ),
        None,
        False,
    ),
    (
        "staff_friendly_attentive",
        "nhân viên thân thiện / tư vấn nhiệt tình",
        re.compile(
            r"\b(than thien|nhiet tinh|chu dao|tu van|goi y|de thuong|friendly|attentive|helpful|welcoming|nice staff|great staff|kind|polite)\b"
        ),
        None,
        True,
    ),
    (
        "hygiene_restroom_ac",
        "vệ sinh / nhà vệ sinh / điều hòa",
        re.compile(
            r"\b(ve sinh|nha ve sinh|toilet|restroom|bathroom|dirty|filthy|sach se|"
            r"dieu hoa|may lanh|air con|aircon|hot inside|cold inside|odor|bad smell|smelly|cockroach|insect)\b"
        ),
        re.compile(r"\b(bẩn|gián|ruồi|mùi hôi|hôi|nhà vệ sinh|máy lạnh|điều hòa)\b"),
        True,
    ),
    (
        "payment_issue",
        "thanh toán / hóa đơn",
        re.compile(
            r"\b(thanh toan|hoa don|bill|receipt|credit card|cash only|tien mat|chuyen khoan|payment|overcharge|service charge|vat)\b"
        ),
        None,
        False,
    ),
)

_UPSTAIRS_SETTING_RE = re.compile(
    r"\b(cau thang|stair|stairs|staircase|upstairs|second floor|third floor|3rd floor|2nd floor|lau 2|lau 3|tang 2|tang 3|loft)\b"
)
_VALUE_ENDORSE_RE = re.compile(r"\b(worth it|worth the price|xung dang|gia hop ly|reasonable price|fair price)\b")
_MILD_BUSY_RE = re.compile(r"\b(gets busier|getting busier|cang ve trua cang dong|dong hon ve sau)\b")

_CATEGORICAL_SUMMARY_KEYS: tuple[str, ...] = (
    "meal_type",
    "price_per_person",
    "order_type",
    "wait_time",
    "noise_level",
    "group_size",
)


def derive_review_sentiment(rating: int | None, sub_ratings: dict[str, int] | None = None) -> str:
    """Classify a single review as negative / mixed / positive using rating + sub_ratings contrast."""
    sr_vals = [v for v in (sub_ratings or {}).values() if isinstance(v, int) and not isinstance(v, bool)]
    if rating is not None:
        if rating <= 2:
            return "negative"
        if rating == 3:
            return "mixed"
        # High headline rating with sharp low sub-rating reveals a real mixed CX scenario.
        if sr_vals and (min(sr_vals) <= 2 or (max(sr_vals) - min(sr_vals) >= 2)):
            return "mixed"
        return "positive"
    if sr_vals:
        avg = sum(sr_vals) / len(sr_vals)
        if avg <= 2.5:
            return "negative"
        if avg < 3.8 or (max(sr_vals) - min(sr_vals) >= 2):
            return "mixed"
        return "positive"
    return "mixed"


def pick_primary_aspect(detected_aspects: list[str] | None) -> str:
    present = set(detected_aspects or [])
    for aspect in _ASPECT_PRIORITY:
        if aspect in present:
            return aspect
    return "general"


def _pattern_matches(pattern: re.Pattern[str] | None, text: str, *, check_negation: bool) -> bool:
    if pattern is None:
        return False
    for match in pattern.finditer(text):
        if check_negation:
            prefix = text[max(0, match.start() - 28) : match.start()]
            if _NEGATION_BEFORE_RE.search(prefix):
                continue
        return True
    return False


def detect_theme(row: dict[str, Any], primary_aspect: str) -> tuple[str, str]:
    text_blob = " ".join(
        str(part)
        for part in (row.get("text_vi") or "", row.get("text_en") or "", row.get("text_original") or "")
        if part
    )
    raw_lower = unicodedata.normalize("NFC", text_blob.lower())
    norm = normalize_search_text(text_blob)
    sentiment = derive_review_sentiment(row.get("rating"), row.get("sub_ratings"))

    # For positive reviews, prioritize substantive highlights (workspace, brunch, coffee, staff)
    # ahead of neutral upstairs/wayfinding mentions so praise isn't mislabeled as "hard to find".
    rules = _THEME_RULES
    if sentiment == "positive":
        deferred = {"stairs_access", "crowded_noisy", "slow_or_forgotten_order", "price_expensive"}
        rules = tuple(r for r in _THEME_RULES if r[0] not in deferred) + tuple(
            r for r in _THEME_RULES if r[0] in deferred
        )

    for code, label_vi, norm_pat, acc_pat, check_neg in rules:
        if code == "staff_attitude_issue" and sentiment == "positive":
            continue
        if code == "staff_friendly_attentive" and sentiment == "negative":
            continue
        if code == "price_expensive" and sentiment == "positive" and _VALUE_ENDORSE_RE.search(norm):
            continue
        if code == "crowded_noisy" and sentiment == "positive" and _MILD_BUSY_RE.search(norm):
            continue
        if _pattern_matches(acc_pat, raw_lower, check_negation=check_neg) or _pattern_matches(
            norm_pat, norm, check_negation=check_neg
        ):
            return code, label_vi

    if sentiment == "positive" and _UPSTAIRS_SETTING_RE.search(norm):
        return "upstairs_loft_space", "không gian trên lầu / vị trí ẩn mình"

    fallback_label = _ASPECT_LABELS_VI.get(primary_aspect, "trải nghiệm chung")
    return f"aspect_{primary_aspect}", fallback_label


def _build_draft_title_vi(sentiment: str, theme_label: str, count: int) -> str:
    prefix = {
        "negative": "Điểm đau",
        "mixed": "Trải nghiệm trái chiều",
        "positive": "Điểm sáng",
    }.get(sentiment, "Ghi nhận")
    return f"{prefix}: {theme_label} ({count} review)"


def _parse_iso(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return value
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


def _display_snippet(row: dict[str, Any], max_chars: int = 320) -> str:
    raw = str(row.get("text_vi") or row.get("text_en") or row.get("text_original") or "").strip()
    if len(raw) <= max_chars:
        return raw
    return raw[: max_chars - 1].rstrip() + "…"


def cluster_scenario_candidates(
    reviews: list[dict[str, Any]],
    *,
    min_group_size: int = 2,
    max_examples: int = 8,
) -> dict[str, Any]:
    """Deterministically group accepted Layer 1 reviews into Layer 2 scenario candidate drafts.

    Read-only: does NOT call external LLMs and does NOT write to POST /v1/scenarios.
    """
    if isinstance(min_group_size, bool) or not isinstance(min_group_size, int) or min_group_size < 1:
        raise ValueError("min_group_size must be an integer >= 1")
    if isinstance(max_examples, bool) or not isinstance(max_examples, int) or max_examples < 1:
        raise ValueError("max_examples must be an integer >= 1")

    buckets: dict[tuple[str, str, str, str, str], list[tuple[dict[str, Any], str, str]]] = defaultdict(list)
    for row in reviews:
        bid = str(row.get("business_id") or row.get("place_id") or row.get("business_name") or "unknown").strip()
        cat = str(row.get("primary_category_code") or "unclassified").strip().lower()
        loc = str(row.get("location") or "").strip().upper()
        sentiment = derive_review_sentiment(row.get("rating"), row.get("sub_ratings"))
        primary_aspect = pick_primary_aspect(row.get("detected_aspects"))
        theme_code, theme_label = detect_theme(row, primary_aspect)
        buckets[(bid, cat, loc, sentiment, theme_code)].append((row, primary_aspect, theme_label))

    candidates: list[dict[str, Any]] = []
    skipped_small_groups = 0
    skipped_small_reviews = 0

    for (bid, cat, loc, sentiment, theme_code), members in buckets.items():
        if len(members) < min_group_size:
            skipped_small_groups += 1
            skipped_small_reviews += len(members)
            continue

        rows = [m[0] for m in members]
        first = rows[0]
        theme_label = members[0][2]
        rating_vals = [r["rating"] for r in rows if isinstance(r.get("rating"), int) and not isinstance(r.get("rating"), bool)]
        dates = [d for d in (_parse_iso(r.get("published_at")) for r in rows) if d is not None]

        aspects_ctr: Counter[str] = Counter()
        stages_ctr: Counter[str] = Counter()
        sub_totals: dict[str, list[int]] = defaultdict(list)
        attr_counters: dict[str, Counter[str]] = defaultdict(Counter)
        dishes_ctr: Counter[str] = Counter()
        owner_resp_cnt = 0

        for r in rows:
            for a in r.get("detected_aspects") or []:
                aspects_ctr[a] += 1
            for st in r.get("detected_journey_stages") or []:
                stages_ctr[st] += 1
            sr = r.get("sub_ratings") or {}
            if isinstance(sr, dict):
                for sk, sv in sr.items():
                    if isinstance(sv, int) and not isinstance(sv, bool):
                        sub_totals[sk].append(sv)
            attrs = r.get("review_attributes") or {}
            if isinstance(attrs, dict):
                for ak in _CATEGORICAL_SUMMARY_KEYS:
                    val = attrs.get(ak)
                    if isinstance(val, str) and val.strip():
                        attr_counters[ak][val.strip()] += 1
                    elif isinstance(val, list):
                        for item in val:
                            if isinstance(item, str) and item.strip():
                                attr_counters[ak][item.strip()] += 1
                rd = attrs.get("recommended_dishes")
                if isinstance(rd, list):
                    for dish in rd:
                        if isinstance(dish, str) and dish.strip():
                            dishes_ctr[dish.strip()] += 1
            if r.get("owner_response"):
                owner_resp_cnt += 1

        # Rank examples: prefer owner responses, higher quality_score, likes, and recency.
        def _sort_key(r: dict[str, Any]) -> tuple[int, int, int, float]:
            dt = _parse_iso(r.get("published_at"))
            return (
                1 if r.get("owner_response") else 0,
                int(r.get("quality_score") or 0),
                int(r.get("likes_count") or 0),
                dt.timestamp() if dt else 0.0,
            )

        ranked = sorted(rows, key=_sort_key, reverse=True)
        examples = [
            {
                "raw_review_id": r["id"],
                "rating": r.get("rating"),
                "language": r.get("language"),
                "quality_score": r.get("quality_score"),
                "published_at": r.get("published_at"),
                "has_owner_response": bool(r.get("owner_response")),
                "snippet": _display_snippet(r),
            }
            for r in ranked[:max_examples]
        ]

        top_aspects = [a for a, _ in aspects_ctr.most_common(5)]
        top_stages = [s for s, _ in stages_ctr.most_common(5)]
        sub_avg = {k: round(sum(v) / len(v), 3) for k, v in sorted(sub_totals.items()) if v}
        common_attrs: dict[str, Any] = {
            k: dict(c.most_common(5)) for k, c in sorted(attr_counters.items()) if c
        }
        if dishes_ctr:
            common_attrs["recommended_dishes"] = dict(dishes_ctr.most_common(8))

        candidates.append(
            {
                "business_id": bid if bid != "unknown" else None,
                "business_name": first.get("business_name") or "",
                "business_url": next((r.get("business_url") for r in rows if r.get("business_url")), None),
                "location": loc,
                "district": next((r.get("district") for r in rows if r.get("district")), None),
                "primary_category_code": cat if cat != "unclassified" else None,
                "sentiment": sentiment,
                "theme_code": theme_code,
                "theme_label_vi": theme_label,
                "proposed_title_vi": _build_draft_title_vi(sentiment, theme_label, len(rows)),
                "review_count": len(rows),
                "rating_avg": round(sum(rating_vals) / len(rating_vals), 3) if rating_vals else None,
                "date_min": min(dates).isoformat() if dates else None,
                "date_max": max(dates).isoformat() if dates else None,
                "aspects": top_aspects,
                "journey_stages": top_stages,
                "sub_ratings_avg": sub_avg,
                "common_attributes": common_attrs,
                "has_owner_response_count": owner_resp_cnt,
                "raw_review_ids": [r["id"] for r in ranked],
                "sample_reviews": examples,
                "needs_human_review": True,
                "ready_for_post_payload": {
                    "scenario_title": _build_draft_title_vi(sentiment, theme_label, len(rows)),
                    "business_name": first.get("business_name") or "",
                    "business_id": bid if bid != "unknown" else None,
                    "business_url": next((r.get("business_url") for r in rows if r.get("business_url")), None),
                    "primary_category_code": cat if cat != "unclassified" else None,
                    "location": loc,
                    "district": next((r.get("district") for r in rows if r.get("district")), None),
                    "sentiment": sentiment,
                    "aspects": top_aspects,
                    "journey_stages": top_stages,
                    "scenario_description": "",
                    "highlights": {"likes": [], "dislikes": []},
                    "raw_review_ids": [r["id"] for r in ranked],
                },
            }
        )

    # Sort: surface high-signal negative/mixed pain points alongside high-volume themes.
    sentiment_order = {"negative": 0, "mixed": 1, "positive": 2}
    candidates.sort(key=lambda c: (-c["review_count"], sentiment_order.get(c["sentiment"], 9), c["theme_code"]))
    for idx, cand in enumerate(candidates, start=1):
        cand["candidate_id"] = f"cand_{idx:03d}"

    return {
        "total_input_reviews": len(reviews),
        "total_candidates": len(candidates),
        "clustered_reviews": sum(c["review_count"] for c in candidates),
        "skipped_small_groups": skipped_small_groups,
        "skipped_small_reviews": skipped_small_reviews,
        "min_group_size": min_group_size,
        "candidates": candidates,
    }


def render_candidates_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Bản nháp ứng viên CX Scenarios (Lớp 2) — Chờ duyệt",
        "",
        f"- Tổng review đầu vào (`accepted`): **{report['total_input_reviews']}**",
        f"- Số cụm ứng viên (`min_group_size={report['min_group_size']}`): **{report['total_candidates']}**",
        f"- Số review nằm trong cụm: **{report['clustered_reviews']}** (bỏ lẻ {report['skipped_small_reviews']} review trong {report['skipped_small_groups']} cụm nhỏ)",
        "- Lưu ý: **chưa ghi** vào `POST /v1/scenarios`. Duyệt tiêu đề, viết mô tả tiếng Việt ngắn gọn, rồi mới đẩy chính thức.",
        "",
    ]
    for c in report["candidates"]:
        lines.append(
            f"## {c['candidate_id']} — {c['proposed_title_vi']} "
            f"[`{c['sentiment']}` · TB `{c['rating_avg']}`★ · `{c['review_count']}` review]"
        )
        lines.append(
            f"- **Quán:** {c['business_name']} (`{c['business_id']}`) · `{c['primary_category_code']}` · `{c['location']}`"
        )
        lines.append(
            f"- **Khía cạnh:** {', '.join(c['aspects']) or '—'} | **Giai đoạn:** {', '.join(c['journey_stages']) or '—'}"
        )
        if c["sub_ratings_avg"]:
            sr = ", ".join(f"{k}: {v}" for k, v in c["sub_ratings_avg"].items())
            lines.append(f"- **Sub-ratings TB:** {sr}")
        if c["has_owner_response_count"]:
            lines.append(f"- **Có phản hồi chủ quán:** {c['has_owner_response_count']} bài")
        if c["date_min"] or c["date_max"]:
            lines.append(f"- **Thời gian:** `{(c['date_min'] or '')[:10]}` → `{(c['date_max'] or '')[:10]}`")
        lines.append("- **Trích dẫn mẫu:**")
        for ex in c["sample_reviews"][:4]:
            tag = " *(có phản hồi quán)*" if ex["has_owner_response"] else ""
            lines.append(
                f"  - `{ex['raw_review_id']}` ({ex['rating']}★, {ex['language']}, điểm `{ex['quality_score']}`){tag}: {ex['snippet']}"
            )
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
