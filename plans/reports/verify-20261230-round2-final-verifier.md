# Independent Post-Fix Verification Report — Round 2 (`V7`)

- **Run ID:** `fnb-scenario-audit-20261230-01`
- **Role:** `VERIFY` (Final Independent Verifier — NOT the fixer)
- **Workspace:** `/Users/apple/Products/fnb-scenario-api`
- **Report path:** `plans/reports/verify-20261230-round2-final-verifier.md` *(Round 1 report `verify-20261230-postfix-final-verifier.md` preserved untouched)*
- **Pin verified:** `plans/pin/wave3-round2-pin.sha256` (42/42 `OK`)
- **Acceptance IDs addressed:** `A1, A2, A3, A4, A5, A6 · C1, C2, C3, C6 · V1, V2, V3, V4, V5, V6, V7`
- **Verdict:** **`PASS (bounded)`** *(All Round 2 fixes — `NEW-REG-01` [HIGH], `NEW-02` [LOW], `NEW-03` [LOW], `NEW-04` [LOW] — verified `PASS` independently with zero new regressions; bounded solely by unverified items listed first below and `CHK1-08` intentionally `DEFERRED`.)*

---

## 1. Unverified Items (Read First)

- **UNKNOWN — Live PostgreSQL runtime execution:** No PostgreSQL instance is available/configured in this environment. Offline PostgreSQL `--sql` (`upgrade head` and `downgrade 0002_hardening_constraints:0001_initial_schema`) was executed and FK constraint names matched identically, but live runtime execution (`VARCHAR(100)`, `TIMESTAMPTZ`, `JSON(none_as_null=True)`, `ON DELETE RESTRICT`, `CHECK` constraints) was **not** executed.
- **UNKNOWN — Concurrent multi-worker write races:** Parallel writes against `seed_core_vn_categories`, `_upsert_alias`, `_get_or_create_mapping`, and `bulk_import_categories` were **not** load-tested.
- **UNKNOWN — Real-world Google Maps review corpus precision/recall:** Only synthetic Vietnamese/English/mixed samples (plus both user cafe example reviews) were probed; no live scraped corpus was evaluated.
- **UNKNOWN — `CHK1-08` (`server_default` on 38 non-PK columns):** Intentionally `DEFERRED` for cross-dialect SQLite/PostgreSQL cleanliness.
- **UNKNOWN — Live `uvicorn` TCP server:** API checks used FastAPI `TestClient`.

---

## 2. Diff Scope, Pin & Test Suite Verification

- **Weakest link (1 line):** Live PostgreSQL runtime behavior and real-world corpus precision/recall for the lexicon-density `_is_keyword_stuffing` thresholds remain unverified in this SQLite/synthetic test environment.
- **FACT — Pin & allowed-files diff (`wave2-postfix-pin.sha256` → `wave3-round2-pin.sha256`):**
  - `shasum -a 256 -c plans/pin/wave3-round2-pin.sha256` → **42/42 `OK`** (exit `0`, verified at start and end).
  - Exact 7 files changed since Round 1 pin (all within allowed scope; zero unexpected changes):
    1. `src/fnb_scenario_api/db/migrations/versions/0002_hardening_constraints.py`
    2. `src/fnb_scenario_api/pii_guards.py`
    3. `src/fnb_scenario_api/review_quality.py`
    4. `src/fnb_scenario_api/services/ingestion.py`
    5. `tests/test_alembic.py`
    6. `tests/test_regressions_api.py`
    7. `tests/test_review_quality.py`
