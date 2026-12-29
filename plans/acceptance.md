# Acceptance Criteria — `fnb-scenario-api` Independent Audit & Fix Wave

Run ID: `fnb-scenario-audit-20261230-01`
Controller: Antigravity main session (commit pin `08cbc6b21a4a81765b2304794514d451b8f24366`, SHA-256 pin `plans/pin/wave1-pin.sha256`)
Operating Mode: **Supervised** (3 clean-context read-only VERIFY checkers → 1 clean-context BUILD fixer → independent post-fix VERIFY pass)
Max verify→fix rounds: `3`

## Requirements (`A*`)
- **A1:** API operates strictly as a 2-layer model (`raw_reviews` → `scenario_reviews` → `scenarios`) supporting both 1-1 and N-1 synthesized Vietnamese CX scenarios.
- **A2:** Location values are strictly `HCM | HAN | DAD`; core Phase 1 seed contains exactly 3 approved VN categories (`gcid:cafe`, `gcid:steak_house`, `gcid:live_music_bar`) with idempotent seeding and Phase 2 bulk-import readiness (`POST /v1/categories/bulk-import`).
- **A3:** Review selection enforces Hard Filters (`HG-REV-01..05`) and deterministic 0–100 CX scoring rubric accurately across Vietnamese, English, and mixed reviews without rejecting concise high-signal journey reviews or accepting junk/spam/non-F&B/stale/empty reviews.
- **A4:** Unknown `raw_category` follows fail-closed quarantine (`source_category_mappings` + `ingestion_quarantine`) without breaking valid items in the batch, and supports approve → `reprocess` cleanly.
- **A5:** API enforces data boundaries & PII hygiene (`HG-PII-01`, `HG-CAT-01..03`, `HG-SCN-01..04`) — rejecting author PII fields, phone/email/URL leaks, inactive/missing categories, placeholder titles/names, and links to non-`accepted` reviews.
- **A6:** All 6 database tables migrate cleanly via Alembic (`upgrade head → downgrade base → upgrade head`), match SQLAlchemy ORM metadata accurately, enforce FK constraints on SQLite, and expose accurate OpenAPI docs matching `docs/spec.md` & `README.md`.

## Constraints & Edge Cases (`C*`)
- **C1:** Checkers are strictly read-only on `src/`, `tests/`, `docs/`, `pyproject.toml`, `alembic.ini`, `README.md`, `AGENTS.md`, `.gitignore`; they may only write their own report file in `plans/reports/` (and temp test DBs inside `/tmp` or pytest `tmp_path`, cleaned up afterward).
- **C2:** No secrets, `.env`, or customer data committed or leaked; `public_firewall.py` must return `AGENT_OK`.
- **C3:** No swallowed exit codes, no `--no-verify`, no skipped tests, no mocking away real DB/FK behavior.
- **C4:** Fixer agent works in a fresh session, fixes ONLY verified defects (plus adds regression tests for every fix), and does NOT widen scope (e.g., no building Google Maps scrapers, CAPTCHA bypasses, or LLM integrations).
- **C5:** Final report to Quang (Table A) must explain in plain Vietnamese for a non-coder: what defect was found, what was fixed, and the real-world value/impact of the fix.
- **C6:** No `git push`, no file deletion outside temporary test artifacts, no edits outside `/Users/apple/Products/fnb-scenario-api`.

## Independent Checks (`V*`)
- **V1:** SHA-256 pin check proves checkers left all 39 pinned project files untouched.
- **V2:** Alembic cycle (`upgrade head → downgrade base → upgrade head`) + ORM vs migration drift check passes cleanly.
- **V3:** Adversarial test suite probes (`HG-REV-01..05`, `HG-PII-01`, `HG-CAT-01..03`, `HG-SCN-01..04`, accent collisions, timezone edges, batch duplicates, quarantine state machine, scenario-review consistency).
- **V4:** Full uncached `uv run pytest` passes after the fixer's last edit with regression tests covering every fixed defect.
- **V5:** `AUTO_CREATE_SCHEMA=false` app startup after `alembic upgrade head` succeeds and serves valid OpenAPI matching documented routes.
- **V6:** `python3 /Users/apple/opc/spine/public_firewall.py /Users/apple/Products/fnb-scenario-api` returns `AGENT_OK`.
- **V7:** Independent verifier re-checks the fixed codebase after the builder's last edit (builder ≠ final verifier).
