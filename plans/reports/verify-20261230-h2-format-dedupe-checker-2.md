# Verification Report — Checker 2 (Format, OpenAPI/Schema, Dedupe 2nd-Run, Pytest & Firewall)

- **Run ID:** `fnb-scenario-handoff2-20261230-01`
- **Role:** `VERIFY` (Checker 2 — Format & Dedupe, `flash` tier)
- **Workspace:** `/Users/apple/Products/fnb-scenario-api`
- **Acceptance IDs in Scope:** `A1`, `A2`, `C2`, `C3`, `V2`
- **Scope Boundary:** Read-only audit; created only this report under `plans/reports/`; used temporary DB/files strictly under `/tmp/fnb_h2_chk2_*` and removed them before exit. Sealed `/Users/apple/Artifacts/fnb-scenario-api/workshop_coffee_step1_preview.db` was never mutated.

---

## 1. Unverified Items First (`UNKNOWN` / Out of Scope for Checker 2)

- **V1 (`C1` verbatim parity):** Field-by-field parity between `workshop_coffee_reviews_raw.json`, `rpc_responses/rpc_00.txt`, and `workshop_coffee_step1_preview.db` rows was **NOT** audited by Checker 2 (assigned to Checker 1).
- **V3 (deep HAR/PII, anti-bot audit, `artifact_seal.py verify`):** Deep inspection of `workshop_coffee_capture.har`, `rpc_responses/`, `workshop_coffee_ingest_report.json` PII absence, full anti-bot code audit, and `artifact_seal.py verify` were **NOT** executed by Checker 2 (assigned to Checker 3).
- **Live external network refresh:** `scripts/refresh_reviews.py` without `--source-dir` against live `https://www.google.com/maps/...` or a standalone running `uvicorn` server process was **NOT** executed; CLI `--dry-run` was verified via `--businesses-file` + `--source-dir`, and `fetch_businesses_from_api` + `run_refresh` (`dry_run=True` and `dry_run=False`) were verified in-process via `fastapi.testclient.TestClient` against the copied SQLite DB.

---

## 2. Executive Conclusion & Claims Ledger

**Overall Verdict (Checker 2 Scope `A1, A2, C2, C3, V2`):** **PASS** — Zero defects (`0 CRITICAL`, `0 HIGH`, `0 MEDIUM`, `0 LOW`) found in schema/OpenAPI validity, 2nd-run idempotent ingestion (`dedupe_key`), CLI `--help` / `--dry-run`, uncached `pytest` (`41/41`), `public_firewall.py` (`AGENT_OK`), or repo root hygiene.

