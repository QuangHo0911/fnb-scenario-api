from __future__ import annotations

import json
import os
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import httpx

_TRANSLATION_SYSTEM_PROMPT = (
    "You are a faithful translator. Translate the provided F&B customer review verbatim "
    "into natural, accurate Vietnamese. Preserve every positive and negative detail, dish name, "
    "and tone. Do NOT invent, add, omit, censor, or summarize facts. Do NOT add reviewer names, "
    "emails, phone numbers, or URLs. Return ONLY the Vietnamese translation text."
)

TranslatorFn = Callable[[str, str], str]


class TranslationProviderError(RuntimeError):
    """Raised when a translation provider is misconfigured, blocked, or unreachable."""


@dataclass
class TranslateItemResult:
    review_id: str
    language: str
    status: str  # translated_accepted | translated_rejected | translated_quarantined | dry_run | skipped_empty | error | blocked
    quality_score: int = 0
    detail: str = ""


@dataclass
class TranslateSummary:
    mode: str
    dry_run: bool
    halted_due_to_block: bool = False
    results: list[TranslateItemResult] = field(default_factory=list)

    @property
    def totals(self) -> dict[str, int]:
        return {
            "total": len(self.results),
            "promoted_accepted": sum(1 for r in self.results if r.status == "translated_accepted"),
            "became_rejected": sum(1 for r in self.results if r.status == "translated_rejected"),
            "stayed_quarantined": sum(1 for r in self.results if r.status == "translated_quarantined"),
            "dry_run": sum(1 for r in self.results if r.status == "dry_run"),
            "skipped_empty": sum(1 for r in self.results if r.status == "skipped_empty"),
            "errors": sum(1 for r in self.results if r.status == "error"),
            "blocked": sum(1 for r in self.results if r.status == "blocked"),
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "dry_run": self.dry_run,
            "halted_due_to_block": self.halted_due_to_block,
            "totals": self.totals,
            "results": [asdict(r) for r in self.results],
        }


def fetch_pending_reviews(
    api_client: httpx.Client,
    *,
    filter_status: str | None = None,
    language: str | None = None,
    business_id: str | None = None,
    limit: int | None = None,
    page_size: int = 200,
    max_pages: int = 500,
) -> list[dict[str, Any]]:
    """Fetch reviews with `translation_status=pending` from GET /v1/raw-reviews."""
    if not isinstance(page_size, int) or isinstance(page_size, bool) or not (1 <= page_size <= 200):
        raise ValueError("page_size must be between 1 and 200")
    collected: list[dict[str, Any]] = []
    offset = 0
    for _ in range(max_pages):
        params: dict[str, Any] = {
            "translation_status": "pending",
            "limit": page_size,
            "offset": offset,
        }
        if filter_status:
            params["filter_status"] = filter_status
        if language:
            params["language"] = language
        if business_id:
            params["business_id"] = business_id
        resp = api_client.get("/v1/raw-reviews", params=params)
        resp.raise_for_status()
        batch = resp.json()
        if not batch:
            break
        for row in batch:
            collected.append(row)
            if limit is not None and len(collected) >= limit:
                return collected
        if len(batch) < page_size:
            break
        offset += page_size
    else:
        raise RuntimeError(f"Exceeded max_pages={max_pages} while paginating /v1/raw-reviews")
    return collected


def export_pending_to_file(
    api_client: httpx.Client,
    out_path: Path,
    *,
    filter_status: str | None = None,
    language: str | None = None,
    business_id: str | None = None,
    limit: int | None = None,
) -> int:
    """Export pending reviews into a JSON template for zero-cost manual/batch translation."""
    rows = fetch_pending_reviews(
        api_client,
        filter_status=filter_status,
        language=language,
        business_id=business_id,
        limit=limit,
    )
    items = [
        {
            "id": r["id"],
            "language": r["language"],
            "rating": r.get("rating"),
            "filter_status": r.get("filter_status"),
            "business_id": r.get("business_id"),
            "business_name": r.get("business_name"),
            "text_original": r["text_original"],
            "text_en": r.get("text_en"),
            "text_vi": "",
        }
        for r in rows
    ]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return len(items)


