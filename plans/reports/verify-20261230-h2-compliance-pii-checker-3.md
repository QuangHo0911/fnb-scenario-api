# Verify Report — Handoff 2 · Checker 3 (Compliance, PII, Anti-Bot & Docs Parity)

- **Run ID:** `fnb-scenario-handoff2-20261230-01`
- **Role:** `VERIFY` · Checker 3 (non-flash judgment tier)
- **Workspace:** `/Users/apple/Products/fnb-scenario-api`
- **Acceptance IDs:** `A1`, `A2`, `C2`, `C3` · `V3`
- **Timestamp:** `2026-12-30` (UTC `2026-12-29T19:28Z+`)
- **Scope:** Read-only compliance, PII, anti-bot, refresh CLI safety/contract, and docs parity audit. Only this report file was written. Zero cookie values, secrets, or author names printed.

## Unverified Items (First)

1. **`V1` / `C1` verbatim parity (out of scope for Checker 3):** Did NOT perform full field-by-field comparison of `text_original`/`rating`/`published_at` between `rpc_responses/rpc_00.txt`, `workshop_coffee_reviews_raw.json`, and `workshop_coffee_step1_preview.db` (assigned to Checker 1).
2. **`V2` runtime test/API suite (out of scope for Checker 3):** Did NOT run `uv run pytest`, live OpenAPI schema validation, 2nd-run idempotency ingest, or `public_firewall.py` (assigned to Checker 2).
3. **Live Google Maps HTTP behavior:** Did NOT issue outbound HTTP requests to Google Maps (offline read-only audit; avoids ToS/rate-limit contact).
4. **Raw `lh3.googleusercontent.com` URL targets in `rpc_responses/rpc_00.txt`:** Confirmed 4 occurrences (prefixes `lh3.googleusercontent.com/-8pkQJM5WPFs/AAAAAAAAAAI` and `lh3.googleusercontent.com/grass-cs/...`; zero `/a/` or `/a-/` avatar paths) but did NOT fetch them to verify whether any depicts a business owner avatar vs venue image. File remains outside Git and sealed.
5. **Pre-wave1 pin diff:** Verified `plans/pin/handoff2-wave1.sha256` (49/49 OK) and compared `git diff --stat 71eb1e9..f0448b5`, but did NOT verify `plans/pin/handoff2-baseline.sha256` against historical tree state.
6. **Public Google Maps HTML embed keys in HAR:** Confirmed 4 `AIza...` strings inside `entry[000]` HTML (`/maps`) and 1 each in 2 static JS bundles (`/og/_/js/...`, `/maps/_/js/...`) without printing or validating key scopes (expected browser embed keys, outside Git and sealed).

## Conclusion

- **`PASS WITH NOTES`** (`CONDITIONAL PASS` on compliance/PII/anti-bot — **0 CRITICAL, 0 HIGH**, **3 MEDIUM**, **3 LOW** findings).
- **Artifact integrity & git hygiene (`C3`):** Sealed Artifacts pass `69/69` SHA-256 (`AGENT_OK`); `plans/pin/handoff2-wave1.sha256` passes `49/49`; zero `.db`/`.har` files in repo; zero `git commit`/`push` or deleted project files.
- **PII / secret safety (`C2`):** Zero author names, profile URLs, avatars, reviewer IDs, emails, phones, cookies, or API keys leaked in `workshop_coffee_reviews_raw.json`, `workshop_coffee_ingest_report.json`, all 16 rows of `workshop_coffee_step1_preview.db` (incl. rejected rows & all 5 other tables), or repository files. All sensitive HAR headers (`cookie`, `set-cookie`, `x-goog-api-key`) are `[REDACTED]`.
- **Anti-bot / CAPTCHA compliance (`C3`):** Zero stealth plugins, UA spoofing, proxy rotation, fingerprint masking, CAPTCHA solvers, `limited view` bypass, or blind retry loops on `403`/`429`. `SourceBlockedError` stops immediately and fails closed.
- **Weakest link (1 line):** `README.md:23` points `scripts/refresh_reviews.py --source-dir /Users/apple/Artifacts/fnb-scenario-api --dry-run` at a directory whose real snapshot (`workshop_coffee_reviews_raw.json`) does not match `make_snapshot_fetcher`'s `<business_id>.json` / `<business_id>_reviews_raw.json` naming rule, silently returning `skipped_no_snapshot` with exit code `0`.

## Evidence Ledger (Claim Labels)