### Evidence Ledger
- **[FACT]** Re-ingesting all 20 reviews from `/Users/apple/Artifacts/fnb-scenario-api/workshop_coffee_reviews_raw.json` via `GoogleMapsReviewAdapter` -> `POST /v1/ingest/reviews` against `/tmp/fnb_h2_chk2_copy.db` returned HTTP `200` with `total=20, accepted=0, rejected=0, quarantined=0, duplicates=20`.
- **[FACT]** `raw_reviews` row count in `/tmp/fnb_h2_chk2_copy.db` remained `16` before and after 2nd-run ingestion (`distinct(dedupe_key)=16`, `dup_groups=0`, `scenarios=0`, `ingestion_quarantine=0`). (Note: 5 of the 20 raw reviews have `text_original=""` and share the same fallback `dedupe_key`, so run 1 created 16 rows and marked 4 intra-batch duplicates; run 2 marked all 20 as duplicates.)
- **[FACT]** All 20 records adapted by `GoogleMapsReviewAdapter.to_ingest_item()` (`src/fnb_scenario_api/adapters/google_maps.py:86-146`) passed strict `RawReviewIngestItem` validation (`src/fnb_scenario_api/schemas.py:124-141`), and `RawReviewIngestItem` enforces `extra="forbid"` (`StrictInputModel`, `schemas.py:38-41`), rejecting extra `author_name` with Pydantic `extra_forbidden`.
- **[FACT]** `app.openapi()` produced OpenAPI `3.1.0` with `15` paths, `18` HTTP operations, `40` component schemas, and `0` broken `$ref` pointers (`broken_refs=[]`).
- **[FACT]** `uv run python scripts/refresh_reviews.py --help` exited `0` and `--dry-run` with `--businesses-file` + `--source-dir` exited `0` (`fetched=20, new_accepted=0, rejected=0, quarantined=0, duplicates=0`). In-process `TestClient` execution of `fetch_businesses_from_api` + `run_refresh` against `/tmp/fnb_h2_chk2_copy.db` returned `count=1` business (`ChIJdyfroEYvdTER2m7eTz44Bns`), `dry_run=True` (`fetched=20`), and `dry_run=False` (`duplicates=20`, `halted_due_to_block=False`).
- **[FACT]** Uncached `uv run pytest -v --cache-clear` exited `0` with `41 passed, 1 warning in 1.79s` (`0` failed, `0` skipped).
- **[FACT]** `python3 /Users/apple/opc/spine/public_firewall.py /Users/apple/Products/fnb-scenario-api` exited `0` with `AGENT_OK: Sạch — không thấy lộ mật khẩu/từ khóa cấm trong fnb-scenario-api`.
- **[FACT]** `find /Users/apple/Products/fnb-scenario-api -maxdepth 4 -name "*.db" -not -path "*/.venv/*" -not -path "*/.git/*"` returned empty (no stray `.db` files in repo root or tree), and all `/tmp/fnb_h2_chk2_*` temp files were removed.
- **[INFERENCE]** Based on `additionalProperties: false` in OpenAPI `RawReviewIngestItem` and `strip_author_pii_fields` in `google_maps.py:34-36` + `google_maps_client.py:76-83`, the API ingest boundary rejects undeclared reviewer PII fields consistently with `HG-PII-01`.
- **[ASSUMPTION]** `workshop_coffee_step1_preview.db` on disk at `/Users/apple/Artifacts/fnb-scenario-api/` was unaltered before copy and represents the exact Step 1 preview DB produced by the build step.

---

## 3. Acceptance Criteria Matrix (`A1`, `A2`, `C2`, `C3`, `V2`)

| Acceptance ID | Scope Checked by Checker 2 | Outcome | Evidence |
| :--- | :--- | :--- | :--- |
| **A1** | `GoogleMapsReviewAdapter` + `load_snapshot_reviews` adapt all 20 reviews from `workshop_coffee_reviews_raw.json`; 2nd run against DB copy yields 20 duplicates, 16 rows unchanged | **PASS** | `src/fnb_scenario_api/adapters/google_maps.py:86-146`, `src/fnb_scenario_api/connectors/google_maps_client.py:76-83`; `POST /v1/ingest/reviews` -> `total=20, duplicates=20`, DB rows `16 -> 16` |
| **A2** | `scripts/refresh_reviews.py --help`, CLI `--dry-run` with `--businesses-file` + `--source-dir`, in-process `fetch_businesses_from_api` + `run_refresh`, offline unit tests | **PASS** | `scripts/refresh_reviews.py:28-104`, `src/fnb_scenario_api/refresh.py:130-353`; CLI `--dry-run` exit `0`; `tests/test_refresh_reviews.py` (3/3 passed) |
| **C2** | `RawReviewIngestItem` strict Pydantic validation + `HG-PII-01` `extra="forbid"`, OpenAPI `3.1.0` schema integrity (15 paths / 18 ops, 0 broken `$ref`), `dedupe_key` uniqueness | **PASS** | `src/fnb_scenario_api/schemas.py:38-41,124-141`; `additionalProperties: false`, `extra_forbidden` verified; `paths=15, ops=18, broken_refs=[]`; `dup_groups=0` |
| **C3** | Zero stray `*.db` in repo root/tree; `public_firewall.py` clean (`AGENT_OK`); sealed artifact DB never modified | **PASS** | `find ... -name "*.db"` empty; `public_firewall.py` exit `0` (`AGENT_OK`); temp DB copy isolated in `/tmp/fnb_h2_chk2_copy.db` and deleted |
| **V2** | OpenAPI/schema check, 2nd-run idempotent ingest (`dedupe_key`, 0 new rows), full uncached `uv run pytest -v --cache-clear`, `public_firewall.py` | **PASS** | All 4 sub-checks passed with exit code `0` (`41 passed`, `0 skipped`, `duplicates=20`, `AGENT_OK`) |

