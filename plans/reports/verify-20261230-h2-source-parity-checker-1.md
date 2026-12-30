# Verification Report — Checker 1 (flash): Verbatim Source Parity Audit

- **Run ID:** `fnb-scenario-handoff2-20261230-01`
- **Role:** `VERIFY (Checker 1 — Source Parity)`
- **Acceptance IDs:** `A1`, `C1`, `V1`
- **Target Artifacts:**
  - `/Users/apple/Artifacts/fnb-scenario-api/workshop_coffee_step1_preview.db` (`raw_reviews` table, opened read-only via `mode=ro`)
  - `/Users/apple/Artifacts/fnb-scenario-api/workshop_coffee_reviews_raw.json`
  - `/Users/apple/Artifacts/fnb-scenario-api/workshop_coffee_ingest_report.json`
  - `/Users/apple/Artifacts/fnb-scenario-api/rpc_responses/rpc_00.txt`
- **Exact Mismatch Count:** `0`
- **Verdict:** `PASS (bounded)`

---

## 1. Unverified Items FIRST (Scope Boundaries)

The following items are **NOT** verified by Checker 1 (`V1`) and remain bounded outside this report:

- **Live Google Maps UI vs `workshop_coffee_reviews_raw.json` capture fidelity (`UNKNOWN` here):** Checker 1 did not re-scrape Google Maps live or parse `.har` DOM payloads (`workshop_coffee_capture.har`) to confirm the 20 entries in `workshop_coffee_reviews_raw.json` match the browser DOM at capture time.
- **Idempotency, OpenAPI/schema conformance, pytest, and `public_firewall.py` (`V2`):** Not executed by Checker 1 (assigned to Checker 2).
- **Deep PII/HAR/anti-bot-bypass/seal verification (`V3`):** Not executed by Checker 1 (assigned to Checker 3), though review keys in `workshop_coffee_reviews_raw.json` were observed to contain only `('published_at_raw', 'rating', 'text_original')` and `raw_reviews.review_external_id` was observed to be `None` across all 16 DB rows.

---

## 2. Conclusion & Weakest Link

- **Conclusion (`FACT`):** Across all 16 persisted rows in `workshop_coffee_step1_preview.db` (`raw_reviews`) and all 4 duplicate empty-text source reviews accounted for in `workshop_coffee_ingest_report.json` (`20` total source reviews), there are **0 verbatim parity mismatches** against `workshop_coffee_reviews_raw.json` and `rpc_responses/rpc_00.txt` for `A1`, `C1`, and `V1`.
- **Weakest Link (1 line):** Source parity is anchored to the frozen `workshop_coffee_reviews_raw.json` and `rpc_00.txt` snapshots on disk rather than a live re-fetch, and 4 empty-text reviews with varying ratings (`4` and `5`) collapse onto the first empty-text row's `dedupe_key` because `review_external_id` is `None`.

---

## 3. Acceptance Criteria Table (`A1`, `C1`, `V1`)

