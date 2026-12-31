# Handoff 4 Independent Verification — Checker 1 (`V1-round1`)

- **Run ID:** `fnb-scenario-handoff4-20261231-01`
- **Role:** `VERIFY` (fresh read-only context; DB opened strictly with `?mode=ro`; zero edits to code/DB/existing reports; zero commits; zero killed processes)
- **Verifier ID:** `V1-round1`
- **Scope:** `A1..A4` (structural/artifact checks), `C2`, `C3`, `V1` (Schema, Dedupe, Live API, Test Suite, Git History, Public Firewall & Artifact Seal)
- **Date:** `2026-12-31`
- **Verdict:** **`PASS (bounded)`** — `0 critical`, `0 major`, `3 minor`

---

## Executive Summary

All core technical, integrity, baseline-preservation, dedupe, live HTTP API, uncached test suite, git boundary, public firewall, and artifact-seal checks **PASS**:

- **Reports & baseline pin:** All `11` per-business reports (`01_..11_*.md`) + `00_discovery_plan.md` + `SUMMARY.md` present. `plans/pin/handoff4-baseline.sha256` passes `12/12 OK`.
- **Backup & live DB integrity (`?mode=ro`):** Backup DB (`chmod 600`, `-rw-------`, SHA-256 `c37db296...ebfd18`) and live DB (`915e51f0...2319f`) both pass `PRAGMA integrity_check = [('ok',)]` and `PRAGMA foreign_key_check = []`. Alembic version is `0005_review_enrichment_v2`. `ingestion_quarantine`: `1,646` rows, all `resolved` (`0` open; `802` baseline + `844` new).
- **Baseline preservation:** All `51/51` pre-existing `scenarios`, `6,490/6,490` `raw_reviews`, `136/136` `scenario_reviews`, `533/533` `categories`, and `802/802` `ingestion_quarantine` rows from `fnb_scenarios_combined_backup_pre_handoff4.db` are row-identical in `fnb_scenarios_combined.db`. In `source_category_mappings`, `1,114/1,115` rows are identical and only row `id=12` (`gcid:live_music_bar`) updated `review_count` from `3752` → `8740` (`+4,988`, exactly matching newly added `raw_reviews`) plus `updated_at`.
- **Schema & link consistency:** `review_count_used` matches `scenario_reviews` link count for `140/140` scenarios (`0` mismatches). `is_synthesized` satisfies the repository CHECK constraint (`(is_synthesized AND review_count_used > 1) OR (NOT is_synthesized AND review_count_used = 1)` per `docs/spec.md:30` and `src/fnb_scenario_api/db/models.py:230`): `22` single-review (`is_synthesized=0`), `118` multi-review (`is_synthesized=1`). `0` cross-business links, `0` non-`accepted` links, `0` place_id mismatches, `0` duplicate links within or across scenarios. All `11/11` new venues have `primary_category_code = gcid:live_music_bar`, `raw_category = Live music bar`, empty `secondary_category_codes_json`, and valid protobuf `place_id` ↔ `ftid` round-trips (`15/15` total businesses pass round-trip).
- **Uncached pytest:** `uv run pytest -v --cache-clear` → **`66 passed, 1 warning, 0 skipped` in `3.46s`**.
- **Pass-2 dedupe evidence:** All `11/11` `h4_*_dedupe_pass2.json` files report `new_accepted=0, new_rejected=0, new_quarantined=0, duplicates=N`, matching both clean snapshot length and live DB `raw_reviews` count for each venue.
- **Live HTTP API & processes:** PID `82676` (`127.0.0.1:8765`), PID `1329` (`*:8765`), PID `71211` (`127.0.0.1:8001`), and PID `83474` (`127.0.0.1:8010`) are all alive. `/health` returns `200 OK`; `GET /v1/scenarios?limit=200` returns `140` (DB `140`); `GET /v1/scenarios?category_code=gcid:live_music_bar&limit=200` returns `127` (DB `127`); all `15/15` `GET /v1/businesses/{id}/summary` calls return `200` with exact `scenario_count` and `total_reviews` parity against DB.
- **Git history, firewall & sibling repos:** Exactly `11` local commits (`a5401d3..474b4c1`), `origin/main` still at `a5401d3a5abd09491711589545801ec7526e40fe` (zero `git push`). Only `16` markdown/pin files under `plans/` were changed (zero raw JSON, `.db`, `.sqlite`, `.png`, `.har`, PII, secrets, or edits to `src/`, `scripts/`, `tests/`, `README.md`, `docs/spec.md`, or Handoff 3 files). `public_firewall.py` returned `AGENT_OK`. `google-reviews-cli` (`baf0e31`) and `google-reviews-scraper-pro` (`11bb576`) both have clean `git status -s`.
- **Artifact seal & report hashes:** `manifest.json` (`updatedAt=2026-12-31T16:54:44+00:00`) verified against all `335` files under `fnb-scenario-api/` (incl. `24` screenshots under `handoff4/screenshots/`) and `google-reviews-cli/`: `0` missing, `0` hash mismatch, `0` missing on disk. All `42/42` path-paired SHA-256 hashes cited in `plans/reports/handoff4/*.md` match disk.