- **FACT — Full uncached test suite:** `uv run pytest -v --cache-clear` exited **`0`**: **`32 passed, 1 warning in 1.58s`** (0 skipped, 0 xfailed).
- **FACT — SQLite online migration cycle** (`/tmp/fnb_vfinal_r2_mig.db`): `upgrade head → alembic check (No new upgrade operations detected.) → downgrade 0001_initial_schema → upgrade head → downgrade base → upgrade head` exited **`0`**.
- **FACT — Firewall & hygiene:** `python3 /Users/apple/opc/spine/public_firewall.py /Users/apple/Products/fnb-scenario-api` → **`AGENT_OK`** (exit `0`); zero stray `*.db`/`*.sqlite*` in repo root; all `/tmp/fnb_vfinal_r2_*` removed.

---

## 3. Acceptance Table (`A1..A6, C1..C3, C6, V1..V7`)

| ID | Status | Evidence Summary (`FACT` unless labeled) |
|---|---|---|
| **A1** | **PASS** | Verified in Round 1 (`verify-20261230-postfix-final-verifier.md`); Round 2 did not touch `models.py`, `base.py`, `schemas.py`, or `routes/scenarios.py` (SHA-256 unchanged). |
| **A2** | **PASS** | Verified in Round 1; `seed.py`, `routes/categories.py`, `hard_gates.py`, and `normalize.py` SHA-256 unchanged since Round 1. |
| **A3** | **PASS (bounded)** | `NEW-REG-01` **resolved**: both user cafe examples (`ex1=79`, `ex2=65`), all 5 Round-1 concise VI/EN reviews (`60–78`), and 4/4 new journey-complete VI reviews (`63–71`) pass `accepted=True`; all 5/5 keyword-stuffing probes (orig, 6-stopword-padded, VI bag, VI comma+`rất`/`nhưng`, EN comma+`and`/`but`) fail `HG-REV-03: keyword-stuffing`; `NEW-03` promo phrase blocked without false positives on benign discount mentions. *(1 new VI bistro sample without verdict/2nd stage passed hard filters cleanly and scored `50/100` — expected rubric threshold, not a hard-filter regression.)* |
| **A4** | **PASS** | `NEW-04` **resolved**: `ignored → reprocess` sets `raw_reviews.filter_status="rejected"` and `reject_reasons=["CATEGORY_IGNORED"]` (`primary_category_code=None`), and `ignored → approved → reprocess` cleanly reopens and accepts (`resolved_accepted=2`). |
| **A5** | **PASS** | Verified in Round 1; `hard_gates.py`, `schemas.py`, and redaction logic unchanged; `NEW-03` tightens `_PROMO_SPAM_RE` cleanly with zero benign false positives. |
| **A6** | **PASS (bounded)** | `NEW-02` **resolved**: offline PostgreSQL `--sql` upgrade/downgrade FK names match identically (`fk_*_categories`, zero `*_fkey`); SQLite cycle + `alembic check` pass. *(Live PostgreSQL runtime & deferred `CHK1-08` `server_default` remain bounded.)* |
| **C1** | **PASS** | Verifier modified zero repo files except this new report; temp files strictly in `/tmp/fnb_vfinal_r2_*` and removed. |
| **C2** | **PASS** | `public_firewall.py` → `AGENT_OK` (exit `0`). |
| **C3** | **PASS** | Zero skipped/xfailed tests, zero swallowed exit codes. |
| **C6** | **PASS** | No `git push`, no edits outside `/Users/apple/Products/fnb-scenario-api`. |
| **V1** | **PASS** | `wave3-round2-pin.sha256` 42/42 `OK` at start and exit; diff vs `wave2` confirms only 7 allowed files changed. |
| **V2** | **PASS** | SQLite online cycle (`upgrade head → check → downgrade 0001 → upgrade head → downgrade base → upgrade head`) exit `0` + offline Postgres `--sql` upgrade/downgrade FK symmetry verified. |
| **V3** | **PASS** | Direct adversarial probes confirm `NEW-REG-01`, `NEW-02`, `NEW-03`, and `NEW-04` all pass (table below). |
| **V4** | **PASS** | Uncached `uv run pytest -v --cache-clear` → **32/32 passed** (exit `0`, 0 skipped). |
| **V5** | **PASS** | Verified in Round 1 (`AUTO_CREATE_SCHEMA=false`, 15 paths / 18 ops); `main.py`, `config.py`, `routes/*.py`, `README.md`, `docs/spec.md` SHA-256 unchanged. |
| **V6** | **PASS** | `public_firewall.py` → `AGENT_OK` (exit `0`). |
| **V7** | **PASS (bounded)** | Independent post-fix Round 2 verification complete; builder ≠ final verifier; all 39 Round-1 defects + `NEW-REG-01` + `NEW-02..04` verified `PASS`, 1 `DEFERRED` (`CHK1-08`). |