| Acceptance ID | Requirement / Constraint | Verification Method (Read-Only) | Observed Result | Status |
| :--- | :--- | :--- | :--- | :--- |
| **A1** | Ingest 20 real newest reviews of The Workshop Coffee (`ChIJdyfroEYvdTER2m7eTz44Bns`, `gcid:cafe`, `HCM`) into `/Users/apple/Artifacts/fnb-scenario-api/workshop_coffee_step1_preview.db`; place metadata matches `rpc_00.txt` & sanitized `business_url` preserves coords + `ftid`. | Read-only SQLite inspection (`?mode=ro`) of `raw_reviews` (16 rows), `ingestion_quarantine` (0), `scenarios` (0), `scenario_reviews` (0) vs `rpc_00.txt` (`place = rpc[6]`) and `workshop_coffee_ingest_report.json`. | 16 DB rows + 4 duplicate empty-text rows = 20 source reviews (`accepted=1, rejected=15, duplicates=4, quarantined=0`); `location='HCM'`, `primary_category_code='gcid:cafe'`; all place metadata fields match `rpc_00.txt` verbatim; `business_url` preserves coords and `ftid` with only tracking/locale query params stripped. | **PASS** |
| **C1** | Zero fabricated or altered `text_original`, `rating`, or `published_at` vs `workshop_coffee_reviews_raw.json`; missing/relative fields remain `null`. | Python character-for-character equality (`==`), UTF-8 SHA-256 prefix check, `.strip()` delta check (`src/fnb_scenario_api/services/ingestion.py:157`), `rating` equality, and `published_at is None` check across all 16 DB rows. | 16/16 exact `text_original` match (`0` `.strip()` diffs), 16/16 exact `rating` match, 16/16 `published_at is None` (no fabricated ISO dates from relative `published_at_raw`), 16/16 `review_external_id is None`. | **PASS** |
| **V1** | 100% verbatim field-by-field parity check between `workshop_coffee_reviews_raw.json` + `rpc_responses/rpc_00.txt` and DB rows in `workshop_coffee_step1_preview.db`. | Automated Python parity script comparing place metadata, `business_url`, all 20 source reviews, all 16 DB rows, and `workshop_coffee_ingest_report.json`. | `0` mismatches (`16/16` DB rows matched verbatim; `4/4` duplicate empty-text rows matched `DUPLICATE_REVIEW` outcomes in `run1`; `16/16` `sample_rows` in ingest report matched DB). | **PASS** |

---

## 4. Place Metadata & URL Parity (`FACT`)

Source `rpc_responses/rpc_00.txt` (XSSI prefix `)]}'` stripped, parsed JSON object `place = rpc_json[6]`) compared against `workshop_coffee_reviews_raw.json` (`place`) and all 16 distinct rows of `raw_reviews` in `workshop_coffee_step1_preview.db`:

| Field | `rpc_00.txt` Source Path & Value | `workshop_coffee_reviews_raw.json` | DB `raw_reviews` (all 16 rows) | Parity |
| :--- | :--- | :--- | :--- | :--- |
| `business_name` | `place[11]` = `'The Workshop Coffee'` | `'The Workshop Coffee'` | `'The Workshop Coffee'` | **EXACT MATCH** |
| `place_id` | `place[78]` = `'ChIJdyfroEYvdTER2m7eTz44Bns'` | `'ChIJdyfroEYvdTER2m7eTz44Bns'` | `'ChIJdyfroEYvdTER2m7eTz44Bns'` | **EXACT MATCH** |
| `business_id` | `place[78]` = `'ChIJdyfroEYvdTER2m7eTz44Bns'` | `'ChIJdyfroEYvdTER2m7eTz44Bns'` | `'ChIJdyfroEYvdTER2m7eTz44Bns'` | **EXACT MATCH** |
| `raw_category` | `place[13][0]` = `'Cafe'` | `'Cafe'` | `'Cafe'` (`primary_category_code = 'gcid:cafe'`) | **EXACT MATCH** |
| `raw_secondary_categories` | `place[13][1:]` = `['Brunch restaurant', 'Coffee shop']` | `['Brunch restaurant', 'Coffee shop']` | `'["Brunch restaurant", "Coffee shop"]'` (`raw_secondary_categories_json`) | **EXACT MATCH** |
| `address` | `place[39]` = `'Tầng 2, 27 Ngô Đức Kế, Sài Gòn, Hồ Chí Minh 700000, Vietnam'` | `'Tầng 2, 27 Ngô Đức Kế, Sài Gòn, Hồ Chí Minh 700000, Vietnam'` | `'Tầng 2, 27 Ngô Đức Kế, Sài Gòn, Hồ Chí Minh 700000, Vietnam'` | **EXACT MATCH** |
| `business_url` | `place[9]` coords `[None, None, 10.7734764, 106.7056037]`; `place[10]` ftid `'0x31752f46a0eb2777:0x7b06383e4fde6eda'` | `business_url_raw`: `https://www.google.com/maps/place/The+Workshop+Coffee/@10.7734764,106.7056037,17z/data=!3m1!4b1!4m6!3m5!1s0x31752f46a0eb2777:0x7b06383e4fde6eda!8m2!3d10.7734764!4d106.7056037!16s%2Fg%2F11b5qslzq8?hl=en-US&entry=ttu&g_ep=EgoyMDI2MTIxNi4wIKXMDSoASAFQAw%3D%3D` | `https://www.google.com/maps/place/The+Workshop+Coffee/@10.7734764,106.7056037,17z/data=!3m1!4b1!4m6!3m5!1s0x31752f46a0eb2777:0x7b06383e4fde6eda!8m2!3d10.7734764!4d106.7056037!16s%2Fg%2F11b5qslzq8` | **EXACT MATCH (sanitized)** |

