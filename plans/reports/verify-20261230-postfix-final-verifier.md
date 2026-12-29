# Independent Post-Fix Verification Report (`V7`) — `fnb-scenario-api`

- **Run ID:** `fnb-scenario-audit-20261230-01`
- **Role:** `VERIFY` (Final Independent Verifier — fresh clean-context session; NOT the fixer)
- **Workspace:** `/Users/apple/Products/fnb-scenario-api`
- **Report path:** `plans/reports/verify-20261230-postfix-final-verifier.md`
- **Acceptance IDs addressed:** `A1, A2, A3, A4, A5, A6 · C1, C2, C3, C6 · V1, V2, V3, V4, V5, V6, V7`
- **Verdict:** **`FAIL`** *(38 of 39 `FIXED` defects verified `PASS`, 1 `DEFERRED` [`CHK1-08`], **1 `FAIL` / newly introduced `HIGH` regression [`NEW-REG-01`]** in `CHK2-02`'s `_is_keyword_stuffing` heuristic breaking `A3` and `V3`, plus 3 `LOW` follow-up findings [`NEW-02`, `NEW-03`, `NEW-04`]).*

---

## 1. Unverified Items (Read First)

- **UNKNOWN — Live PostgreSQL runtime execution:** No PostgreSQL instance is configured in this environment. Only offline PostgreSQL `--sql` emission (`upgrade head` and `downgrade 0002_hardening_constraints:0001_initial_schema`) was executed; live runtime behavior of `VARCHAR(100)` truncation, `TIMESTAMPTZ`, `JSON(none_as_null=True)`, `ON DELETE RESTRICT`, and `CHECK` constraints on PostgreSQL was **not** verified.
- **UNKNOWN — Concurrent multi-worker write races:** Parallel HTTP/DB writes against `seed_core_vn_categories`, `_upsert_alias`, `_get_or_create_mapping`, or `bulk_import_categories` were **not** load-tested.
- **UNKNOWN — Real-world Google Maps review corpus precision/recall:** Only synthetic Vietnamese, English, and mixed reviews (plus the two user cafe example reviews) were probed; no scraped corpus was used.
- **UNKNOWN — `CHK1-08` (`server_default` on 38 non-PK columns):** Intentionally `DEFERRED` by the fixer; direct SQL inserts omitting defaulted columns remain unverified/unsupported.
- **UNKNOWN — Live `uvicorn` TCP server:** API checks ran via FastAPI `TestClient`, not a live TCP `uvicorn` process.
- **UNKNOWN — Exact text of Checker 2's 4 private `vi_concise_*` sample strings:** Checker 2's report listed scores (74–87) without verbatim text, so independent Vietnamese concise review samples were authored and probed directly (which caught `NEW-REG-01`).

---

## 2. Executive Summary & Evidence Ledger

- **Weakest link (1 line):** The newly added `_is_keyword_stuffing` rule (`src/fnb_scenario_api/review_quality.py:234-254,320-326,416-417`) rejects authentic 25–41-word Vietnamese and dense English F&B reviews scoring `60–78/100` with `HG-REV-03: keyword-stuffing or non-natural prose`, while still letting keyword stuffing padded with 6 stopwords pass at `97/100`.
- **FACT (directly observed this session):**
  - Pin `plans/pin/wave2-postfix-pin.sha256` has **42 entries**, all **`OK`** before and after verification.
  - `plans/reports/fix-20261230-wave1-fixer-1.md` exists and ended cleanly with `Status: DONE`.
  - Uncached `uv run pytest -v --cache-clear` exited **`0`**: **`30 passed, 1 warning in 1.40s`** (0 skipped, 0 xfailed).
  - Alembic cycle on `/tmp/fnb_vfinal_mig.db` (`upgrade head → alembic check → downgrade 0001_initial_schema → upgrade head → downgrade base → upgrade head`) exited **`0`**; `alembic check` printed `No new upgrade operations detected.`; `compare_metadata(..., compare_type=True, compare_server_default=True)` returned `[]`; `PRAGMA foreign_keys == 1`; `PRAGMA foreign_key_check == []`.
  - Percent-encoded URL check (`sqlite:////tmp/fnb_vfinal_pct%20dir/test%25db.db`) exited **`0`** and migrated `/tmp/fnb_vfinal_pct dir/test%db.db`.
  - Offline PostgreSQL `--sql` `upgrade head` exited **`0`** (209 lines); offline PostgreSQL `--sql` `downgrade 0002_hardening_constraints:0001_initial_schema` exited **`0`** (48 lines) **but emitted wrong FK constraint names to drop** (`NEW-02`, LOW).
  - Metadata inspection confirmed: **11/11** non-nullable `JSON` columns have `none_as_null=True`, **15/15** timestamp columns use `UTCDateTime`, **15** `CheckConstraint`s exist across the schema, both `source_category_mappings.category_code` and `raw_reviews.primary_category_code` have `ON DELETE RESTRICT`, and `ix_source_category_mappings_category_code` exists.
  - `AUTO_CREATE_SCHEMA=false` with both `AUTO_SEED_CATEGORIES=false` (`[]`) and `true` (exact 3 core `gcid:*` categories) booted cleanly after `alembic upgrade head`; OpenAPI serves **`15` paths / `18` operations**, declares `409` on `POST /v1/categories` and `404` on all 5 detail/update routes, removes `ErrorDetail`, and has clean summaries (no `"Endpoint"` suffix).
  - `python3 /Users/apple/opc/spine/public_firewall.py /Users/apple/Products/fnb-scenario-api` exited **`0`**: `AGENT_OK: Sạch — không thấy lộ mật khẩu/từ khóa cấm trong fnb-scenario-api`.
  - All `/tmp/fnb_vfinal_*` artifacts were removed and no stray `*.db` / `*.sqlite*` files exist in the repo root.
- **INFERENCE:** Fixing `NEW-REG-01` (recalibrating `_is_keyword_stuffing` for Vietnamese/multi-syllable concise prose and detecting list-like syntax/punctuation/missing verbs rather than raw `<15%` English-style connector ratio) will restore `A3` and `V3` without weakening `HG-REV-01..05`.
- **ASSUMPTION:** Fixer's policy decisions documented in `docs/spec.md` (redacting PII on rejected `raw_reviews`, keeping public venue `address` allowed on `raw_reviews`, keeping `status=open` as default on `GET /v1/quarantine` with `status=all`, and soft-deactivation keeping historical scenarios readable) are accepted by the requester.

---

## 3. Own Acceptance Table (`A1..A6, C1..C3, C6, V1..V7`)

| ID | Status | Evidence Summary (`FACT` unless labeled) |
|---|---|---|
| **A1** | **PASS** | 2-layer schema (`raw_reviews` → `scenario_reviews` → `scenarios`), 1-1 & N-1 consistency `CheckConstraint`, `UTCDateTime` (zero span on `+07:00` vs `Z`, mixed aware/reloaded session OK), `passive_deletes="all"` raises `IntegrityError`, `source.platform="mixed"`, `linked_reviews` provenance & `ORDER BY (linked_at, raw_review_id)`. *(Minor note `NEW-04`: ignored quarantine leaves `filter_status="quarantined"` until reopened.)* |
| **A2** | **PASS** | Strict `HCM\|HAN\|DAD`, exact 3 core VN categories seeded (`gcid:cafe`, `gcid:steak_house`, `gcid:live_music_bar`), `Ramen`/`Ramen` and `Banh mi`/`Bánh mì` return `201`, `bulk-import` handles duplicate `category_code`s, EN/VI collisions, `source` default/update, and `aliases_skipped_conflict` with `200`, `category_code > 100` / `gcid:123` / `gcid:__` rejected `422`. |
| **A3** | **FAIL** | Both user cafe examples pass (`ex1=79`, `ex2=65`), `CHK2-01` non-F&B VI/EN rejected with `HG-REV-04`, `CHK2-06/07/08/11/13/14` pass, and order IDs `0000123456`/`010220260` are allowed. **FAIL due to `NEW-REG-01` (HIGH):** `_is_keyword_stuffing` (`review_quality.py:234-254,320-326,416-417`) falsely rejects authentic 25–41-word Vietnamese and dense English F&B reviews scoring `60–78/100` while letting 6-stopword-padded stuffing pass at `97/100`. *(Also LOW note `NEW-03`: `"inbox để nhận giảm giá 50%"` bypasses `_PROMO_SPAM_RE`.)* |
| **A4** | **PASS** | Unknown/inactive categories fail-close into quarantine (`CATEGORY_PENDING_REVIEW`/`CATEGORY_INACTIVE`); approving inactive mapping returns `422`; reactivating lets `reprocess` accept; `ignored → reprocess (resolved_ignored) → approved (reopens) → reprocess` works; new ingest on `ignored` rejects with `CATEGORY_IGNORED`; `quarantine/summary` groups by `mapping_id`; `?status=all` works; empty `reprocess` body returns `200`. *(LOW note `NEW-04` below.)* |
| **A5** | **PASS** | All 13 input schemas forbid extra `"author_name"` (`422`); PII/URL/phone/email/handle/ZWSP/obfuscated variants blocked on `HG-REV-03`, `HG-SCN-03`, `business_name`, `district`, `review_external_id`, `scenario_title`, and `highlights` (POST & PATCH); rejected PII review is redacted (`[REDACTED_*]`) in both DB and `GET /v1/raw-reviews/{id}`; placeholders & whitespace-only required strings rejected `422`; cross-location & cross-category scenario links rejected `422`; explicit `null` clears `district`/`places_api_type`. |
| **A6** | **PASS** *(LOW note `NEW-02`)* | 6 tables migrate cleanly (`0001 → 0002`), zero ORM drift, SQLite FKs + 15 `CHECK`s + 11 `JSON(none_as_null=True)` + 15 `UTCDateTime` verified, OpenAPI (15 paths / 18 ops, 404/409 declared, clean summaries, `ErrorDetail` removed) matches `README.md` & `docs/spec.md`. *(LOW note `NEW-02`: offline Postgres `--sql` downgrade emits wrong FK name to drop; `CHK1-08` `server_default` remains `DEFERRED`.)* |
| **C1** | **PASS** | Verifier modified zero repo files except this report; temp DBs strictly under `/tmp/fnb_vfinal_*` and deleted. |
| **C2** | **PASS** | `public_firewall.py` returned `AGENT_OK` (exit `0`); no secrets or `.env` touched. |
| **C3** | **PASS** | Zero skipped/xfailed tests, zero swallowed exit codes, real SQLite FK/constraint execution verified. |
| **C6** | **PASS** | No `git push`, no edits outside `/Users/apple/Products/fnb-scenario-api`. |
| **V1** | **PASS** | `shasum -a 256 -c plans/pin/wave2-postfix-pin.sha256` passed **42/42 `OK`** at start and exit. |
| **V2** | **PASS** | Full CLI cycle `upgrade head → check → downgrade 0001_initial_schema → upgrade head → downgrade base → upgrade head` exited `0`; `compare_metadata(..., compare_type=True, compare_server_default=True) == []`; `PRAGMA foreign_key_check == []`. |
| **V3** | **FAIL** | Re-probing adversarial cases directly against live code passed 38/39 original fixes, **but failed** on natural concise Vietnamese/dense English review regression **`NEW-REG-01`** (`HG-REV-03: keyword-stuffing` false positive) + padded stuffing bypass (`97/100`). |
| **V4** | **PASS** | Uncached `uv run pytest -v --cache-clear` passed **`30/30`** (exit `0`, 0 skipped). *(Existing suite simply lacked a dense concise Vietnamese comma/short-review regression test covering `NEW-REG-01`.)* |
| **V5** | **PASS** | `AUTO_CREATE_SCHEMA=false` startup (with `AUTO_SEED_CATEGORIES=false` and `true`) after `alembic upgrade head` returned `200` on `/health`, `/v1/categories`, and `/openapi.json` (15 paths / 18 ops). |
| **V6** | **PASS** | `python3 /Users/apple/opc/spine/public_firewall.py /Users/apple/Products/fnb-scenario-api` → `AGENT_OK` (exit `0`). |
| **V7** | **FAIL** | Independent post-fix verification completed; verdict **`FAIL`** until `NEW-REG-01` is fixed and re-verified. |

---

## 4. Re-Verification Table — All 39 `FIXED` + 1 `DEFERRED` Defects

| Defect ID | Orig Sev | Fixer Claim | V7 Result | Direct Probe Evidence |
|---|---|---|---|---|
| **CHK1-01** | HIGH | FIXED | **PASS** | `POST /v1/categories` `Ramen`/`Ramen` → `201`; `Banh mi`/`Bánh mì` → `201`; colliding pending mapping → `201`. |
| **CHK1-02** | HIGH | FIXED | **PASS** | All 15 timestamp cols use `UTCDateTime`; raw SQLite stores `2026-12-01 10:00:00` for `+07:00`; API emits identical UTC strings for `+07:00` & `Z`; scenario span is zero; mixed aware/reloaded session OK. |
| **CHK1-03** | MEDIUM | FIXED | **PASS** | `category_code` len > 100 rejected `422` on `POST /v1/categories` and `POST /v1/categories/bulk-import`; `max_length=100` in schemas + `hard_gates.py`. |
| **CHK1-04** | MEDIUM | FIXED | **PASS** | `session.delete(raw_review)` with active `ScenarioReview` raises `IntegrityError` (not `AssertionError`). |
| **CHK1-05** | MEDIUM | FIXED | **PASS** | All 11 non-nullable `JSON` cols have `none_as_null=True`; SQL `UPDATE ... = NULL` and Core `INSERT` with `None` both fail `IntegrityError`. *(ORM `INSERT` applies Python `default=dict/list`.)* |
| **CHK1-06** | MEDIUM | FIXED | **PASS** | All 15 `CheckConstraint`s present and verified live via raw SQL invalid inserts (`status`, `review_count=-1`, `location='SGN'`, `language='fr'`, `rating=6`, `quality_score=101`, `filter_status='bogus'`, `q.status='bad'`, `sentiment='angry'`, `is_synthesized` mismatch both directions, `review_count_used=0`, `rating_avg=0.5`, `role='villain'` → all raise `IntegrityError`). |
| **CHK1-07** | LOW | FIXED | **PASS** | `source_category_mappings.category_code` & `raw_reviews.primary_category_code` FKs inspected as `ON DELETE RESTRICT` on migrated DB. |
| **CHK1-08** | LOW | DEFERRED | **DEFERRED** | Intentionally deferred (`server_default` on 38 non-PK cols); unchanged and documented. |
| **CHK1-09** | LOW | FIXED | **PASS** | `env.py:23-26,48-71` enables `PRAGMA foreign_keys=ON` for SQLite online migrations, toggles off only around batch rebuilds, re-enables and runs `PRAGMA foreign_key_check`. |
| **CHK1-10** | LOW | FIXED | **PASS** | `ix_source_category_mappings_category_code` present on migrated DB. |
| **CHK1-11** | LOW | FIXED | **PASS** | `README.md:30-34` documents `alembic upgrade head` prerequisite before `AUTO_CREATE_SCHEMA=false`. |
| **CHK2-01** | HIGH | FIXED | **PASS** | Non-F&B VI sentence (`"Bạn mình do đang có việc gia đình khó khăn..."`) & non-F&B EN (`review`/`online`/`husband`/`comfortable`) both rejected with `HG-REV-04`. Both user example cafe reviews pass (`ex1=79`, `ex2=65`). |
| **CHK2-02** | HIGH | FIXED | **FAIL** | Original `stuff`, `en_boiler`, `vi_boiler` strings ARE rejected (`HG-REV-03` / `<60`), **BUT** new `_is_keyword_stuffing` (`aspect_count >= 4 and connector_ratio < 0.15`) causes **`NEW-REG-01` (HIGH)** — rejects real concise Vietnamese & dense English reviews (`60–78/100`) while letting 6-stopword-padded stuffing pass at `97/100`. |
| **CHK2-03** | HIGH | FIXED | **PASS** | ZWSP `h\u200bttps://evil.com/promo`, `090\u200b1234567`, `me\u200b@domain.com`, `bit . ly / abc123`, `bit.ly`, `hxxps://`, `t.me/`, `zalo.me/`, `me [at] domain [dot] com`, `Zalo or Telegram @quan_cafe_abc`, `zalo\n@my_shop_123`, `mailto:spam@evil.com`, `"review 5 sao tang 1 ly"`, `"review 5 sao tặng 1 ly"`, `"free drink for 5-star review"`, `"ib minh nhan uu dai 50% ngay"`, `"đánh giá 5 sao nhận ngay voucher"` all blocked with `HG-REV-03`. *(Minor extra bypass noted as `NEW-03`.)* |
| **CHK2-04** | HIGH | FIXED | **PASS** | All 13 input schemas reject extra `"author_name"` with `ValidationError`; live `POST`/`PATCH /v1/scenarios`, `POST /v1/categories`, `POST /v1/ingest/reviews` return `422`. |
| **CHK2-05** | HIGH | FIXED | **PASS** | PII/URL/phone/email rejected `422` on `scenario_title`, `business_name`, `district`, `highlights` (POST & PATCH) and `review_external_id`/`district` on ingest; rejected PII review is redacted (`[REDACTED_PHONE]`, `[REDACTED_EMAIL]`, `[REDACTED_URL]`, `[REDACTED_HANDLE]`) in both raw SQLite DB and `GET /v1/raw-reviews/{id}` while deduping & keeping public `address`. |
| **CHK2-06** | MEDIUM | FIXED | **PASS** | Naive `reference_time` accepted with no `TypeError`; `+10y` and `+25h` future `published_at` rejected with `HG-REV-05`; `+20h` skew allowed. |
| **CHK2-07** | MEDIUM | FIXED | **PASS** | French → `unknown`; EN with `"phở"`/`"cà phê"`, `"café"`, `"crème brûlée"`, and short EN all → `en`; long VI+EN → `mixed`. |
| **CHK2-08** | MEDIUM | FIXED | **PASS** | `NFC == NFD` True; `Đỏ != Dở` True; `ext_id` cross-place separated; `pid:` vs `biz:` separated; `ext_id` with vs without `place_id` separated. |
| **CHK2-09** | MEDIUM | FIXED | **PASS** | `gcid:123`, `gcid:__`, and len > 100 rejected `422` (`HG-CAT-01`). |
| **CHK2-10** | MEDIUM | FIXED | **PASS** | `"Không có"`, ZWSP×6, `"......"`, `"TBD - update later"`, `"todo.."` rejected `HG-SCN-01`; whitespace-only required strings return `422` across `categories` POST/PATCH and `ingest` `raw_category`/`platform`; blank optional `district` normalizes to `null`. |
| **CHK2-11** | MEDIUM | FIXED | **PASS** | `(090) 123-4567`, `+84 (0) 901 234 567`, `0901.234.567`, `028-3823-4567`, `84901234567`, `1900 6067`, `1800 5678` all blocked `HG-REV-03`; receipt/order IDs `0000123456` and `010220260` allowed. |
| **CHK2-12** | LOW | FIXED | **PASS** | `raw_review_ids` strips before deduping (`[r_st, f" {r_st} ", r_st2]` → `review_count_used=2`); 10 duplicate case-variant `secondary_categories` dedupe to 1 (`201`); 10 distinct secondaries fail `422` (`HG-CAT-02`). |
| **CHK2-13** | LOW | FIXED | **PASS** | `count_clauses("Giá 4.5 triệu.") == 1`; comma-style Vietnamese review yields `clause_count=6`; `vi_with_decimal_time` passes (`72/100`); `docs/spec.md` matches `8 pts` for 1 journey stage. |
| **CHK2-14** | LOW | FIXED | **PASS** | `normalize_category_key("  gcid:  cafe") == "gcid:cafe"`; Unicode token repetition cap `>25%` covered by `test_reject_spam_phone_url_and_repetition` (passed). |
| **CHK3-01** | HIGH | FIXED | **PASS** | `POST /v1/categories` colliding EN/VI and `bulk-import` with duplicate `category_code`s + colliding EN/VI return `201`/`200` (zero `500`s). |
| **CHK3-02** | HIGH | FIXED | **PASS** | Inactive category rejected `422` on mapping approve, quarantined `CATEGORY_INACTIVE` on ingest/reprocess, skipped from `secondary_categories`, accepted after reactivation + reprocess. |
| **CHK3-03** | HIGH | FIXED | **PASS** | PII/URL/phone/email blocked `422` on `scenario_title`, `business_name`, `district`, `highlights` (POST & PATCH); `extra="forbid"` rejects `"author_name"` on POST & PATCH. |
| **CHK3-04** | HIGH | FIXED | **PASS** | Cross-location & cross-category links rejected `422`; secondary-category link allowed (`201`); mixed platforms yield `source.platform="mixed"`; `linked_reviews` exposes `business_name`, `location`, `primary_category_code`, `platform`, `place_id`. |
| **CHK3-05** | MEDIUM | FIXED | **PASS** *(LOW note `NEW-04`)* | `ignored → reprocess` returns `{"checked":2,"resolved_accepted":0,"resolved_rejected":0,"resolved_ignored":2,"still_open":0}`; `ignored → approved` reopens & reprocess accepts both (`resolved_accepted=2`); new ingest on `ignored` rejects `CATEGORY_IGNORED`; reverting `approved → pending` clears stale `category_code`. *(Note `NEW-04`: `raw_review.filter_status` stays `"quarantined"` while entry is `"ignored"`.)* |
| **CHK3-06** | MEDIUM | FIXED | **PASS** | `quarantine/summary` merges `"Izakaya   Quán"` & `"izakaya quan"` into 1 row (`open_count=2`); `GET /v1/quarantine?status=all` returns both `ignored` and `open`. |
| **CHK3-07** | MEDIUM | FIXED | **PASS** | Whitespace-only required strings rejected `422`; `district="   "` normalizes to `null` on ingest & scenario create; placeholder `business_name="N/A"` rejected `422`. |
| **CHK3-08** | MEDIUM | FIXED | **PASS** | SQL capture confirmed `LIMIT` & `OFFSET` + `id DESC` tie-breaker on `/v1/raw-reviews` and `/v1/scenarios`; `scenario_reviews` SQL includes `ORDER BY scenario_reviews.linked_at, scenario_reviews.raw_review_id`. |
| **CHK3-09** | MEDIUM | FIXED | **PASS** | Omitting `district` preserves `"Quận 3"`; explicit `{"district": null}` clears to `null`; `{"places_api_type": null}` clears to `null`. |
| **CHK3-10** | LOW | FIXED | **PASS** | OpenAPI omits `ErrorDetail`, declares `409` on `POST /v1/categories` and `404` on all 5 missing-resource routes (verified live: `409`/`404` returned), clean summaries without `"Endpoint"`. |
| **CHK3-11** | LOW | FIXED | **PASS** | `README.md` & `docs/spec.md` match OpenAPI (15 paths / 18 ops), env vars (`AUTO_CREATE_SCHEMA`, `AUTO_SEED_CATEGORIES`), redaction policy, quarantine lifecycle, and `8 pts` rubric. |
| **CHK3-12** | LOW | FIXED | **PASS** | Conflicting duplicate `review_links` roles rejected `422`; first unmatched `raw_review_ids` gets `"primary"` when `review_links` omits one. |
| **CHK3-13** | LOW | FIXED | **PASS** | `bulk-import` returns distinct `created`/`updated` (`2`/`1` for 4 items with dup `gcid:dup_x`), sets default `source="gbp_bulk_import"`, updates `source` when provided, preserves existing `source` when `source=None`, and increments `aliases_skipped_conflict` for collisions (incl. pending mappings). |
| **CHK3-14** | LOW | FIXED | **PASS** | `POST /v1/quarantine/reprocess` accepts empty body (`200`); `POST /v1/raw-reviews/preview-score` rejects 8001 chars (`422`). |
| **CHK3-15** | LOW | FIXED | **PASS** | Future `published_at > 1d` rejected; `ext_id` includes `place_id`; `raw_secondary_categories` deduped (`["Cafe", "Steak house", "Steak house", "  "]` → `["Cafe", "Steak house"]`); `review_count` documented in `docs/spec.md`. |

---

## 5. Newly Discovered Regression & Follow-Up Findings

| ID | Severity | Acceptance | File:Line | Finding | Repro & Actual vs Expected | Recommended Fix |
|---|---|---|---|---|---|---|
| **NEW-REG-01** | **HIGH** | A3, V3, V7 | `src/fnb_scenario_api/review_quality.py:234-254,320-326,416-417` | **False-positive `HG-REV-03: keyword-stuffing` regression on concise Vietnamese & dense English F&B reviews** (plus trivial stopword-padding bypass). `_is_keyword_stuffing` rejects any review with `len(tokens) >= 15`, `aspect_count >= 4`, and `connector_ratio < 0.15`. Because Vietnamese compound words split into 2 tokens (`cà phê`, `nhân viên`, `nhiệt tình`, `hợp lý`, `chỗ ngồi`, `thoáng mát`) and natural concise reviews omit English-style articles/prepositions, authentic reviews score 60–78/100 yet get hard-rejected. | Live `evaluate_review_quality(...)` output:<br>• **41w VI cafe** (`"Quán cà phê nằm ngay trung tâm, không gian ấm cúng, bàn ghế sạch sẽ. Cà phê pha đậm vị, bánh sừng trâu giòn thơm, nhân viên tư vấn nhiệt tình. Giá hợp lý, cuối tuần đông khách, đáng quay lại."`): **`accepted=False`, `score=78`, `conn=2/41 (4.88%)`, `HG-REV-03: keyword-stuffing`**.<br>• **26w VI steakhouse** (`"Bít tết chín vừa ăn mềm, sốt tiêu đậm đà, nhân viên tư vấn kỹ. Giá hơi đắt, không gian ấm cúng, cuối tuần đông khách."`): **`accepted=False`, `score=68`, `conn=2/26 (7.69%)`**.<br>• **25w VI comma cafe** (`"Cà phê ngon, quán rất đẹp, nhân viên nhiệt tình, giá cả hợp lý, chỗ ngồi thoáng mát, nên ghé thử vào buổi sáng nhé."`): **`accepted=False`, `score=62`, `conn=3/25 (12.00%)`**.<br>• **25w VI live-music bar** (`"Nhạc sống hát hay, loa âm lượng vừa nghe, cocktail ngon mắt. Bàn gần sân khấu hơi chật, giá hợp lý, đáng thử cuối tuần."`): **`accepted=False`, `score=60`, `conn=1/25 (4.00%)`**.<br>• **22w EN dense cafe** (`"Great coffee, cozy vibe, attentive staff, quick service, fair price, clean tables, nice lighting, loved the warm croissant, would recommend coming back."`): **`accepted=False`, `score=67`, `conn=2/22 (9.09%)`**.<br>• **Bypass:** Checker 2's stuffing text + 6 random stopwords (`"the food dish menu is steak chicken coffee tea, and service staff wait quick for ambience loud music band. the price bill seat table is clean dirty dry fresh sweet sour cold warm, but busy evening night weekend recommend."`): **`accepted=True`, `score=97`, `conn=6/39 (15.38%)`**. | Do NOT trigger `HG-REV-03` solely on raw `< 15%` single-syllable `_NATURAL_CONNECTORS` for `aspect_count >= 4`. Detect true bag-of-keywords stuffing using a combination of signals (e.g., aspect-keyword token density `>= 55–65%` of total tokens, near-zero punctuation/clause structure or `<= 2%` connectors/modifiers for `VI`, `>= 6` aspects in `< 25` words with no adjectives/verdict/clause grammar) and add regression tests for all 5 concise VI/EN samples above plus `stuff_padded`. |
| **NEW-02** | **LOW** | A6 | `src/fnb_scenario_api/db/migrations/versions/0002_hardening_constraints.py:25-35,158,177` | **Offline PostgreSQL `--sql` downgrade emits wrong FK constraint names.** `upgrade()` drops `raw_reviews_primary_category_code_fkey` & `source_category_mappings_category_code_fkey` and replaces them with `fk_raw_reviews_primary_category_code_categories` & `fk_source_category_mappings_category_code_categories`. On `downgrade()`, `_find_fk_name()` in `as_sql` mode still returns the old `*_fkey` names (online Postgres is unaffected because `sa.inspect(bind)` queries actual DB constraint names). | `DATABASE_URL="postgresql://..." uv run alembic downgrade 0002_hardening_constraints:0001_initial_schema --sql` → emits `ALTER TABLE raw_reviews DROP CONSTRAINT raw_reviews_primary_category_code_fkey;` and `ALTER TABLE source_category_mappings DROP CONSTRAINT source_category_mappings_category_code_fkey;`. | Pass an `is_downgrade` flag (or target FK name) to `_find_fk_name()` so offline Postgres `--sql` downgrade drops `fk_*_categories`. |
| **NEW-03** | **LOW** | A3, A5 | `src/fnb_scenario_api/pii_guards.py:47-61` | Minor `_PROMO_SPAM_RE` gap: misses `"inbox để nhận giảm giá 50%"` (only matches `inbox ngay` / `inbox minh|shop|page` / `ma giam gia`). | `evaluate_review_quality(ex2 + " inbox để nhận giảm giá 50%")` → `accepted=True, reasons=[]`. | Optionally add `r"\b(?:ib|inbox)\s+(?:de\s+)?nhan\b"` and `r"\bgiam\s+gia\s+\d+%"` (with caution against false positives on legitimate price mentions). |
| **NEW-04** | **LOW** | A4 | `src/fnb_scenario_api/services/ingestion.py:300-310` | After `mapping → ignored` and `reprocess`, `IngestionQuarantine.status` updates to `"ignored"` and `resolved_ignored` increments correctly, **but** `raw_reviews.filter_status` stays `"quarantined"` with stale `reject_reasons=['CATEGORY_PENDING_REVIEW']` (until/unless the mapping is later re-approved). | `iz_rev_after_ign` returned `filter_status='quarantined', reasons=['CATEGORY_PENDING_REVIEW']` immediately after `resolved_ignored=2`. | Update `review.reject_reasons_json = ["CATEGORY_IGNORED"]` (or `filter_status="rejected"` while still allowing `ignored → approved` reopen to re-evaluate). |

---

## 6. Pin, Firewall & Cleanup Confirmation

- **Pin verification (`V1`):** `shasum -a 256 -c plans/pin/wave2-postfix-pin.sha256` → **`42/42 OK`** (exit `0`, verified at start and end).
- **Firewall (`V6`):** `python3 /Users/apple/opc/spine/public_firewall.py /Users/apple/Products/fnb-scenario-api` → **`AGENT_OK: Sạch — không thấy lộ mật khẩu/từ khóa cấm trong fnb-scenario-api`** (exit `0`).
- **Repo root DB check:** `find /Users/apple/Products/fnb-scenario-api -maxdepth 2 -name "*.db" -o -name "*.sqlite*"` → empty (no stray DBs).
- **Temp cleanup:** Removed `/tmp/fnb_vfinal_mig.db`, `/tmp/fnb_vfinal_v5.db`, `/tmp/fnb_vfinal_api.db`, `/tmp/fnb_vfinal_extra.db`, `/tmp/fnb_vfinal_extra2.db`, `/tmp/fnb_vfinal_pg_up.sql`, `/tmp/fnb_vfinal_pg_down.sql`, and `/tmp/fnb_vfinal_pct dir` (`ls /tmp/fnb_vfinal_*` → `no matches found`).
- **Git state:** Unchanged outside this report (`M .gitignore`, `M README.md`, untracked `alembic.ini`, `docs/`, `plans/`, `pyproject.toml`, `src/`, `tests/`, `uv.lock`).

---

## 7. Unresolved Questions

1. Should `_is_keyword_stuffing` be replaced with a keyword-density + syntax heuristic calibrated separately for Vietnamese vs English (fixing `NEW-REG-01`), and should `NEW-02` / `NEW-03` / `NEW-04` be bundled in the same patch round?
2. Should `CHK1-08` (`server_default` on non-PK columns) remain deferred until Phase 2 PostgreSQL rollout?

Status: DONE_WITH_CONCERNS
Summary: Completed independent post-fix verification (V7) across all 40 checker findings, Alembic/DB constraints, OpenAPI/docs, full uncached pytest (30/30), 42-file SHA-256 pin, and public_firewall (`AGENT_OK`). Verdict is FAIL solely due to a newly introduced HIGH regression (`NEW-REG-01` in `review_quality.py`'s `_is_keyword_stuffing`) that falsely rejects authentic 25–41-word Vietnamese and dense English F&B reviews scoring 60–78/100 while allowing 6-stopword-padded stuffing at 97/100; 38/39 other fixes passed (1 deferred `CHK1-08`), plus 3 LOW follow-up findings (`NEW-02`..`NEW-04`).
Concerns/Blockers: `NEW-REG-01` (HIGH) fails `A3` and `V3` and must be fixed and re-verified before final acceptance. Live PostgreSQL runtime and multi-worker concurrency remain unverified.