def _apply_translation(
    api_client: httpx.Client,
    *,
    review_id: str,
    language: str,
    text_vi: str,
    min_score: int,
    max_age_days: int | None,
    dry_run: bool,
) -> TranslateItemResult:
    if dry_run:
        return TranslateItemResult(
            review_id=review_id,
            language=language,
            status="dry_run",
            detail="dry-run: skipped PATCH /v1/raw-reviews/{id}/translation",
        )
    payload: dict[str, Any] = {
        "text_vi": text_vi,
        "min_score": min_score,
        "max_age_days": max_age_days,
    }
    try:
        resp = api_client.patch(f"/v1/raw-reviews/{review_id}/translation", json=payload)
    except httpx.HTTPError as exc:
        return TranslateItemResult(
            review_id=review_id,
            language=language,
            status="blocked",
            detail=f"API network error: {type(exc).__name__}",
        )
    if resp.status_code in (401, 403, 429):
        return TranslateItemResult(
            review_id=review_id,
            language=language,
            status="blocked",
            detail=f"API HTTP {resp.status_code}",
        )
    if resp.status_code >= 400:
        return TranslateItemResult(
            review_id=review_id,
            language=language,
            status="error",
            detail=f"API HTTP {resp.status_code}: {resp.text[:200]}",
        )
    body = resp.json()
    fs = body.get("filter_status")
    status = (
        "translated_accepted"
        if fs == "accepted"
        else ("translated_quarantined" if fs == "quarantined" else "translated_rejected")
    )
    return TranslateItemResult(
        review_id=review_id,
        language=language,
        status=status,
        quality_score=int(body.get("quality_score") or 0),
        detail=",".join(body.get("reject_reasons") or []),
    )