- **URL Sanitization Note (`FACT`):** `urllib.parse.urlparse` confirms `(scheme, netloc, path)` are identical between `business_url_raw` and DB `business_url`. Coordinates (`@10.7734764,106.7056037` and `!3d10.7734764!4d106.7056037`) and `ftid` (`0x31752f46a0eb2777:0x7b06383e4fde6eda`) are preserved verbatim; only query params `hl=en-US&entry=ttu&g_ep=...` were stripped by `validate_and_sanitize_business_url` (`src/fnb_scenario_api/hard_gates.py:149-185`).

---

## 5. Exact Row-by-Row Parity Table (20 Source Reviews -> 16 DB Rows + 4 Duplicates) (`FACT`)

All 20 entries in `workshop_coffee_reviews_raw.json` (`reviews[0..19]`) were checked against `raw_reviews` in `workshop_coffee_step1_preview.db` (`rowid` 1..16) and `workshop_coffee_ingest_report.json` (`run1.outcomes[0..19]`).

| Src Index | Disposition / DB Row | `raw_review_id` | Filter Status (`score`) | Rating (Src / DB) | `published_at_raw` -> DB `published_at` | `text_original` Len (chars) | UTF-8 SHA-256 (12 hex) | `text_original == DB` | `.strip()` Diff | Parity |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `src[00]` | DB `rowid=1` | `rev_96ca389deef74070` | `rejected` (`0`) | `5` / `5` | `'9 hours ago'` -> `None` | `0` | `e3b0c44298fc` | `True` | `False` | **PASS** |
| `src[01]` | DB `rowid=2` | `rev_4863c34dfa2f4016` | `rejected` (`47`) | `5` / `5` | `'a day ago'` -> `None` | `383` | `ce0e71dab07a` | `True` | `False` | **PASS** |
| `src[02]` | DB `rowid=3` | `rev_a908156517814cc1` | `rejected` (`17`) | `5` / `5` | `'a day ago'` -> `None` | `475` | `eed3bf0fcac6` | `True` | `False` | **PASS** |
| `src[03]` | **Duplicate #2** | `rev_96ca389deef74070` | `duplicate` (`0`) | `4` / (deduped to `src[00]`) | `'2 days ago'` -> not stored | `0` | `e3b0c44298fc` | N/A (empty dup) | `False` | **PASS** |
| `src[04]` | DB `rowid=4` | `rev_73aa9fd5c8c14018` | `rejected` (`0`) | `5` / `5` | `'2 days ago'` -> `None` | `11` | `8766e5e4ae0f` | `True` | `False` | **PASS** |
| `src[05]` | DB `rowid=5` | `rev_079ac27984b042e0` | `rejected` (`0`) | `5` / `5` | `'2 days ago'` -> `None` | `66` | `205146c2a939` | `True` | `False` | **PASS** |
| `src[06]` | DB `rowid=6` | `rev_3a0c11d5827b4164` | `rejected` (`4`) | `5` / `5` | `'3 days ago'` -> `None` | `82` | `7a6fcd9f768f` | `True` | `False` | **PASS** |
| `src[07]` | DB `rowid=7` | `rev_210315ce64944794` | `rejected` (`0`) | `5` / `5` | `'3 days ago'` -> `None` | `7` | `6ff31f4fc5eb` | `True` | `False` | **PASS** |
| `src[08]` | DB `rowid=8` | `rev_50ab290b988a4725` | `rejected` (`5`) | `5` / `5` | `'Edited 4 days ago'` -> `None` | `35` | `1790a748f254` | `True` | `False` | **PASS** |
| `src[09]` | DB `rowid=9` | `rev_3d93adb11fc640fd` | `rejected` (`57`) | `5` / `5` | `'4 days ago'` -> `None` | `173` | `7f6d30058a7d` | `True` | `False` | **PASS** |
| `src[10]` | DB `rowid=10` | `rev_431c87a52fe7486e` | `rejected` (`12`) | `5` / `5` | `'5 days ago'` -> `None` | `30` | `84acfd99c73b` | `True` | `False` | **PASS** |
| `src[11]` | **Duplicate #3** | `rev_96ca389deef74070` | `duplicate` (`0`) | `4` / (deduped to `src[00]`) | `'5 days ago'` -> not stored | `0` | `e3b0c44298fc` | N/A (empty dup) | `False` | **PASS** |
| `src[12]` | DB `rowid=11` | `rev_5c122f878afa4f5a` | `rejected` (`5`) | `1` / `1` | `'6 days ago'` -> `None` | `40` | `98536db8202f` | `True` | `False` | **PASS** |
| `src[13]` | DB `rowid=12` | `rev_623149a3be5947c1` | `rejected` (`0`) | `2` / `2` | `'a week ago'` -> `None` | `327` | `0a72b388d9c7` | `True` | `False` | **PASS** |
| `src[14]` | DB `rowid=13` | `rev_8c9604ef9ad54673` | `rejected` (`16`) | `5` / `5` | `'a week ago'` -> `None` | `140` | `e6b24fd601f5` | `True` | `False` | **PASS** |
| `src[15]` | DB `rowid=14` | `rev_12103a3f37d14607` | `accepted` (`71`) | `3` / `3` | `'a week ago'` -> `None` | `935` | `6ef845409e1a` | `True` | `False` | **PASS** |
| `src[16]` | DB `rowid=15` | `rev_5a47030d212e4f92` | `rejected` (`4`) | `5` / `5` | `'a week ago'` -> `None` | `28` | `60794c4b0a73` | `True` | `False` | **PASS** |
| `src[17]` | DB `rowid=16` | `rev_e0b673bf8f934798` | `rejected` (`38`) | `3` / `3` | `'Edited a week ago'` -> `None` | `320` | `9b320f0d3666` | `True` | `False` | **PASS** |
| `src[18]` | **Duplicate #4** | `rev_96ca389deef74070` | `duplicate` (`0`) | `5` / (deduped to `src[00]`) | `'a week ago'` -> not stored | `0` | `e3b0c44298fc` | N/A (empty dup) | `False` | **PASS** |
| `src[19]` | **Duplicate #5** | `rev_96ca389deef74070` | `duplicate` (`0`) | `4` / (deduped to `src[00]`) | `'2 weeks ago'` -> not stored | `0` | `e3b0c44298fc` | N/A (empty dup) | `False` | **PASS** |

