# Handoff 4 — Business 09: The 1920's Lounge (`DAD`)

- **City / District:** `DAD` · `Hải Châu`
- **Address (Maps):** `53 Trần Quốc Toản, Hải Châu, Đà Nẵng 550000, Vietnam`
- **Primary Category (Maps verbatim):** `Live music bar` → `gcid:live_music_bar`
- **Status (Maps):** Open (`Open · Closes 1:30 AM`)
- **`place_id` / `business_id` (`ChIJ...`):** `ChIJp5h-DjMYQjERTMBHOnlub0o` (protobuf-derived & round-trip verified against Maps `ftid`)
- **`source_place_id` (`ftid`):** `0x314218330e7e98a7:0x4a6f6e793a47c04c`
- **Clean URL:** `https://www.google.com/maps/place/The+1920's+Lounge/@16.0661971,108.2219325,17z/data=!3m1!4b1!4m6!3m5!1s0x314218330e7e98a7:0x4a6f6e793a47c04c!8m2!3d16.0661971!4d108.2219325!16s%2Fg%2F11hbkdn8y4`

## Export → Ingest → Translate → Dedupe

| Metric | Value |
|---|---|
| `google_reviews_cli.py` exit | `0` (`completed`, `1565.9s`, `sort=newest`, `mode=hollow`, via `?q=place_id:` URL) |
| Exported unique reviews | `4,341` / `4,342` (`99.98%`, `END TOKEN reached`, `with_attrs=3,231`, `with_owner=1,427`) |
| Empty text skipped | `1,185` |
| Written to clean snapshot (L1) | `3,156` (`0` forbidden PII keys, `7` batches `<= 500`) |
| Pass 1 ingest (`acc / rej / quar / dup`) | `156 / 2,374 / 626 / 0` (`min_score=50`, `max_age_days=null`) |
| Local translation (`text_en` pivot + `text_original` check) | `626/626` via 6 parallel `flash` workers (`68` acc, `558` rej, `0` err; caught KRW/VND corruptions, `안시원한` inversion, `디낭`/`다닝` typos, `다리→자리`, song titles, etc.) |
| Open quarantine | `0` |
| Pass 2 dedupe (`new / dup`) | `0 / 3,156` (`0/0/0/3,156` across 7 batches) |
| Final L1 `accepted` | `224` (`1★: 8`, `2★: 5`, `3★: 13`, `4★: 23`, `5★: 175`) |
| `owner_response` (`L1 / accepted`) | `1,170 / 86` |

## Scenarios (Layer 2 via Live `POST /v1/scenarios`)