def import_translations_from_file(
    api_client: httpx.Client,
    in_path: Path,
    *,
    min_score: int = 50,
    max_age_days: int | None = 730,
    rate_limit_seconds: float = 0.0,
    dry_run: bool = False,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> TranslateSummary:
    """Import filled `text_vi` translations from JSON into PATCH /v1/raw-reviews/{id}/translation."""
    raw = json.loads(in_path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("Translations JSON file must be a list of objects containing 'id' and 'text_vi'")

    summary = TranslateSummary(mode="import", dry_run=dry_run)
    for idx, entry in enumerate(raw):
        if idx > 0 and rate_limit_seconds > 0:
            sleep_fn(rate_limit_seconds)
        rid = str(entry.get("id") or "").strip()
        lang = str(entry.get("language") or "unknown").strip()
        text_vi = str(entry.get("text_vi") or "").strip()
        if not rid:
            summary.results.append(
                TranslateItemResult(review_id="", language=lang, status="error", detail="missing id")
            )
            continue
        if not text_vi:
            summary.results.append(
                TranslateItemResult(
                    review_id=rid,
                    language=lang,
                    status="skipped_empty",
                    detail="text_vi empty",
                )
            )
            continue

        res = _apply_translation(
            api_client,
            review_id=rid,
            language=lang,
            text_vi=text_vi,
            min_score=min_score,
            max_age_days=max_age_days,
            dry_run=dry_run,
        )
        summary.results.append(res)
        if res.status == "blocked":
            summary.halted_due_to_block = True
            break
    return summary


def make_gemini_translator(
    *,
    model: str = "gemini-2.5-flash",
    api_key: str | None = None,
    timeout_seconds: float = 30.0,
    http_client: httpx.Client | None = None,
) -> TranslatorFn:
    """Create an opt-in Gemini REST translator (API key read from GEMINI_API_KEY env via header)."""
    key = (api_key if api_key is not None else os.getenv("GEMINI_API_KEY", "")).strip()
    if not key:
        raise TranslationProviderError(
            "GEMINI_API_KEY is not set; export GEMINI_API_KEY or use --mode export/import."
        )
    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

    def _translate(text_original: str, language: str) -> str:
        owns = http_client is None
        client = http_client or httpx.Client(timeout=timeout_seconds)
        try:
            resp = client.post(
                endpoint,
                headers={"x-goog-api-key": key, "Content-Type": "application/json"},
                json={
                    "systemInstruction": {"parts": [{"text": _TRANSLATION_SYSTEM_PROMPT}]},
                    "contents": [
                        {
                            "role": "user",
                            "parts": [
                                {"text": f"Source language: {language}\n\n{text_original}"}
                            ],
                        }
                    ],
                    "generationConfig": {"temperature": 0.0},
                },
            )
        except httpx.HTTPError as exc:
            raise TranslationProviderError(f"Gemini network error: {type(exc).__name__}") from exc
        finally:
            if owns:
                client.close()

        if resp.status_code in (401, 403, 429):
            raise TranslationProviderError(f"Gemini HTTP {resp.status_code} (stopped safely)")
        if resp.status_code >= 400:
            raise TranslationProviderError(f"Gemini HTTP {resp.status_code}: {resp.text[:160]}")
        data = resp.json()
        candidates = data.get("candidates") or []
        parts = ((candidates[0].get("content") or {}).get("parts") or []) if candidates else []
        out = "".join(str(p.get("text") or "") for p in parts).strip()
        if not out:
            raise TranslationProviderError("Gemini returned empty translation")
        return out

    return _translate


def make_openai_translator(
    *,
    model: str = "gpt-4o-mini",
    api_key: str | None = None,
    timeout_seconds: float = 30.0,
    http_client: httpx.Client | None = None,
) -> TranslatorFn:
    """Create an opt-in OpenAI-compatible chat translator (reads OPENAI_API_KEY env)."""
    key = (api_key if api_key is not None else os.getenv("OPENAI_API_KEY", "")).strip()
    if not key:
        raise TranslationProviderError(
            "OPENAI_API_KEY is not set; export OPENAI_API_KEY or use --mode export/import."
        )
    endpoint = "https://api.openai.com/v1/chat/completions"

    def _translate(text_original: str, language: str) -> str:
        owns = http_client is None
        client = http_client or httpx.Client(timeout=timeout_seconds)
        try:
            resp = client.post(
                endpoint,
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={
                    "model": model,
                    "temperature": 0.0,
                    "messages": [
                        {"role": "system", "content": _TRANSLATION_SYSTEM_PROMPT},
                        {"role": "user", "content": f"Source language: {language}\n\n{text_original}"},
                    ],
                },
            )
        except httpx.HTTPError as exc:
            raise TranslationProviderError(f"OpenAI network error: {type(exc).__name__}") from exc
        finally:
            if owns:
                client.close()

        if resp.status_code in (401, 403, 429):
            raise TranslationProviderError(f"OpenAI HTTP {resp.status_code} (stopped safely)")
        if resp.status_code >= 400:
            raise TranslationProviderError(f"OpenAI HTTP {resp.status_code}: {resp.text[:160]}")
        data = resp.json()
        choices = data.get("choices") or []
        out = str(((choices[0].get("message") or {}).get("content")) or "").strip() if choices else ""
        if not out:
            raise TranslationProviderError("OpenAI returned empty translation")
        return out

    return _translate


def run_auto_translate(
    api_client: httpx.Client,
    *,
    mode: str,
    translator: TranslatorFn,
    filter_status: str | None = None,
    language: str | None = None,
    business_id: str | None = None,
    limit: int | None = None,
    min_score: int = 50,
    max_age_days: int | None = 730,
    rate_limit_seconds: float = 1.0,
    prefer_text_en: bool = True,
    dry_run: bool = False,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> TranslateSummary:
    """Translate pending reviews with an injected TranslatorFn and PATCH text_vi into the API."""
    rows = fetch_pending_reviews(
        api_client,
        filter_status=filter_status,
        language=language,
        business_id=business_id,
        limit=limit,
    )
    summary = TranslateSummary(mode=mode, dry_run=dry_run)
    for idx, row in enumerate(rows):
        rid = str(row["id"])
        lang = str(row.get("language") or "unknown")
        if dry_run:
            summary.results.append(
                TranslateItemResult(
                    review_id=rid,
                    language=lang,
                    status="dry_run",
                    detail="dry-run: skipped provider call and PATCH",
                )
            )
            continue
        if idx > 0 and rate_limit_seconds > 0:
            sleep_fn(rate_limit_seconds)
        pivot_en = str(row.get("text_en") or "").strip()
        if prefer_text_en and pivot_en:
            src_text = pivot_en
            src_lang = "en"
        else:
            src_text = str(row["text_original"])
            src_lang = lang
        try:
            text_vi = translator(src_text, src_lang)
        except TranslationProviderError as exc:
            summary.halted_due_to_block = True
            summary.results.append(
                TranslateItemResult(
                    review_id=rid,
                    language=lang,
                    status="blocked",
                    detail=str(exc),
                )
            )
            break

        res = _apply_translation(
            api_client,
            review_id=rid,
            language=lang,
            text_vi=text_vi,
            min_score=min_score,
            max_age_days=max_age_days,
            dry_run=False,
        )
        summary.results.append(res)
        if res.status == "blocked":
            summary.halted_due_to_block = True
            break
    return summary


def format_translate_summary(summary: TranslateSummary) -> str:
    t = summary.totals
    lines = [
        f"Translate Summary (mode={summary.mode}, dry_run={summary.dry_run}, halted={summary.halted_due_to_block})",
        f"{'review_id':<24} {'lang':<6} {'status':<24} {'score':>5}  detail",
        "-" * 96,
    ]
    for r in summary.results:
        lines.append(
            f"{r.review_id[:24]:<24} {r.language:<6} {r.status:<24} {r.quality_score:>5}  {r.detail}"
        )
    lines.append("-" * 96)
    lines.append(
        f"TOTAL={t['total']} accepted={t['promoted_accepted']} rejected={t['became_rejected']} "
        f"quarantined={t['stayed_quarantined']} dry_run={t['dry_run']} "
        f"skipped={t['skipped_empty']} errors={t['errors']} blocked={t['blocked']}"
    )
    return "\n".join(lines)