---

## 4. Round 2 Fix Re-Verification Results (`FACT`)

### 4.1 `NEW-REG-01` — Concise Authentic Reviews vs Keyword Stuffing (`PASS`)

| Case | Type | `passed_hard_filters` | `accepted` | `score` | `w / cl / asp` | Result / Reject Reasons |
|---|---|---:|---:|---:|---|---|
| `ex1` (user cafe example 1) | Authentic EN | `True` | `True` | `79` | `67 / 6 / 3` | **PASS** |
| `ex2` (user cafe example 2) | Authentic EN | `True` | `True` | `65` | `56 / 4 / 6` | **PASS** |
| `vn_35` (Round 1 cafe) | Authentic VI | `True` | `True` | `78` | `41 / 3 / 7` | **PASS** |
| `vn_short_5` (Round 1 steak) | Authentic VI | `True` | `True` | `68` | `26 / 2 / 4` | **PASS** |
| `vn_comma_1` (Round 1 comma cafe) | Authentic VI | `True` | `True` | `62` | `25 / 4 / 5` | **PASS** |
| `vn_short_7` (Round 1 live music) | Authentic VI | `True` | `True` | `60` | `25 / 2 / 5` | **PASS** |
| `en_tight` (Round 1 dense EN) | Authentic EN | `True` | `True` | `67` | `22 / 2 / 7` | **PASS** |
| `new_vn_cafe` (new cafe) | Authentic VI | `True` | `True` | `71` | `36 / 2 / 6` | **PASS** |
| `new_vn_steak` (new steak house) | Authentic VI | `True` | `True` | `63` | `36 / 2 / 5` | **PASS** |
| `new_vn_livemusic` (new live music) | Authentic VI | `True` | `True` | `67` | `36 / 2 / 3` | **PASS** |
| `new_vn_seafood` (new seafood) | Authentic VI | `True` | `True` | `66` | `36 / 2 / 5` | **PASS** |
| `new_vn_bistro` *(note below)* | Authentic VI (1 stage, no verdict) | `True` | `False` | `50` | `36 / 2 / 5` | **OK (no HG-REV-03 FP)** — `SCORE_BELOW_THRESHOLD: quality_score=50 < min_score=60` |
| `stuff_orig` | Stuffing EN | `False` | `False` | `97` | `9 asp` | **PASS** — `HG-REV-03: keyword-stuffing or non-natural prose` |
| `stuff_padded` (+6 stopwords) | Stuffing EN | `False` | `False` | `97` | `9 asp` | **PASS** — `HG-REV-03: keyword-stuffing or non-natural prose` |
| `stuff_vn_bag` | Stuffing VI | `False` | `False` | `71` | `9 asp` | **PASS** — `HG-REV-03: keyword-stuffing or non-natural prose` |
| `stuff_vn_comma_rat_nhung` | Stuffing VI (+`rất`/`nhưng`) | `False` | `False` | `77` | `9 asp` | **PASS** — `HG-REV-03: keyword-stuffing or non-natural prose` |
| `stuff_en_comma_conn` | Stuffing EN (+`and`/`but`) | `False` | `False` | `79` | `9 asp` | **PASS** — `HG-REV-02` + `HG-REV-03: keyword-stuffing or non-natural prose` |