---

## 4. Exact Command & Probe Outputs

### 4.1 Check 1 & 3 — 2nd-Run Idempotent Ingest (`/tmp/fnb_h2_chk2_copy.db`), Pydantic Strict Validation & OpenAPI Check
Command:
```zsh
cp /Users/apple/Artifacts/fnb-scenario-api/workshop_coffee_step1_preview.db /tmp/fnb_h2_chk2_copy.db && uv run python - <<'PY'
# (inspected raw_reviews before/after, validated 20/20 RawReviewIngestItem, validated app.openapi() refs, POST /v1/ingest/reviews)
PY
```
Observed output (exit code `0`):
```text
BEFORE_DB: raw_reviews=16, distinct_dedupe_key=16, scenarios=0, quarantine=0
SNAPSHOT_LOADED: reviews_count=20
PYDANTIC_STRICT_VALIDATION: 20/20 RawReviewIngestItem valid
OPENAPI: paths=15, ops=18, component_schemas=40, broken_refs=[]
OPENAPI_RAW_REVIEW_INGEST_ITEM_ADDITIONAL_PROPS: False
OPENAPI_RAW_REVIEW_INGEST_ITEM_REQUIRED: ['business_name', 'location', 'raw_category', 'text_original']
POST_INGEST_STATUS: 200
POST_INGEST_COUNTS: total=20, accepted=0, rejected=0, quarantined=0, duplicates=20
AFTER_DB: raw_reviews=16, distinct_dedupe_key=16, scenarios=0, quarantine=0, dup_groups=0
```

OpenAPI `15` paths / `18` ops and `HG-PII-01` `extra="forbid"` probe (exit code `0` for OpenAPI + `extra_forbidden`):
```text
OPENAPI_VERSION=3.1.0, PATHS=15, OPS=18
  GET    /health
  GET    /v1/categories
  POST   /v1/categories
  POST   /v1/categories/bulk-import
  PATCH  /v1/categories/{category_code}
  GET    /v1/category-mappings
  PATCH  /v1/category-mappings/{mapping_id}
  POST   /v1/ingest/reviews
  GET    /v1/quarantine
  POST   /v1/quarantine/reprocess
  GET    /v1/quarantine/summary
  GET    /v1/raw-reviews
  POST   /v1/raw-reviews/preview-score
  GET    /v1/raw-reviews/{review_id}
  GET    /v1/scenarios
  POST   /v1/scenarios
  GET    /v1/scenarios/{scenario_id}
  PATCH  /v1/scenarios/{scenario_id}
HG_PII_01_EXTRA_FORBID_VERIFIED: extra_forbidden
```

### 4.2 Check 2 — `scripts/refresh_reviews.py --help`, CLI `--dry-run`, & In-Process `TestClient` Refresh
Command (`--help`, exit code `0`):
```zsh
uv run python scripts/refresh_reviews.py --help
```
Output excerpt:
```text
usage: refresh_reviews.py [-h] [--api-base-url API_BASE_URL]
                          [--businesses-file BUSINESSES_FILE]
                          [--source-dir SOURCE_DIR]
                          [--max-reviews MAX_REVIEWS]
                          [--rate-limit-seconds RATE_LIMIT_SECONDS]
                          [--timeout-seconds TIMEOUT_SECONDS]
                          [--min-score MIN_SCORE]
                          [--max-age-days MAX_AGE_DAYS] [--dry-run]
                          [--report-out REPORT_OUT]
```

