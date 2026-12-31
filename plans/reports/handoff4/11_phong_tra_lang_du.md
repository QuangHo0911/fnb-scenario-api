# Handoff 4 — Business 11: Phòng trà Lãng Du (`DAD`)

- **City / District:** `DAD` · `Thanh Khê`
- **Address (Maps):** `388/11 Trần Cao Vân, Thanh Khê, Đà Nẵng 550000, Vietnam`
- **Primary Category (Maps verbatim):** `Live music bar` → `gcid:live_music_bar`
- **Status (Maps):** Active (`Closed · Opens 8:15 PM Fri`)
- **`place_id` / `business_id` (`ChIJ...`):** `ChIJGe5uEQAZQjERMlkZKL3-XcI` (protobuf-derived & round-trip verified against Maps `ftid`)
- **`source_place_id` (`ftid`):** `0x31421900116eee19:0xc25dfebd28195932`
- **Clean URL:** `https://www.google.com/maps/place/Ph%C3%B2ng+tr%C3%A0+L%C3%A3ng+Du/@16.0716682,108.1996042,17z/data=!3m1!4b1!4m6!3m5!1s0x31421900116eee19:0xc25dfebd28195932!8m2!3d16.0716682!4d108.1996042!16s%2Fg%2F11vpqtgfzd`

## Export → Ingest → Translate → Dedupe

| Metric | Value |
|---|---|
| `google_reviews_cli.py` exit | `0` (`completed`, `37.1s`, `sort=newest`, `mode=hollow`, via `?q=place_id:` URL) |
| Exported unique reviews | `13` (`with_attrs=9`, `with_owner=0`) |
| Empty text skipped | `6` |
| Written to clean snapshot (L1) | `7` (`0` forbidden PII keys; all short `5★` Vietnamese reviews) |
| Pass 1 ingest (`acc / rej / quar / dup`) | `0 / 7 / 0 / 0` (`min_score=50`, `max_age_days=null`) |
| Local translation | `0` needed (`6 vi`, `1 other` rejected on length) |
| Open quarantine | `0` |
| Pass 2 dedupe (`new / dup`) | `0 / 7` (`0/0/0/7`) |
| Final L1 `accepted` | **`0`** (all 7 text reviews too short for `HG-REV-02` / `min_score=50`) |
| `owner_response` (`L1 / accepted`) | `0 / 0` |

## Scenarios (Layer 2)

- **Count:** **`0`** — **strictly zero scenarios authored** because `0` Layer 1 reviews passed `min_score=50` (`HG-SCN-01..04` forbids linking rejected reviews; threshold was NOT lowered and nothing was fabricated).
- **Summary cross-check:** `GET /v1/businesses/ChIJGe5uEQAZQjERMlkZKL3-XcI/summary` → `scenario_count = 0`, `total_reviews = 7`.

## Builder Draft Rubric (`plans/rubric-scenario-api-live-music-bar.md`)
*(Draft only — independent grading by Checker 3)*

| C1 (`/20`) | C2 (`/15`) | C3 (`/25`) | C4 (`/25`) | C5 (`/15`) | Draft Total |
|---:|---:|---:|---:|---:|---:|
| `15.0` (Bậc 3) | `15.0` (Bậc 4) | `6.25` (Bậc 1; `0` accepted → `0` scenarios) | `6.25` (Bậc 1; no Layer 2 text) | Chờ screenshot A4 | Chờ A4 + V3 (`FAIL` — data-limited venue) |

## External Artifact SHA-256 (outside Git)
- `/Users/apple/Artifacts/google-reviews-cli/phong-tra-lang-du/phong-tra-lang-du_31-12-2026_reviews.json`: `a8e1e9b3ffcac17beee849b309436af6318675ac5587f92795db1a1ba3cb003b`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_11_phong_tra_lang_du_clean.json`: `1693e7597e3706b3cf1c894241a1d640c6d3f8a0f1322808cbe6eb02b9e9c0d6`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_11_phong_tra_lang_du_dedupe_pass2.json`: `a16b3c850fff64957d2534a87ff86be34edc5cd4612baf163c83e9aa8212f08d`