- **Count:** **`14`** (`5 negative · 4 mixed · 5 positive`)
- **Review links:** **`38`** unique disjoint links (`0` reuse across scenarios)
- **`quality_score`:** avg **`67.86`** (`52–82` — exceeds Workshop's `>= 65` Bậc 3 bar!)
- **Coverage:** **`10/10` aspects** · **`10/10` journey_stages**
- **Summary cross-check:** `GET /v1/businesses/ChIJp5h-DjMYQjERTMBHOnlub0o/summary` → `scenario_count = 14`, `total_reviews = 3,156`

| # | Scenario ID | Sentiment | Rating Avg | `q` | Links | Title |
|---:|---|---|---:|---:|---:|---|
| 1 | `scn_5e7f907de9b448bb` | `negative` | `1.0` | `57` | `3` | Côn trùng (gián) rơi từ trần hoặc bò gần bàn và phản ứng thiếu chu đáo khi khách báo |
| 2 | `scn_4f83233aa11844fd` | `negative` | `1.5` | `58` | `2` | Chờ shisha 40–60 phút vào tối đông hoặc tới khi ban nhạc đã nghỉ hát |
| 3 | `scn_63388b9efa8e40d0` | `negative` | `1.0` | `52` | `2` | Chờ đồ ăn và đồ uống 50–60 phút, xin nước lọc đợi 20 phút chưa được phục vụ |
| 4 | `scn_f7f1d4e4bfe24a8c` | `negative` | `2.0` | `74` | `2` | Hết nguyên liệu cocktail đặc trưng, không linh hoạt đổi rượu và cứng nhắc xếp chỗ dù quán vắng |
| 5 | `scn_490f47119cae4953` | `negative` | `1.5` | `53` | `2` | Thiếu tinh tế khi đón khách đêm mở lại và nhầm lẫn đã thanh toán trước mặt bàn khác |
| 6 | `scn_7e89faf23e4c42d4` | `mixed` | `3.33` | `75` | `3` | Không gian đẹp nhưng xếp bàn cứng nhắc, ghế gần cửa ồn như chợ và khách bị nhắc nhường ghế |
| 7 | `scn_cf7a9fd327dd4964` | `mixed` | `3.33` | `69` | `3` | Nhạc sống jazz chất lượng cao nhưng hết món đồ uống, đồ ăn lên chậm và phục vụ chưa sát sao |
| 8 | `scn_b179262efc694491` | `mixed` | `3.33` | `60` | `3` | Nhạc sống cuốn hút nhưng cho hút thuốc trong nhà nồng mùi, thu phí nước lọc 60.000đ và đôi khi diễn trễ |
| 9 | `scn_1ee74a7c7a4e4f7f` | `mixed` | `3.33` | `67` | `3` | Sạch đẹp, mức vào nghe 2 giờ nhạc (21h–23h) rõ 210–250k nhưng cocktail và phô mai ăn kèm còn hạn chế |
| 10 | `scn_e8f9c6be59254944` | `positive` | `5.0` | `82` | `3` | Đậm chất cổ điển thập niên 1920 với ánh đèn dịu, nhạc sống giàu cảm xúc và cocktail signature chuẩn vị |
| 11 | `scn_bf5c78079ea84b6e` | `positive` | `4.67` | `71` | `3` | Lý tưởng cho kỷ niệm cặp đôi và nhóm 6 người; khuyên đặt bàn trước để giữ chỗ đẹp xem nhạc (21h–23h30) |
| 12 | `scn_3325eb15690e487c` | `positive` | `5.0` | `76` | `3` | Nhà vệ sinh sạch đẹp đủ tiện ích (dây buộc tóc, gương lớn), đậu xe miễn phí và tối giữa tuần yên tĩnh |
| 13 | `scn_0a71e5b3d45940f0` | `positive` | `5.0` | `79` | `3` | Ban nhạc jazz khuấy động khách đứng dậy nhảy cùng cocktail 'Sweet as her' được khuyên thử |
| 14 | `scn_24cbe5823dc244e2` | `positive` | `5.0` | `77` | `3` | Chào đón niềm nở từ cửa, danh mục rượu vang đỏ phong phú và nhạc sống cân bằng để trò chuyện |

*Note: All reviewer names, staff names, and physical clothing descriptions were excluded from Layer 2 scenarios.*

## Builder Draft Rubric (`plans/rubric-scenario-api-live-music-bar.md`)
*(Draft only — independent grading by Checker 3)*

| C1 (`/20`) | C2 (`/15`) | C3 (`/25`) | C4 (`/25`) | C5 (`/15`) | Draft Total |
|---:|---:|---:|---:|---:|---:|
| `20.0` (Bậc 4) | `15.0` (Bậc 4) | `25.0` (Bậc 4) | `18.75` (Bậc 3; `q_avg=67.86 >= 65`) | Chờ screenshot A4 | Chờ A4 + V3 |

## External Artifact SHA-256 (outside Git)
- `/Users/apple/Artifacts/google-reviews-cli/the-1920-s-lounge/the-1920-s-lounge_31-12-2026_reviews.json`: `c3543ecf8d7f60439f88e62f3b12f6292cf1be35f9d25a7b7c69fdbe4823a441`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_09_the_1920s_lounge_clean.json`: `4c2e7d1bfc437b78e82d15dc0f52c9e8082f551c001f0038c6cce53d9b5d9992`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_09_the_1920s_lounge_dedupe_pass2.json`: `329faf428f8ae78b169e8edc5d3ca4cf7f5e08fc91f2e221b868107d856b4dd1`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_09_scenarios_v1.json`: `ef79a5a3e4b3b1d847c4edf2f859dfeb01614f1c866bab7aa0c5817b5e86bb9d`
