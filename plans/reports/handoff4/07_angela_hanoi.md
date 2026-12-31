# Handoff 4 — Business 07: Angela Hanoi - Dance Show & Live Music Bar (`HAN`)

- **City / District:** `HAN` · `Ngọc Hà`
- **Address (Maps):** `2F, 46 Linh Lang, Ngọc Hà, Hà Nội 100000, Vietnam`
- **Primary Category (Maps verbatim):** `Live music bar` → `gcid:live_music_bar`
- **Status (Maps):** Active (`Closes soon · 12 AM · Opens 7:30 PM Fri`)
- **`place_id` / `business_id` (`ChIJ...`):** `ChIJMSax9XqrNTERcpcUMwHFfNo` (protobuf-derived & round-trip verified against Maps `ftid`)
- **`source_place_id` (`ftid`):** `0x3135ab7af5b12631:0xda7cc50133149772`
- **Clean URL:** `https://www.google.com/maps/place/Angela+Hanoi+-+Dance+Show+%26+Live+Music+Bar/@21.035833,105.8104855,17z/data=!3m1!4b1!4m6!3m5!1s0x3135ab7af5b12631:0xda7cc50133149772!8m2!3d21.035833!4d105.8104855!16s%2Fg%2F11s7p4b5kp`

## Export → Ingest → Translate → Dedupe

| Metric | Value |
|---|---|
| `google_reviews_cli.py` exit | `0` (`completed`, `35.1s`, `sort=newest`, `mode=hollow`) |
| Exported unique reviews | `74` (`with_attrs=62`, `with_owner=0`) |
| Empty text skipped | `19` |
| Written to clean snapshot (L1) | `55` (`0` forbidden PII keys) |
| Pass 1 ingest (`acc / rej / quar / dup`) | `0 / 27 / 28 / 0` (`min_score=50`, `max_age_days=null`) |
| Local translation (`text_en` pivot + `text_original` check) | `28/28` (`2` acc, `26` rej, `0` err; fixed KO first-person inversion in `rev_e38e81b202f04a4b`) |
| Open quarantine | `0` |
| Pass 2 dedupe (`new / dup`) | `0 / 55` (`0/0/0/55`) |
| Final L1 `accepted` | `2` (`1★: 1`, `5★: 1`) |
| `owner_response` (`L1 / accepted`) | `0 / 0` |

## Scenarios (Layer 2 via Live `POST /v1/scenarios`)

- **Count:** **`2`** (`1 negative · 0 mixed · 1 positive` — constrained honestly by `2` accepted reviews at `min_score=50`; threshold not lowered)
- **Review links:** `2` unique disjoint links (`is_synthesized=false`, `2/2 = 100%` of accepted reviews covered)
- **`quality_score`:** avg **`55.50`** (`52–59`)
- **Coverage:** **`6/10` aspects** · **`4/10` journey_stages** (no accepted review mentioned `music_acoustic`)
- **Summary cross-check:** `GET /v1/businesses/ChIJMSax9XqrNTERcpcUMwHFfNo/summary` → `scenario_count = 2`, `total_reviews = 55`

| # | Scenario ID | Sentiment | Rating Avg | `q` | Links | Title |
|---:|---|---|---:|---:|---:|---|
| 1 | `scn_d0e66a30b4c94270` | `negative` | `1.0` | `59` | `1` | Tranh chấp hóa đơn năm 2022: phản ánh thu phí chỗ ngồi không ghi menu và tính sai số ly đồ uống |
| 2 | `scn_43a05f68cc5b49b3` | `positive` | `5.0` | `52` | `1` | Nhân viên nói tiếng Nhật và chu đáo giao trả tận khách sạn áo khoác khách để quên |

*Note: All individual staff names and physical descriptions from raw reviews were excluded. Billing dispute in `scn_d0e66a30b4c94270` is framed explicitly as one customer's 1★ report without owner reply.*

## Builder Draft Rubric (`plans/rubric-scenario-api-live-music-bar.md`)
*(Draft only — independent grading by Checker 3; honest Bậc 1 on C3 due to `n=2 < 5` accepted reviews)*

| C1 (`/20`) | C2 (`/15`) | C3 (`/25`) | C4 (`/25`) | C5 (`/15`) | Draft Total |
|---:|---:|---:|---:|---:|---:|
| `15.0` (Bậc 3) | `15.0` (Bậc 4) | `6.25` (Bậc 1; `n=2 < 5`, no `music_acoustic` in accepted) | `12.5` (Bậc 2; `1` link/scn, `q_avg=55.50`) | Chờ screenshot A4 | Chờ A4 + V3 |

## External Artifact SHA-256 (outside Git)
- `/Users/apple/Artifacts/google-reviews-cli/angela-hanoi-dance-show-live-music-bar/angela-hanoi-dance-show-live-music-bar_31-12-2026_reviews.json`: `1d04b53ab01bd1f88a35b277b4edac091d07a94937ba7009231d5dd109033f06`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_07_angela_hanoi_clean.json`: `87dbb9b3ce5e2feb9cc9793bfdc4b134abc0d0b8579eb06a260858087548f395`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_07_angela_hanoi_dedupe_pass2.json`: `b7f677e637fd4dca6e19194714aee7097c5ecc44a7af00e5662678a1452d2fda`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_07_scenarios_v1.json`: `e55d2d862db30b987e324acdb4b7017d00e576353f8621078b3a4a8d5c0a2c00`