- **Additional Parity Observation (`FACT`):** `workshop_coffee_ingest_report.json` (`sample_rows`, all 16 items) also matched DB `raw_reviews` on `filter_status`, `quality_score`, `language`, `rating`, `published_at`, `text_original`, `detected_aspects`, `detected_journey_stages`, and `reject_reasons` with `0/16` mismatches.

---

## 6. Findings

- **None (`0` mismatches found).**
- **Informational note (`FACT`):** `services/ingestion.py:157` executes `text_original = item.text_original.strip()`, which would trim leading/trailing whitespace if present in a source review. For all 20 reviews in `workshop_coffee_reviews_raw.json`, `text_original == text_original.strip()` (`strip_diff = False`), so `.strip()` produced zero alteration on any DB row.
- **Informational note (`FACT`):** Because `review_external_id` is omitted (`None`) per `note_on_missing_fields` in `workshop_coffee_reviews_raw.json`, all 5 empty-text reviews (`src[00]`, `src[03]`, `src[11]`, `src[18]`, `src[19]`) hash to the same `dedupe_key` (`5e1b1d2aca88297654d3f4996672d73052e5b6539a37552af3c2a2b0339ad367`), resulting in 1 rejected DB row (`rev_96ca389deef74070`, `HG-REV-01`) + 4 `DUPLICATE_REVIEW` outcomes (`16` DB rows total).

---

## 7. Unresolved Questions Last

- None within Checker 1 (`A1`, `C1`, `V1`) scope.

Status: PASS (bounded)