*Note on `new_vn_bistro`:* `"Quán ăn nhỏ ấm cúng ở quận ba, món chính nêm vừa miệng, trà đào thanh mát. Phục vụ thân thiện nhưng chỗ ngồi sát nhau hơi ồn, giá tầm trung phù hợp đi nhóm bạn."` passed **every** hard filter (`passed_hard_filters=True`, zero `HG-REV-03` false positive) and legitimately scored `50/100` because it matched only 1 journey stage (`seating`, 8 pts) and lacked a return/recommend verdict (`balance_and_verdict=8`).

### 4.2 `NEW-02` — Offline PostgreSQL `--sql` FK Symmetry (`PASS`)
- `upgrade head --sql`: drops `source_category_mappings_category_code_fkey` & `raw_reviews_primary_category_code_fkey`, adds `fk_source_category_mappings_category_code_categories` & `fk_raw_reviews_primary_category_code_categories` (`ON DELETE RESTRICT`).
- `downgrade 0002_hardening_constraints:0001_initial_schema --sql`: drops `fk_raw_reviews_primary_category_code_categories` & `fk_source_category_mappings_category_code_categories` (zero `*_fkey` occurrences), re-adds `ON DELETE SET NULL`.

### 4.3 `NEW-03` — Promo Regex Precision (`PASS`)
- `"inbox để nhận giảm giá 50%"` → `accepted=False`, `HG-REV-03` (**PASS**).
- `"ib de nhan uu dai ngay"` → `accepted=False`, `HG-REV-03` (**PASS**).
- `"giá giảm 20%."` → `accepted=True` (**PASS**).
- `"mình có hỏi giảm giá."` → `accepted=True` (**PASS**).

### 4.4 `NEW-04` — Ignored Quarantine State Consistency (`PASS`)
- `ignored → reprocess`: `{"checked": 2, "resolved_accepted": 0, "resolved_rejected": 0, "resolved_ignored": 2, "still_open": 0}`; both `raw_reviews` show `filter_status="rejected"`, `reject_reasons=["CATEGORY_IGNORED"]`, `primary_category_code=None`.
- `ignored → approved → reprocess`: `resolved_accepted=2`, `still_open=0`; both `raw_reviews` cleanly transition to `filter_status="accepted"`, `primary_category_code="gcid:izakaya_r2"`, `reject_reasons=[]`.

---

## 5. Hygiene & Unresolved Questions

- **Pin recheck:** `shasum -a 256 -c --quiet plans/pin/wave3-round2-pin.sha256` → `PIN_WAVE3_42_OK`.
- **Firewall:** `public_firewall.py` → `AGENT_OK` (exit `0`).
- **Temp & root cleanup:** `/tmp/fnb_vfinal_r2_*` removed (`NO_TMP_LEFTOVERS`); zero stray DB files in repo root; `git status -s` unchanged outside this report.
- **Unresolved questions (non-blocking for Phase 1 MVP):**
  1. Should `CHK1-08` (`server_default` on 38 non-PK columns) remain deferred until live PostgreSQL rollout?
  2. When real Google Maps review corpora are ingested, consider calibrating `_is_keyword_stuffing` thresholds (`0.78`, `0.10`, `0.08`, `0.45`, `max_chunk_lex >= 7`) against empirical precision/recall metrics.

Status: DONE
Summary: Round 2 independent verification (V7) PASS (bounded): all 4 Round-2 fixes (`NEW-REG-01` HIGH, `NEW-02`, `NEW-03`, `NEW-04` LOW) passed live adversarial probes with zero regressions; wave3 pin (42/42), diff scope (7 allowed files), uncached pytest (32/32), SQLite/Postgres offline migration checks, and public_firewall (`AGENT_OK`) all succeeded cleanly.
Concerns/Blockers: Bounded by unverified live PostgreSQL runtime, multi-worker concurrency, real-world review corpus precision/recall, and intentionally deferred `CHK1-08` (`server_default`s).