- **FACT:** `python3 /Users/apple/opc/spine/artifact_seal.py verify /Users/apple/Artifacts` exited `0`: `AGENT_OK: Nguyên vẹn 100% (69/69 file khớp SHA-256)`.
- **FACT:** `shasum -a 256 -c plans/pin/handoff2-wave1.sha256` exited `0` with all `49/49` files `OK`.
- **FACT:** `find . -maxdepth 4 -name '*.db' -o -name '*.sqlite*' -o -name '*.har'` returned empty; `git log -n 3 --oneline` shows `HEAD` at `f0448b5` (no commits added by Handoff 2 wave 1; 3 modified tracked files, 0 deleted files).
- **FACT:** `workshop_coffee_reviews_raw.json` contains 20 reviews with exact key set `('published_at_raw', 'rating', 'text_original')`, 0 forbidden author keys, 0 `detect_pii_and_links` hits, 0 `maps/contrib`, 0 `googleusercontent`, 0 emails, 0 VN phones, and `place.business_url_raw` has only `['hl', 'entry', 'g_ep']` (no `utm_*`/`api_key`/`token`/`fbclid`).
- **FACT:** `workshop_coffee_ingest_report.json` has `db_total_rows=16`, `run1={total:20, accepted:1, rejected:15, quarantined:0, duplicates:4}`, `run2_dedupe={total:20, accepted:0, rejected:0, quarantined:0, duplicates:20}`, 0 forbidden keys, 0 emails/phones/`maps/contrib`/`googleusercontent`, and clean `business_url` (no query or fragment).
- **FACT:** `workshop_coffee_step1_preview.db` (opened read-only via `file:...?mode=ro`) has 6 tables (`categories`: 3, `source_category_mappings`: 14, `raw_reviews`: 16, `ingestion_quarantine`: 0, `scenarios`: 0, `scenario_reviews`: 0; no `alembic_version` table). All 16 `raw_reviews` rows (1 `accepted` score 71, 15 `rejected`: 4 `HG-REV-01`, 6 `HG-REV-02` incl. 3 also `HG-REV-04`, 5 `SCORE_BELOW_THRESHOLD`) have `published_at=None`, `review_external_id=None`, `business_id=place_id='ChIJdyfroEYvdTER2m7eTz44Bns'`, query/fragment-free `business_url`, `district='Quận 1'`, `primary_category_code='gcid:cafe'`, `0` PII hits in `text_original` and metadata, and `0` `[REDACTED_*]` markers.
- **FACT:** `workshop_coffee_capture.har` (HAR 1.2, 396 entries) has `cookie`: 186/186 `[REDACTED]`, `set-cookie`: 3/3 `[REDACTED]`, `x-goog-api-key`: 1/1 `[REDACTED]`, `authorization`: 0, `x-client-data`: 0, empty `request.cookies`/`response.cookies` arrays in all 396 entries, `0` URL/body `maps/contrib`, `0` URL `AIza`/session tokens/emails, and `0` assigned session token values in JS bundles (`entry[261]`, `entry[282]`).
- **FACT:** Scanning 47 repo files (`src/`, `scripts/`, `tests/`, `docs/`, `README.md`, `AGENTS.md`, `pyproject.toml`) found `0` verbatim 24–40 char snippets of real reviews, `0` `AIza` keys, `0` cookie tokens, `0` `ChZ`/`Ci9` review IDs; all `maps/contrib`, `googleusercontent`, email, and VN phone matches are synthetic test fixtures in `tests/` (verified line-by-line).
- **FACT:** Code scan of `src/` and `scripts/` found `0` stealth/anti-detect libraries, `0` UA spoofing, `0` proxy config, `0` fingerprint spoofing, `0` CAPTCHA solver libraries, `0` Playwright/Selenium usage, and `0` usage of `tenacity` (despite `pyproject.toml:12`). The sole `while True:` is pagination (`src/fnb_scenario_api/refresh.py:134`).
- **INFERENCE:** `entry[002]` and `entry[261]` `email(domains=['broofa.com'])` matches in minified JS bundles are open-source `uuid` library author comments, not user PII.
- **INFERENCE:** `workshop_coffee_step1_preview.db` was created via SQLAlchemy `create_all` rather than Alembic migrations (absence of `alembic_version` table).
- **INFERENCE:** The 4 `duplicates` in `run1` come from 5 empty-text reviews collapsing onto the same `(platform, pid:<place_id>, txt:<empty>)` `dedupe_key` (`review_external_id=None`).
- **ASSUMPTION:** Public venue identifiers (`The Workshop Coffee`, `ChIJdyfroEYvdTER2m7eTz44Bns`, public street address) in `tests/test_google_maps_adapter.py` and `tests/test_regressions_api.py` are acceptable public test examples under repository policy (zero reviewer PII).
- **UNKNOWN:** Whether `rpc_responses/rpc_00.txt`'s `lh3.googleusercontent.com/-8pkQJM5WPFs/AAAAAAAAAAI` URL belongs to the venue's business account or a third party (never fetched).

