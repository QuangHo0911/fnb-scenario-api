# Handoff 4 — Business 08: Son Ca Music Cafe (`HAN`)

- **City / District:** `HAN` · `Dương Nội`
- **Address (Maps):** `L15-05, Khu A, Đô thi Nam Cường, Dương Nội, Hà Nội, Vietnam`
- **Primary Category (Maps verbatim):** `Live music bar` → `gcid:live_music_bar`
- **Status (Maps):** Active (`Closed · Opens 7:30 AM Fri`)
- **`place_id` / `business_id` (`ChIJ...`):** `ChIJCfLRX6RTNDERnrITwqSSIx8` (protobuf-derived & round-trip verified against Maps `ftid`)
- **`source_place_id` (`ftid`):** `0x313453a45fd1f209:0x1f2392a4c213b29e`
- **Clean URL:** `https://www.google.com/maps/place/Son+Ca+Music+Cafe/@20.9751359,105.7572166,17z/data=!3m1!4b1!4m6!3m5!1s0x313453a45fd1f209:0x1f2392a4c213b29e!8m2!3d20.9751359!4d105.7572166!16s%2Fg%2F11h7kv1v4w`

## Export → Ingest → Translate → Dedupe

| Metric | Value |
|---|---|
| `google_reviews_cli.py` exit | `0` (`completed`, `37.4s`, `sort=newest`, `mode=hollow`, via `?q=place_id:` URL) |
| Exported unique reviews | `12` (`with_attrs=1`, `with_owner=0`) |
| Empty text skipped | `11` |
| Written to clean snapshot (L1) | `1` (`0` forbidden PII keys; text = `"Đồ uống ngon"`, `3★`, `2020-05-28`) |
| Pass 1 ingest (`acc / rej / quar / dup`) | `0 / 1 / 0 / 0` (`min_score=50`, `max_age_days=null`) |
| Local translation | `0` needed (`vi`) |
| Open quarantine | `0` |
| Pass 2 dedupe (`new / dup`) | `0 / 1` (`0/0/0/1`) |
| Final L1 `accepted` | **`0`** (all 11 other ratings had empty text; 1 text review failed `HG-REV-02` / `min_score=50`) |
| `owner_response` (`L1 / accepted`) | `0 / 0` |

## Scenarios (Layer 2)

- **Count:** **`0`** — **strictly zero scenarios authored** because `0` Layer 1 reviews passed `min_score=50` (`HG-SCN-01..04` forbids linking rejected reviews; threshold was NOT lowered and nothing was fabricated).
- **Summary cross-check:** `GET /v1/businesses/ChIJCfLRX6RTNDERnrITwqSSIx8/summary` → `scenario_count = 0`, `total_reviews = 1`.

## Builder Draft Rubric (`plans/rubric-scenario-api-live-music-bar.md`)
*(Draft only — independent grading by Checker 3)*

| C1 (`/20`) | C2 (`/15`) | C3 (`/25`) | C4 (`/25`) | C5 (`/15`) | Draft Total |
|---:|---:|---:|---:|---:|---:|
| `15.0` (Bậc 3) | `15.0` (Bậc 4) | `6.25` (Bậc 1; `0` accepted → `0` scenarios) | `6.25` (Bậc 1; no Layer 2 text) | Chờ screenshot A4 | Chờ A4 + V3 (`FAIL` — data-limited venue) |

## External Artifact SHA-256 (outside Git)
- `/Users/apple/Artifacts/google-reviews-cli/son-ca-music-cafe/son-ca-music-cafe_31-12-2026_reviews.json`: `198b8c121cfd19471b07461178949610d93430c63b1ae57bb43ee9f7f0c95a61`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_08_son_ca_clean.json`: `55bc1335124f8ecb998f015d35f5acea6c80ee51ec898e25377fff0eb23208bc`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_08_son_ca_dedupe_pass2.json`: `13a2bfca4569faed73a1d2266f76aaf07c7ffd42822dd8bda2a99de3a5ac5bb4`