---

## Findings

| ID | Severity | Area | Finding & Evidence | Suggested Fix |
|---|---|---|---|---|
| `V1-01` | `minor` | Documentation (`SUMMARY.md`) | Table column header `Scenarios` displays tuples such as `5/4/4`, `2/4/6`, `3/2/4`, `3/1/5`, `4/4/5` without explicitly declaring the order (`neg/mix/pos`). Values match the DB and all individual `01_..11_*.md` reports once read as `neg/mix/pos`, so there is no data error — only header ambiguity. | Clarify column header to `Scenarios (neg/mix/pos)` in `plans/reports/handoff4/SUMMARY.md`. |
| `V1-02` | `minor` | Documentation (`SUMMARY.md`) | Line 25 still states `Next: A4 retina Swagger UI screenshots, Artifact seal, and 3-checker parallel verification.`, though all `24` PNGs in `/Users/apple/Artifacts/fnb-scenario-api/handoff4/screenshots/` already exist and are sealed in `manifest.json` (`2026-12-31T16:54:44+00:00`). Additionally, line 6 records `Pre-run DB SHA-256: 51c6240e76c303a14b7f24bea13cc1c56aebbb3b34939405db032ac98e88126b`, whereas the `chmod 600` backup DB hash is `c37db29699127f50cac7a521b991869959914139ad99317bbcd0289a44ebfd18` (line 7 matches disk); the original pre-run live DB file hash can no longer be independently re-verified after appends. | Update line 25 status once A4/V1–V3 close, and annotate why the pre-run live hash differs from the backup copy (e.g., SQLite backup copy). |
| `V1-03` | `minor` | Git commit order | Commit `ecc4629` (`07_angela_hanoi.md`, `2026-12-31 23:20:01 +0700`) precedes commit `e3070b6` (`06_middle_cafe.md`, `2026-12-31 23:22:55 +0700`). Still exactly `1` local commit per completed business (`11` total), zero hygiene defect. | Informational only; do not rewrite history. |

*(Zero `critical`, zero `major` findings.)*

---

## Acceptance Table (`V1` Scope)