Command (`--dry-run` with temp `--businesses-file`, `--source-dir`, `--report-out`, exit code `0`):
```zsh
uv run python scripts/refresh_reviews.py \
  --businesses-file /tmp/fnb_h2_chk2_biz.json \
  --source-dir /tmp/fnb_h2_chk2_snaps \
  --dry-run \
  --rate-limit-seconds 0 \
  --report-out /tmp/fnb_h2_chk2_report.json
```
Observed output:
```text
Refresh Summary (dry_run=True, businesses=1, halted_due_to_block=False)
business_id                  status              fetched   new   rej  quar   dup  detail
----------------------------------------------------------------------------------------------------
ChIJdyfroEYvdTER2m7eTz44Bns  dry_run                  20     0     0     0     0  dry-run: skipped POST /v1/ingest/reviews
----------------------------------------------------------------------------------------------------
TOTAL                                                 20     0     0     0     0
EXIT_CODE=0
```
In-process `TestClient` (`fetch_businesses_from_api` + `run_refresh`, exit code `0`):
```text
FETCH_BUSINESSES_FROM_API: count=1, ids=['ChIJdyfroEYvdTER2m7eTz44Bns'], urls=['https://www.google.com/maps/place/The+Workshop+Coffee/@10.7734764,106.7056037,17z/data=!3m1!4b1!4m6!3m5!1s0x31752f46a0eb2777:0x7b06383e4fde6eda!8m2!3d10.7734764!4d106.7056037!16s%2Fg%2F11b5qslzq8']
IN_PROCESS_DRY_RUN: totals={'fetched': 20, 'new_accepted': 0, 'rejected': 0, 'quarantined': 0, 'duplicates': 0}, halted=False
IN_PROCESS_2ND_RUN: totals={'fetched': 20, 'new_accepted': 0, 'rejected': 0, 'quarantined': 0, 'duplicates': 20}, halted=False
```

### 4.3 Check 4 — Uncached Pytest Suite
Command (exit code `0`):
```zsh
uv run pytest -v --cache-clear
```
Observed output summary:
```text
collected 41 items
...
41 passed, 1 warning in 1.79s
```
(Warning is `StarletteDeprecationWarning` from `fastapi/testclient.py:1` regarding `httpx` / `httpx2`.)

### 4.4 Check 5 & 6 — Public Firewall, Repo `.db` Hygiene, and Temp Cleanup
Commands & observed outputs:
```text
$ python3 /Users/apple/opc/spine/public_firewall.py /Users/apple/Products/fnb-scenario-api
AGENT_OK: Sạch — không thấy lộ mật khẩu/từ khóa cấm trong fnb-scenario-api
FIREWALL_EXIT=0

$ find /Users/apple/Products/fnb-scenario-api -maxdepth 4 -name "*.db" -not -path "*/.venv/*" -not -path "*/.git/*"
(empty, exit code 0)

$ rm -rf /tmp/fnb_h2_chk2_* && ls -la /tmp/fnb_h2_chk2_* 2>&1
zsh:1: no matches found: /tmp/fnb_h2_chk2_*
```

---

## 5. Findings

No defects (`CRITICAL`, `HIGH`, `MEDIUM`, or `LOW`) identified within Checker 2 scope (`A1`, `A2`, `C2`, `C3`, `V2`).

---

## 6. Weakest Link & Unresolved Questions

- **Weakest link (1 line):** CLI verification covered `--businesses-file` + `--source-dir` `--dry-run` offline and `run_refresh` in-process via `TestClient`, not `scripts/refresh_reviews.py` over TCP against a live `uvicorn` process.
- **Unresolved questions:** None within Checker 2 (`V2`) scope; awaiting Checker 1 (`V1`) verbatim parity and Checker 3 (`V3`) PII/HAR/`artifact_seal.py` results.

Status: PASS
