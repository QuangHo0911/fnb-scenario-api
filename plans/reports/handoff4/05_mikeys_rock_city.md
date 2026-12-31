# Handoff 4 — Business 05: MIKEY'S ROCK CITY - Philippine Bar & Restaurant Hanoi, Vietnam (`HAN`)

- **City / District:** `HAN` · `Tây Hồ`
- **Address (Maps):** `Số 5, ngách 21, đường Nước Phần Lan Kéo Dài, Tây Hồ, Hà Nội 10000, Vietnam`
- **Primary Category (Maps verbatim):** `Live music bar` → `gcid:live_music_bar`
- **Status (Maps):** Open (`Open · Closes 3 AM`)
- **`place_id` / `business_id` (`ChIJ...`):** `ChIJgbmqORqrNTERlxd9HTk5Acc` (protobuf-derived & round-trip verified against Maps `ftid`)
- **`source_place_id` (`ftid`):** `0x3135ab1a39aab981:0xc70139391d7d1797`
- **Clean URL:** `https://www.google.com/maps/place/MIKEY'S+ROCK+CITY+-+Philippine+Bar+%26+Restaurant+Hanoi,+Vietnam/@21.0706876,105.830577,17z/data=!3m1!4b1!4m6!3m5!1s0x3135ab1a39aab981:0xc70139391d7d1797!8m2!3d21.0706876!4d105.830577!16s%2Fg%2F11gvz7_8xl`

## Export → Ingest → Translate → Dedupe

| Metric | Value |
|---|---|
| `google_reviews_cli.py` exit | `0` (`completed`, `46.3s`, `sort=newest`, `mode=hollow`) |
| Exported unique reviews | `357` (`with_attrs=189`, `with_owner=177`) |
| Empty text skipped | `161` |
| Written to clean snapshot (L1) | `196` (`0` forbidden PII keys) |
| Pass 1 ingest (`acc / rej / quar / dup`) | `16 / 175 / 5 / 0` (`min_score=50`, `max_age_days=null`) |
| Local translation (`text_en` pivot + `text_original` check) | `5/5` (`0` acc, `5` rej, `0` err) |
| Open quarantine | `0` |
| Pass 2 dedupe (`new / dup`) | `0 / 196` (`0/0/0/196`) |
| Final L1 `accepted` | `16` (`2★: 3`, `3★: 2`, `5★: 11`) |
| `owner_response` (`L1 / accepted`) | `116 / 11` |

## Scenarios (Layer 2 via Live `POST /v1/scenarios`)

- **Count:** `9` (`3 negative · 2 mixed · 4 positive`)
- **Review links:** `16` unique disjoint links (**`16/16 = 100%` of accepted reviews covered!**)
- **`quality_score`:** avg **`58.00`** (`51–68`)
- **Coverage:** **`10/10` aspects** · **`7/10` journey_stages**
- **Summary cross-check:** `GET /v1/businesses/ChIJgbmqORqrNTERlxd9HTk5Acc/summary` → `scenario_count = 9`, `total_reviews = 196`

| # | Scenario ID | Sentiment | Rating Avg | `q` | Links | Title |
|---:|---|---|---:|---:|---:|---|
| 1 | `scn_59dac99107ae4d4a` | `negative` | `2.0` | `63` | `1` | Bia không lạnh, phục vụ chậm ở quầy và lỗi micro karaoke; quán xin lỗi và cho biết đang khắc phục |
| 2 | `scn_e1c4029f56954033` | `negative` | `2.0` | `53` | `1` | Chờ món trên 1,5 tiếng do thất lạc đơn giữa quầy bar và bếp, khẩu phần nhỏ hơn ghi chú; quán xin lỗi |
| 3 | `scn_08967927fa6c4e45` | `negative` | `2.0` | `51` | `1` | Bầu không khí ngột ngạt khói thuốc dù treo biển cấm hút trong nhà; quán nhận lỗi thiếu nhất quán |
| 4 | `scn_5db7f7b420d94b22` | `mixed` | `3.0` | `54` | `1` | Hai ban nhạc biểu diễn bùng nổ nhưng vé vào 200.000++ và thiếu nhiều món đồ uống, không có bia nội |
| 5 | `scn_7204c5f1b1a445db` | `mixed` | `3.0` | `51` | `1` | Âm nhạc và không khí tốt nhưng món ăn hơi ngấy dầu, phục vụ chậm trong đánh giá cũ 2022 |
| 6 | `scn_00e80ac9962c4274` | `positive` | `5.0` | `68` | `3` | Điểm hẹn ẩm thực Philippines chuẩn vị gợi nhớ quê nhà với đội ngũ người Philippines hiếu khách |
| 7 | `scn_463012c0a1f34d29` | `positive` | `5.0` | `60` | `3` | Không gian rộng có sân khấu live band và karaoke; thực khách Việt khen chicken adobo và thịt xiên nướng |
| 8 | `scn_13a017df41bc4747` | `positive` | `5.0` | `66` | `2` | Đồ ăn ngon và chuẩn bị sẵn thuốc chống muỗi, nhưng karaoke tối ồn và vị trí xa Phố cổ |
| 9 | `scn_ae672e96a3fa450d` | `positive` | `5.0` | `56` | `3` | Linh hoạt nấu món theo yêu cầu riêng, có lựa chọn món chay và hát karaoke trong lúc chờ đồ ăn |

*Note: All reviewer and staff names appearing in raw reviews or owner replies were excluded from Layer 2 scenarios.*

## Builder Draft Rubric (`plans/rubric-scenario-api-live-music-bar.md`)
*(Draft only — independent grading by Checker 3)*

| C1 (`/20`) | C2 (`/15`) | C3 (`/25`) | C4 (`/25`) | C5 (`/15`) | Draft Total |
|---:|---:|---:|---:|---:|---:|
| `15.0` (Bậc 3) | `15.0` (Bậc 4) | `18.75` (Bậc 3) | `12.5` (Bậc 2; `q_avg=58.00 < 65`) | Chờ screenshot A4 | Chờ A4 + V3 |

## External Artifact SHA-256 (outside Git)
- `/Users/apple/Artifacts/google-reviews-cli/mikey-s-rock-city-philippine-bar-restaurant-hanoi-vietnam/mikey-s-rock-city-philippine-bar-restaurant-hanoi-vietnam_31-12-2026_reviews.json`: `156986c186bab74c80437a12214caae8291ca9ee443f4779ee74e45ca34702f5`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_05_mikeys_rock_city_clean.json`: `a2de2a9a71780e8745bc1326ef33170a511d0a24017bc8e5cca031a6cd604fad`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_05_mikeys_rock_city_dedupe_pass2.json`: `6a34fc778cecc0bbcc71d90befff63d50a3e8685eea2e572a0d460d3b78df3bf`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_05_scenarios_v1.json`: `8704e8c3306932e4f2dbc0e9f27e6536a5f271b12b5853df6aa3d3c76b3bf5d5`