| ID | Criterion | Status | Evidence Summary |
|---|---|---|---|
| `A1` | Reports & ID integrity (`11` new venues, protobuf round-trip, `gcid:live_music_bar`) | **PASS (bounded)** | `00_discovery_plan.md` + `01_..11_*.md` + `SUMMARY.md` present; `11/11` new DB venues have `raw_category='Live music bar'`, `primary_category_code='gcid:live_music_bar'`, empty secondary categories, and `rt_ok=True` (`ftid` ↔ `ChIJ...`). Live Google Maps open-status & DAD exhaustiveness not re-browsed by V1. |
| `A2` | Raw export files exist & sibling repos untouched | **PASS (bounded)** | All `11` venue JSON exports exist under `/Users/apple/Artifacts/google-reviews-cli/` with exact review counts matching reports (`74`, `351`, `131`, `659`, `246`, `357`, `534`, `13`, `693`, `12`, `4,341`). Both `google-reviews-cli` and `google-reviews-scraper-pro` have clean `git status -s`. CLI exit codes/runtime not re-executed by V1. |
| `A3` | Ingest, translation quarantine `0` open, pass-2 dedupe `0/0/0/N`, DB/`summary` match, `1` local commit/business | **PASS** | `4,988` new `raw_reviews` (`430` accepted, `4,558` rejected), `844` new `ingestion_quarantine` rows all `resolved`, `11/11` pass-2 dedupe JSONs report `0/0/0/N` matching clean + DB counts, `89` new scenarios (`208` disjoint links), `15/15` `/summary` match, `11` local commits (`a5401d3..474b4c1`). |
| `A4` | Screenshot artifacts present & sealed (`24` PNGs) | **PASS (presence/seal)** | `24` PNGs present under `/Users/apple/Artifacts/fnb-scenario-api/handoff4/screenshots/` (`2` merged + `22` per-business) and sealed in `manifest.json`. Visual pixel inspection is owned by Checker 3 (`V3`). |
| `C2` | Public repo boundary, zero `git push`, firewall `AGENT_OK`, artifact seal | **PASS** | `git diff a5401d3..HEAD` touches only `16` files under `plans/` (`0` PII emails/phones/API keys/author keys; `bad_ext` hits are prose references to external paths). `origin/main == a5401d3`. `public_firewall.py` = `AGENT_OK`. `335/335` sealed artifact files `OK`. |
| `C3` | Baseline preserved, Alembic `0005`, DB integrity, uncached pytest `0` skipped, processes alive | **PASS** | `51/51` scenarios and `6,490/6,490` `raw_reviews` identical to backup; only `source_category_mappings.id=12` incremented `3752 → 8740` (`+4,988`). `integrity_check = ok`, `foreign_key_check = []`, `66 passed, 0 skipped`. PIDs `82676`, `1329`, `71211`, `83474` alive. |
| `V1` | Checker 1 full audit | **PASS (bounded)** | All checks above executed directly read-only in fresh context. |

---

## Direct Command Evidence

### 1. Reports Directory & Baseline Pin (`12/12 OK`)
```text
$ ls -la plans/reports/handoff4/ && shasum -a 256 -c plans/pin/handoff4-baseline.sha256
# 13 files: 00_discovery_plan.md, 01_..11_*.md, SUMMARY.md
/Users/apple/Products/fnb-scenario-api/plans/acceptance-handoff4.md: OK
/Users/apple/Products/fnb-scenario-api/plans/rubric-scenario-api-live-music-bar.md: OK
/Users/apple/Products/fnb-scenario-api/README.md: OK
/Users/apple/Products/fnb-scenario-api/docs/spec.md: OK
/Users/apple/Products/fnb-scenario-api/scripts/convert_google_reviews_cli.py: OK
/Users/apple/Products/fnb-scenario-api/scripts/build_scenario_candidates.py: OK
/Users/apple/Products/fnb-scenario-api/scripts/refresh_reviews.py: OK
/Users/apple/Products/fnb-scenario-api/scripts/translate_reviews.py: OK
/Users/apple/Products/fnb-scenario-api/scripts/import_gbp_categories.py: OK
/Users/apple/Products/google-reviews-cli/google_reviews_cli.py: OK
/Users/apple/Artifacts/fnb-scenario-api/workshop_coffee_v2.db: OK
/Users/apple/Artifacts/fnb-scenario-api/live_music_bars_v2.db: OK
```

