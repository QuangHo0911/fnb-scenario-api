# Acceptance Criteria — Handoff 2 (Connector, Real Sample Ingest & Refresh CLI)

Run ID: `fnb-scenario-handoff2-20261230-01`
Workspace: `/Users/apple/Products/fnb-scenario-api`
External Artifacts: `/Users/apple/Artifacts/fnb-scenario-api/` (sealed via `artifact_seal.py`)
Base commit: `71eb1e9382709e914e25d7b80a8cc9948033944f`

## Requirements (`A*`)
- **A1:** Built `GoogleMapsReviewAdapter` (subclassing `BaseReviewAdapter`) + `google_maps_client.py` integrated into `fnb-scenario-api`, ingested 20 real newest reviews of **The Workshop Coffee** (`ChIJdyfroEYvdTER2m7eTz44Bns`, `gcid:cafe`, `HCM`) into temp DB outside Git (`/Users/apple/Artifacts/fnb-scenario-api/workshop_coffee_step1_preview.db`).
- **A2:** `refresh.py` + `scripts/refresh_reviews.py` CLI reads business list from API or JSON/CSV file, pushes only new reviews via `POST /v1/ingest/reviews`, preserves curated `scenarios`, supports `--dry-run`, `--rate-limit-seconds`, fails closed on network/CAPTCHA/anti-bot/limited view, prints summary report, and includes offline automated tests.

## Constraints (`C*`)
- **C1:** Zero fabricated or altered `text_original`, `rating`, or `published_at` vs captured source snapshot (`workshop_coffee_reviews_raw.json`); missing/relative fields remain `null`.
- **C2:** Strict conformance to `fnb-scenario-api` schema/OpenAPI & all Hard Gates (`HG-PII-01`, `HG-REV-01..05`, `HG-BIZ-01..02`, `HG-CAT-01..03`, `HG-SCN-01..04`); zero author PII leaked anywhere (repo, ingested DB, rejected rows, metadata, reports).
- **C3:** `.har` and raw snapshots stored outside Git in `/Users/apple/Artifacts/fnb-scenario-api/` and sealed via `artifact_seal.py`; ZERO CAPTCHA/anti-bot/limited-view bypass code; zero `git commit/push`, zero deleted project files, zero `.db` clutter in repo root.

## Independent Checks (`V*`)
- **V1 (Checker 1 — flash):** 100% verbatim field-by-field parity check between `workshop_coffee_reviews_raw.json` (and `rpc_responses/rpc_00.txt`) and DB rows in `workshop_coffee_step1_preview.db`.
- **V2 (Checker 2 — flash):** OpenAPI/schema check, 2nd-run idempotent ingest (`dedupe_key`, 0 new rows), full `uv run pytest`, and `public_firewall.py` (`AGENT_OK`).
- **V3 (Checker 3 — non-flash judgment):** Deep PII/compliance audit (including HAR/snapshots/rejected rows/metadata), zero anti-bot/CAPTCHA bypass audit, code/script/docs consistency audit, and `artifact_seal.py verify`.