## Acceptance Criteria Table

| ID | Requirement / Constraint | Verdict | Evidence |
|---|---|---|---|
| `A1` | `GoogleMapsReviewAdapter` (subclass of `BaseReviewAdapter`) + `google_maps_client.py` + 20 real reviews of The Workshop Coffee in external temp DB | **PASS** | `src/fnb_scenario_api/adapters/google_maps.py:72`, `src/fnb_scenario_api/connectors/google_maps_client.py`, `workshop_coffee_reviews_raw.json` (20 reviews), `workshop_coffee_step1_preview.db` (16 unique rows; 4 empty dupes; `published_at=null`, `review_external_id=null`). |
| `A2` | `refresh.py` + `scripts/refresh_reviews.py` reads API/JSON/CSV, posts only new reviews via `POST /v1/ingest/reviews`, preserves `scenarios`, `--dry-run`, `--rate-limit-seconds`, fail-closed, summary report, offline tests | **PASS WITH NOTES** | Never writes/deletes `scenarios` or `raw_reviews` (only `GET /v1/raw-reviews` and `POST /v1/ingest/reviews`). Supports `--dry-run`, `--rate-limit-seconds`, JSON/CSV. Caveats: `H2C3-01` (snapshot filename mismatch), `H2C3-02` (`scenarios` override URL missed + pagination guard), `H2C3-05` (exit `0` on `error`, `--max-reviews -1`, direct `python3` import failure). |
| `C2` | Schema/Hard Gate conformance & zero author PII leaked anywhere (repo, DB, rejected rows, metadata, reports) | **PASS WITH NOTES** | Zero PII leaks across all snapshots, report, DB (all 16 rows + 5 other tables), HAR headers, and repo files. Defense-in-depth caveat: `H2C3-03` (`strip_author_pii_fields` is shallow-only). Docs/metadata notes in `H2C3-06`. |
| `C3` | `.har`/snapshots outside Git & sealed; ZERO CAPTCHA/anti-bot/limited-view bypass; zero commit/push, deleted files, or `.db` clutter | **PASS WITH NOTES** | Artifacts seal `69/69`, pin `49/49`, zero `.db`/`.har` in repo, zero stealth/UA/proxy/CAPTCHA bypass, `SourceBlockedError` stops immediately (`exit 2`). Hardening caveat: `H2C3-04` (`detect_block_signal` edge cases when called directly). |
| `V3` | Independent deep PII/compliance, anti-bot, code/script/docs parity, and `artifact_seal.py verify` | **COMPLETE** | All 6 audit sections executed read-only; live repros recorded below. |

## Artifact Integrity & Pin Check

### External Artifacts (`/Users/apple/Artifacts/fnb-scenario-api/`)
- `artifact_seal.py verify /Users/apple/Artifacts`: **`AGENT_OK: Nguyên vẹn 100% (69/69 file khớp SHA-256)`** (exit `0`).
- Directory listing (`ls -la`):
  - `rpc_index.json` (16,252 bytes) — list of 18 RPC records (`content_type`, `file`, `size`, `status`, `url`).
  - `rpc_responses/` (18 files: `rpc_00.txt` .. `rpc_17.txt`).
  - `workshop_coffee_capture.har` (17,355,985 bytes) — 396 entries; `cookie` (186), `set-cookie` (3), `x-goog-api-key` (1) all `[REDACTED]`; `request.cookies` and `response.cookies` empty (0/396).
  - `workshop_coffee_ingest_report.json` (17,131 bytes) — clean.
  - `workshop_coffee_reviews_raw.json` (7,473 bytes) — clean.
  - `workshop_coffee_step1_preview.db` (180,224 bytes) — 16 rows in `raw_reviews`, clean.