### 2. Backup DB & Live DB Integrity + Baseline Preservation (`?mode=ro`)
```text
$ stat -f "%Sp %z %N" /Users/apple/Artifacts/fnb-scenario-api/fnb_scenarios_combined_backup_pre_handoff4.db
-rw------- 17088512 /Users/apple/Artifacts/fnb-scenario-api/fnb_scenarios_combined_backup_pre_handoff4.db
c37db29699127f50cac7a521b991869959914139ad99317bbcd0289a44ebfd18  .../fnb_scenarios_combined_backup_pre_handoff4.db
915e51f09b4b4ecd9758eba7d9081ee8d34cdb1ae9a1939910f735ccdad2319f  .../fnb_scenarios_combined.db

backup integrity_check: [('ok',)]  |  backup foreign_key_check: []
live   integrity_check: [('ok',)]  |  live   foreign_key_check: []
alembic_version: ['0005_review_enrichment_v2']
quarantine by status: [('resolved', 1646)]

Row-by-row preservation (backup -> live):
  alembic_version:          1 -> 1      missing_or_modified=0  added=0
  categories:               533 -> 533  missing_or_modified=0  added=0
  ingestion_quarantine:     802 -> 1646 missing_or_modified=0  added=844
  raw_reviews:              6490 -> 11478 missing_or_modified=0 added=4988
  scenario_reviews:         136 -> 344  missing_or_modified=0  added=208
  scenarios:                51 -> 140   missing_or_modified=0  added=89
  source_category_mappings: 1115 -> 1115 missing_or_modified=1 (id=12 gcid:live_music_bar review_count: 3752->8740, +4988; updated_at bumped)
```
Note: `businesses` is not a separate table in this schema; businesses are keyed by `business_id` across `raw_reviews` and `scenarios` (`15` distinct `business_id` values: `4` baseline + `11` new).

### 3. `place_id` ↔ `ftid` Round-Trip, `scenario_reviews` & Per-Business DB Totals
- `review_count_used != link count`: `0`
- `is_synthesized` vs `review_count_used`: `[(0, '1', 22), (1, '>=2', 118)]` — `100%` compliant with schema CHECK constraint (`src/fnb_scenario_api/db/models.py:230`).
- Cross-business links: `0` · Non-`accepted` links: `0` · `place_id` mismatches: `0` · Orphan links: `0` · Duplicate links within same scenario: `0` · `raw_reviews` linked to `>1` scenario: `0`.
- Scenarios with unknown `business_id`: `0` · Accepted `raw_reviews` with non-empty `reject_reasons`: `0`.
- New businesses `raw_secondary_categories_json` / `secondary_category_codes_json` non-empty: `0`.
- All `15/15` businesses pass `ftid_to_place_id(ftid) == place_id` AND `place_id_to_ftid(place_id) == ftid`.