### Repo Pin & Git State
- `shasum -a 256 -c plans/pin/handoff2-wave1.sha256`: **`49/49 OK`** (exit `0`).
- `git status --short`: modified (`README.md`, `src/fnb_scenario_api/adapters/__init__.py`, `src/fnb_scenario_api/connectors/README.md`), untracked (`scripts/refresh_reviews.py`, `src/fnb_scenario_api/adapters/google_maps.py`, `src/fnb_scenario_api/connectors/google_maps_client.py`, `src/fnb_scenario_api/refresh.py`, `tests/test_google_maps_adapter.py`, `tests/test_refresh_reviews.py`, `plans/acceptance-handoff2.md`, `plans/pin/h2-chk*.marker`, `plans/pin/handoff2-*.sha256`). Zero deleted project files.
- `git log -n 3 --oneline`: `f0448b5` (HEAD), `24ba298`, `71eb1e9` (`plans/acceptance-handoff2.md:6` lists `71eb1e9` — see `H2C3-06`).
- Stray `*.db` / `*.sqlite*` / `*.har` inside repo: **0**.

## Detailed Compliance Audits

### 1. HAR Header Scrubbing (`workshop_coffee_capture.har`)
- `cookie`: 186/186 `[REDACTED]`
- `set-cookie`: 3/3 `[REDACTED]`
- `authorization`: 0 occurrences
- `x-goog-api-key`: 1/1 `[REDACTED]`
- `x-client-data`: 0 occurrences
- `request.cookies` / `response.cookies` arrays: 0/396 non-empty
- `request.postData` auth/cookie/token keyword hits: 0
- `referer` query param keys: `['ftid', 'gl', 'hl', 'q', 'wli']` (no auth/token/API keys)
- Non-redacted URL query params matching sensitive names: `pb` (18 — Google Maps protobuf viewport/place params, not auth tokens).
- Response bodies: `entry[000]` HTML has 4 `AIza` public Maps browser keys; `entry[261]` and `entry[282]` JS bundles have 1 `AIza` each and cookie-name string literals (`SAPISID`, `__Secure-1PAPISID`, `__Secure-3PAPISID`) with **no assigned token values**; `entry[002]` and `entry[261]` contain `broofa.com` (OSS JS comment); `0` `maps/contrib`, `0` `@gmail.com`, `0` `limited view`.

### 2. Anti-Bot / CAPTCHA / Retry Compliance
- `src/fnb_scenario_api/connectors/google_maps_client.py:92-113`: single plain `httpx.Client.get(url)` with `follow_redirects=True`, zero custom `User-Agent`, zero stealth/fingerprint/proxy headers, zero cookies, zero retries.
- `src/fnb_scenario_api/refresh.py:184-200`: `make_live_probe_fetcher` runs `fetch_public_place_page` once and ALWAYS raises `SourceBlockedError` (refuses to scrape/bypass dynamic review UI).
- `src/fnb_scenario_api/refresh.py:228-241,306-331`: catches `SourceBlockedError`, API `403`/`429`, and `httpx.HTTPError`, sets `halted_due_to_block=True`, breaks immediately without retrying; CLI returns exit code `2`.
- `pyproject.toml:12`: lists `tenacity>=9.0,<10.0`, unused across `src/`, `scripts/`, `tests/`.