| # | Tag | City | Business Name | `place_id` / `business_id` | Round-Trip | Raw / Acc / Rej | New Quar (Res) | Scen (`neg/mix/pos`) | `q_avg` | Aspects / Stages |
|---:|---|---|---|---|---|---:|---:|---|---:|---|
| — | OLD | HCM | The Workshop Coffee | `ChIJdyfroEYvdTER2m7eTz44Bns` | `True` | `2738 / 420 / 2318` | — | `13 (5/4/4)` | — | — |
| — | OLD | HAN | Purple Blues Bar - 07 Hàng Muối | `ChIJQfxtZ9WrNTERSUgUJKiQcH8` | `True` | `366 / 41 / 325` | — | `12 (2/5/5)` | — | — |
| — | OLD | HCM | Acoustic Bar - Ngô Thời Nhiệm | `ChIJjUR5AzAvdTERdF8TduasR3w` | `True` | `1816 / 139 / 1677` | — | `13 (4/5/4)` | — | — |
| — | OLD | DAD | On The Radio Bar | `ChIJkZi7gkcYQjERPd87DaNuhW0` | `True` | `1570 / 138 / 1432` | — | `13 (2/5/6)` | — | — |
| 01 | NEW | HCM | Phòng trà Vừng ơi mở ra | `ChIJrydL4UQvdTERVpLsRU7G2Yo` | `True` | `377 / 44 / 333` | `3 (3)` | `13 (5/4/4)` | `60.38` | `10 / 9` |
| 02 | NEW | HCM | MZ Club - Live Music | `ChIJzfA75jwvdTERNtCH4CU0HIA` | `True` | `298 / 32 / 266` | `40 (40)` | `12 (2/4/6)` | `59.08` | `9 / 10` |
| 03 | NEW | HCM | Bến Thành Music Lounge | `ChIJ86SLou0vdTER8ScdhpwGUDc` | `True` | `200 / 46 / 154` | `2 (2)` | `14 (5/4/5)` | `63.29` | `10 / 10` |
| 04 | NEW | HCM | Blue Monkey Bar Saigon | `ChIJL529z7UndTER2pKWcTPXdRg` | `True` | `57 / 3 / 54` | `2 (2)` | `3 (1/1/1)` | `64.67` | `7 / 7` |
| 05 | NEW | HAN | MIKEY'S ROCK CITY - Philippine Bar & Restaurant Hanoi, Vietnam | `ChIJgbmqORqrNTERlxd9HTk5Acc` | `True` | `196 / 16 / 180` | `5 (5)` | `9 (3/2/4)` | `58.00` | `10 / 7` |
| 06 | NEW | HAN | MIDDLE CAFE - LIVEMUSIC BAR | `ChIJuaPNwrmrNTERtTXlW9WDkRw` | `True` | `195 / 21 / 174` | `17 (17)` | `9 (3/1/5)` | `61.89` | `9 / 10` |
| 07 | NEW | HAN | Angela Hanoi - Dance Show & Live Music Bar | `ChIJMSax9XqrNTERcpcUMwHFfNo` | `True` | `55 / 2 / 53` | `28 (28)` | `2 (1/0/1)` | `55.50` | `6 / 4` |
| 08 | NEW | HAN | Son Ca Music Cafe | `ChIJCfLRX6RTNDERnrITwqSSIx8` | `True` | `1 / 0 / 1` | `0 (0)` | `0 (0/0/0)` | `—` | `0 / 0` |
| 09 | NEW | DAD | The 1920's Lounge | `ChIJp5h-DjMYQjERTMBHOnlub0o` | `True` | `3156 / 224 / 2932` | `626 (626)` | `14 (5/4/5)` | `67.86` | `10 / 10` |
| 10 | NEW | DAD | C Bar | `ChIJh8C0GlYXQjERhjmDp-ik-Uc` | `True` | `446 / 42 / 404` | `121 (121)` | `13 (4/4/5)` | `64.85` | `10 / 10` |
| 11 | NEW | DAD | Phòng trà Lãng Du | `ChIJGe5uEQAZQjERMlkZKL3-XcI` | `True` | `7 / 0 / 7` | `0 (0)` | `0 (0/0/0)` | `—` | `0 / 0` |

Totals for `11` new venues: `4,988` `raw_reviews` (`430` accepted, `4,558` rejected), `844` resolved quarantine rows, `89` scenarios, `208` unique disjoint `scenario_reviews` links.

### 4. Uncached Test Suite
```text
$ uv run pytest -v --cache-clear
66 passed, 1 warning in 3.46s
# Warning: StarletteDeprecationWarning (httpx vs httpx2); 0 skipped.
```

### 5. Pass-2 Dedupe Evidence (`11/11 OK`)
Every file under `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_*_dedupe_pass2.json` reports `new_accepted=0, new_rejected=0, new_quarantined=0, duplicates=N`, matching clean JSON review count and live DB `raw_reviews` count:
`h4_01=377`, `h4_02=298`, `h4_03=200`, `h4_04=57`, `h4_05=196`, `h4_06=195`, `h4_07=55`, `h4_08=1`, `h4_09=3156` (7 batches), `h4_10=446`, `h4_11=7`.

### 6. Live HTTP API `:8765` & Processes
```text
PID 1329  python3 -m http.server 8765      TCP *:8765 (LISTEN)
PID 71211                                  TCP 127.0.0.1:8001 (LISTEN)
PID 82676 fnb-scenario-api                 TCP 127.0.0.1:8765 (LISTEN)
PID 83474                                  TCP 127.0.0.1:8010 (LISTEN)

GET /health                                                     -> 200 {'status': 'ok', 'service': 'fnb-scenario-api', 'version': '0.1.0'}
GET /v1/scenarios?limit=200                                     -> 200 len=140 (DB=140, match=True)
GET /v1/scenarios?category_code=gcid:live_music_bar&limit=200   -> 200 len=127 (DB=127, match=True)
GET /v1/businesses/{id}/summary (all 15 venues)                 -> 200, scenario_count & total_reviews match DB: True (15/15)
```

### 7. Git History, Public Firewall & Sibling Repos
```text
origin/main: a5401d3a5abd09491711589545801ec7526e40fe
HEAD:        474b4c1e317d80243dd478a30062b61dae5b2eb4 (ahead 11, zero push)
Diff files:  16 files (all under plans/: acceptance-handoff4.md, handoff4-baseline.sha256,
             handoff4-worker.marker, 00_discovery_plan.md, 01_..11_*.md, SUMMARY.md)
             0 edits to src/, scripts/, tests/, README.md, docs/spec.md
             0 overlap with 7 untracked Handoff 3 files
Diff scan:   email=0, vn_phone=0, sk_key=0, author_field=0
             (16 bad_ext regex hits & 43 .json hits are strictly markdown prose/hash refs to /Users/apple/Artifacts/)
Firewall:    AGENT_OK: Sạch — không thấy lộ mật khẩu/từ khóa cấm trong fnb-scenario-api
Sibling git: google-reviews-cli (baf0e31) clean; google-reviews-scraper-pro (11bb576) clean
```

### 8. Artifact Seal & Report Hash Verification
```text
/Users/apple/Artifacts/manifest.json (updatedAt=2026-12-31T16:54:44+00:00)
SEAL CHECK (fnb-scenario-api + google-reviews-cli): checked=335, missing_in_manifest=0, hash_mismatch=0, missing_on_disk=0
  (includes 24 PNGs under fnb-scenario-api/handoff4/screenshots/)
Report SHA-256 check across 13 markdown reports: checked=42, mismatches=0, missing_files=0
  (1 non-path-paired line: SUMMARY.md:6 pre-run DB hash 51c6240e...)
```

---

## Out-of-Scope Observations
1. Five unrelated directories matching `zen-tea*` (`Dec 31 23:02..23:08`) exist under `/Users/apple/Artifacts/google-reviews-cli/`; they are untouched and sealed in `manifest.json`.
2. `09_the_1920s_lounge` raw export holds `4,341` reviews vs `4,342` listed in `00_discovery_plan.md` (1-review delta — common for hidden/deleted reviews on Google Maps; not re-checked live).
3. `08_son_ca_music_cafe` (`0` accepted) and `11_phong_tra_lang_du` (`0` accepted) honestly have `0` scenarios rather than lowering `min_score=50`.
4. `DAD` has `3` new venues (`4` total including `On The Radio Bar`) vs target `5`; exhaustiveness claim is documented in `00_discovery_plan.md`.

## What Could NOT Be Verified (Bounded Scope)
- Live Google Maps open status, exact displayed primary category string, and Da Nang exhaustiveness (no browser audit performed by V1).
- Verbatim fact parity of the `89` new scenarios against linked `raw_review_ids` and foreign translation spot-checks (assigned to Checker 2 `V2`).
- PII text scan across clean snapshots / Layer 2 prose, visual pixel inspection of the `24` Swagger UI PNGs, and independent rubric scoring (assigned to Checker 3 `V3`).
- Original byte-level SHA-256 of the pre-run live DB file (`51c6240e...`) prior to SQLite backup creation & appends (row-level identity against backup copy `c37db296...` IS verified 100%).
- Historical `google_reviews_cli.py` exit codes/timings as executed during scraping (only final exported JSONs exist on disk).