### 3. Docs Parity Check
- `README.md:59`: matches `GoogleMapsReviewAdapter`, `scripts/refresh_reviews.py`, and fail-closed live probe.
- `README.md:23`: **mismatch** with actual snapshot filename in `/Users/apple/Artifacts/fnb-scenario-api/` (`H2C3-01`); also omits 6 CLI flags (`H2C3-06`).
- `src/fnb_scenario_api/connectors/README.md:3-7`: matches `FORBIDDEN_AUTHOR_PII_KEYS`, `SourceBlockedError`, `GoogleMapsReviewAdapter`, and all 4 `google_maps_client.py` functions (`parse_preview_place_rpc`, `load_snapshot_reviews`, `detect_block_signal`, `fetch_public_place_page`); omits note that `strip_author_pii_fields` is shallow-only (`H2C3-03`) and that `detect_block_signal` also checks `503`/`recaptcha`/`sign in`.
- `scripts/refresh_reviews.py:45`: `--source-dir` help text omits `<business_id>_reviews_raw.json`.
- `docs/spec.md:17`: slightly behind wave 1 (doesn't mention `google_maps_client.py` fail-closed probe / `scripts/refresh_reviews.py`).

## Findings Table (`H2C3-01` .. `H2C3-06`)

| ID | Severity | Area / Acceptance | Location | Finding & Reproducible Evidence | Recommended Fix |
|---|---|---|---|---|---|
| `H2C3-01` | **MEDIUM** | Docs/CLI Parity (`A2`, `C2`) | `README.md:23`, `src/fnb_scenario_api/refresh.py:173-176`, `scripts/refresh_reviews.py:45` | `make_snapshot_fetcher` looks only for `<business_id>.json` or `<business_id>_reviews_raw.json`. The real artifact in `/Users/apple/Artifacts/fnb-scenario-api/` is `workshop_coffee_reviews_raw.json`, while `business_id` is `ChIJdyfroEYvdTER2m7eTz44Bns`. Running the exact README command against that business silently skips it (`rc=0`). **Repro:** `uv run python scripts/refresh_reviews.py --businesses-file <tmp_workshop.json> --source-dir /Users/apple/Artifacts/fnb-scenario-api --dry-run` → `ChIJdyfroEYvdTER2m7eTz44Bns skipped_no_snapshot 0 ... No snapshot file found` (`rc=0`). Help text at `scripts/refresh_reviews.py:45` also omits `<business_id>_reviews_raw.json`. | Update `README.md:23` and `scripts/refresh_reviews.py:45` to state `<business_id>.json` / `<business_id>_reviews_raw.json` explicitly (and optionally add fallback matching `place.business_id` inside `*.json` snapshots in `make_snapshot_fetcher` or document required rename/symlink outside Git). |
| `H2C3-02` | **MEDIUM** | Refresh Contract (`A2`) | `src/fnb_scenario_api/refresh.py:126-160`, `src/fnb_scenario_api/services/ingestion.py:490-500,557-576`, `src/fnb_scenario_api/routes/reviews.py:87,91` | `fetch_businesses_from_api` reads only `GET /v1/raw-reviews` (`page_size=200`, matching `routes/reviews.py:87` `le=200`), so a `business_url` override set via `POST /v1/scenarios` or `PATCH /v1/scenarios/{scenario_id}` is never seen during refresh. Additionally, `page_size` isn't validated `1..200` client-side (**Repro:** `page_size=201` → `HTTPStatusError 422`), `offset` pagination over `created_at DESC, id DESC` can shift under concurrent inserts, and `while True:` (`refresh.py:134`) has no duplicate-page/max-page guard. | Validate `1 <= page_size <= 200`; add max-page/seen-page termination guard; optionally read `GET /v1/scenarios` to prefer curated `business_url` overrides (or document that overrides live only on `scenarios` and are ignored by refresh). Catch `httpx.HTTPError` from `fetch_businesses_from_api` cleanly in CLI. |
| `H2C3-03` | **MEDIUM** | PII Defense-in-Depth (`C2`) | `src/fnb_scenario_api/adapters/google_maps.py:13-38`, `src/fnb_scenario_api/connectors/README.md:6` | `strip_author_pii_fields` performs a shallow copy stripping only top-level keys in `FORBIDDEN_AUTHOR_PII_KEYS`. **Repro:** `nested_dict` retains `meta.author_name`/`author_info.name`; `nested_list_of_dicts` retains `items[].reviewer_id`; camelCase/variant keys (`authorName`, `profilePhotoUrl`, `reviewerId`, `userId`, `contrib_id`, `contributor_url`, `owner_response.author`, `avatar`) survive; non-string key `{123: 'val'}` raises `AttributeError: 'int' object has no attribute 'strip'`. *(Not currently exploitable into DB because `GoogleMapsReviewAdapter.to_ingest_item` maps an explicit allowlist into `StrictInputModel` `extra="forbid"`, but risky for direct callers / snapshot writers.)* | Make `strip_author_pii_fields` recursive over `dict`/`list`, guard `isinstance(k, str)`, normalize camelCase to snake_case (or expand blocklist / document shallow behavior), and note the contract in `connectors/README.md`. |
| `H2C3-04` | **LOW** | Block Detection Hardening (`C3`) | `src/fnb_scenario_api/connectors/google_maps_client.py:12-46,92-113` | Direct calls to `detect_block_signal` miss: `status_code=401`/`451` (and `fetch_public_place_page` returns `resp.text` on `404`/`500`), redirects to `accounts.google.com`/`consent.google.com` (`follow_redirects=True`), HTML-escaped `You&#39;re seeing a limited view`, and gates located after byte `20000` (`[:20000]` cap). Lines `37,40` also interpolate raw `final_url` (including query string) into `SourceBlockedError.reason`, which `format_summary_table`/`--report-out` emit. *(Mitigated today in CLI because `make_live_probe_fetcher` always raises `SourceBlockedError`.)* | Add `401`/`451` (and reject non-2xx in `fetch_public_place_page`), check `accounts.google.com`/`consent.google.com` redirect hosts, unescape HTML entities (or match `&#39;|&apos;`), scan beyond 20 KB, and strip query strings from `final_url` in error messages. |
| `H2C3-05` | **LOW** | CLI Safety & Error Handling (`A2`) | `scripts/refresh_reviews.py:1,12,18,100`, `src/fnb_scenario_api/refresh.py:118-120,249-256,306-345` | Six CLI/contract rough edges verified by repro: (1) CLI returns `rc=0` when snapshot raises `JSONDecodeError` (`status='error'`, error exit swallowed); (2) `python3 scripts/refresh_reviews.py --help` fails with `ModuleNotFoundError: No module named 'fnb_scenario_api'` (works under `uv run python`/`.venv/bin/python`); (3) `max_reviews=-1` slices `raw_reviews[:-1]` (`fetched=2` of `3`) and `>500` hits API `422`; (4) `adapter.to_ingest_item` is outside `try/except` so one invalid snapshot (`location='SGN'`) aborts the entire run with uncaught `ValueError`; (5) `load_businesses_from_file` turns JSON string `"Bakery"` into `['B','a','k','e','r','y']` and keeps duplicate `business_id` entries; API `500`/`422` is labeled `status='blocked'`; (6) unused `import sys` at `scripts/refresh_reviews.py:12`. | Validate `--max-reviews` (`1..500`), `--rate-limit-seconds >= 0`, `--timeout-seconds > 0`; return `1` if any `status == 'error'` (`2` for `halted_due_to_block`); verify `isinstance(..., list)` for `raw_secondary_categories` and dedupe `business_id`; distinguish API `4xx/5xx` from `blocked`; catch per-business `ValueError`/`ValidationError` (keep fail-closed on secret errors); remove unused `import sys`; document `uv run python` in docstring. |
| `H2C3-06` | **LOW** | Metadata & Docs Hygiene (`C2`, `C3`) | `plans/acceptance-handoff2.md:6`, `pyproject.toml:12`, `src/fnb_scenario_api/adapters/google_maps.py:59`, `docs/spec.md:17`, `README.md:23`, `tests/test_google_maps_adapter.py:23-24,56,91-104`, `tests/test_regressions_api.py:781,823` | Minor hygiene items: (a) `acceptance-handoff2.md:6` lists base commit `71eb1e9`, while `HEAD` is `f0448b5` (2 docs-only commits ahead: `24ba298`, `f0448b5`, diff `+2/-8` lines in `README.md` and `docs/spec.md`); (b) `tenacity>=9.0,<10.0` in `pyproject.toml:12` is unused; (c) `_parse_iso_datetime("2026-12-20")` returns naive `datetime` (normalized to UTC server-side, harmless); (d) `README.md:23` omits 6 CLI flags (`--api-base-url`, `--max-reviews`, `--timeout-seconds`, `--min-score`, `--max-age-days`, `--report-out`) and `docs/spec.md:17` omits the fail-closed live probe; (e) `tests/` cites real public venue metadata (`The Workshop Coffee`, `ChIJdyfroEYvdTER2m7eTz44Bns`, public address — zero author PII). | Update base commit note if tracking, remove unused `tenacity` if not planned, attach `tzinfo=UTC` to naive ISO dates in `_parse_iso_datetime`, list remaining CLI flags in `README.md`/`docs/spec.md`, and optionally swap public venue identifiers in tests for synthetic names in the public repo. |

## Unresolved Questions

1. Should `make_snapshot_fetcher` support discovering snapshot JSON files by inspecting `place.business_id` (so filenames like `workshop_coffee_reviews_raw.json` work directly), or should the team standardize on `<business_id>.json` / `<business_id>_reviews_raw.json`?
2. Should `fetch_businesses_from_api` prefer `business_url` overrides from `GET /v1/scenarios` when they differ from `GET /v1/raw-reviews`, or should `raw_reviews` remain the single source of truth for refresh URLs?
3. Are the 4 `lh3.googleusercontent.com` URLs inside sealed `rpc_responses/rpc_00.txt` (outside Git) strictly venue assets, or should future capture scripts strip those from `rpc_responses/` too?

Status: PASS_WITH_NOTES
