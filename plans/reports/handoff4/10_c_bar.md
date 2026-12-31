# Handoff 4 — Business 10: C Bar (`DAD`)

- **City / District:** `DAD` · `Ngũ Hành Sơn`
- **Address (Maps):** `100 Lê Quang Đạo, Ngũ Hành Sơn, Đà Nẵng 550000, Vietnam`
- **Primary Category (Maps verbatim):** `Live music bar` → `gcid:live_music_bar`
- **Status (Maps):** Active (`Closes soon · 12 AM · Opens 4 PM Fri`)
- **`place_id` / `business_id` (`ChIJ...`):** `ChIJh8C0GlYXQjERhjmDp-ik-Uc` (protobuf-derived & round-trip verified against Maps `ftid`)
- **`source_place_id` (`ftid`):** `0x314217561ab4c087:0x47f9a4e8a7833986`
- **Clean URL:** `https://www.google.com/maps/place/C+Bar/@16.0485975,108.2459237,17z/data=!3m1!4b1!4m6!3m5!1s0x314217561ab4c087:0x47f9a4e8a7833986!8m2!3d16.0485975!4d108.2459237!16s%2Fg%2F11s852l5qh`

## Export → Ingest → Translate → Dedupe

| Metric | Value |
|---|---|
| `google_reviews_cli.py` exit | `0` (`completed`, `74.0s`, `sort=newest`, `mode=hollow`, via `?q=place_id:` URL) |
| Exported unique reviews | `659` (`with_attrs=537`, `with_owner=0`) |
| Empty text skipped | `213` |
| Written to clean snapshot (L1) | `446` (`0` forbidden PII keys) |
| Pass 1 ingest (`acc / rej / quar / dup`) | `28 / 297 / 121 / 0` (`min_score=50`, `max_age_days=null`) |
| Local translation (`text_en` pivot + `text_original` check) | `121/121` via 2 reused `flash` workers (`14` acc, `107` rej, `0` err; caught KO negation inversion in `rev_82cfa70b7db94874`, `Mike Beach→Mỹ Khê`, `Live Itda` hallucination, `Chilly→chill`, cable car, etc.) |
| Open quarantine | `0` |
| Pass 2 dedupe (`new / dup`) | `0 / 446` (`0/0/0/446`) |
| Final L1 `accepted` | `42` (`1★: 3`, `2★: 2`, `3★: 4`, `4★: 3`, `5★: 30`) |
| `owner_response` (`L1 / accepted`) | `0 / 0` |

## Scenarios (Layer 2 via Live `POST /v1/scenarios`)

- **Count:** **`13`** (`4 negative · 4 mixed · 5 positive`)
- **Review links:** **`27`** unique disjoint links (`0` reuse across scenarios)
- **`quality_score`:** avg **`64.85`** (`50–87`)
- **Coverage:** **`10/10` aspects** · **`10/10` journey_stages**
- **Summary cross-check:** `GET /v1/businesses/ChIJh8C0GlYXQjERhjmDp-ik-Uc/summary` → `scenario_count = 13`, `total_reviews = 446`

| # | Scenario ID | Sentiment | Rating Avg | `q` | Links | Title |
|---:|---|---|---:|---:|---:|---|
| 1 | `scn_40921b8474794040` | `negative` | `1.5` | `56` | `2` | Cocktail bị chê nhạt như pha nước và giá đồ uống có cồn cao gấp đôi mặt bằng |
| 2 | `scn_8d6ea63d6ae54110` | `negative` | `1.0` | `57` | `1` | Khách đi vệ sinh quay lại bị mất chỗ đã xếp để nhường bàn cho nhóm đông |
| 3 | `scn_2ebcea39246b4c54` | `negative` | `1.0` | `52` | `1` | Tối thứ Sáu thiếu nhạc công biểu diễn, mang nhầm cocktail và đồ hải sản dai cháy |
| 4 | `scn_59639179b3014b14` | `negative` | `2.0` | `50` | `1` | Không gian lounge và DJ châu Âu dễ chịu nhưng đồ ăn nhiều dầu và thiếu thực đơn bữa chính |
| 5 | `scn_59b88eea3fb746f1` | `mixed` | `3.0` | `62` | `2` | Nhạc sống hay nhưng phục vụ thiếu tinh tế: lúc thúc gọi món sớm, lúc lơ là phải ra quầy tính tiền |
| 6 | `scn_1315b937c1d0458e` | `mixed` | `3.0` | `61` | `2` | Nhạc sống dễ chịu nhưng xiên gà khô dai, món cá chiên còn xương và phụ thu thẻ Euro 10% |
| 7 | `scn_0ab3028020fd49e7` | `mixed` | `4.0` | `87` | `1` | Đồ uống, nhạc 21h–23h, đậu phộng miễn phí và thanh toán thẻ không phụ phí tốt nhưng đồ ăn rất tệ |
| 8 | `scn_a914670267044bb8` | `mixed` | `4.0` | `66` | `2` | Nhạc sống 21h–23h nhận bài theo yêu cầu, giao lưu tiếng Anh tốt nhưng âm khu gần sân khấu ồn và khó đậu xe |
| 9 | `scn_df1ce8981c974752` | `positive` | `5.0` | `78` | `3` | Cải thiện rõ rệt bia lạnh và phục vụ, nhạc sống 21h–23h30 với lối vào riêng và khu ngồi dễ trò chuyện |
| 10 | `scn_7f9f7bc8795c48e1` | `positive` | `5.0` | `68` | `3` | Mỗi tối một ban nhạc và dòng nhạc riêng khiến khách du lịch quay lại hàng ngày lẫn dịp kỷ niệm cưới |
| 11 | `scn_7cfe30b99e414c6a` | `positive` | `5.0` | `72` | `3` | Cocktail pha chỉn chu (như Love is Blue), bia tươi Huda và phục vụ tận tình xứng đáng mức giá |
| 12 | `scn_1bf33f9c3ee24d42` | `positive` | `5.0` | `69` | `3` | Không gian lounge ánh đèn dịu ở khu An Thượng với piano, rock sống và nhiều loại rượu mạnh |
| 13 | `scn_4071984c1a444111` | `positive` | `5.0` | `65` | `3` | Điều hòa mát, sofa thoải mái, nhạc đa dạng từ blues tới reggae và đồ ăn ngon được khen |

## Builder Draft Rubric (`plans/rubric-scenario-api-live-music-bar.md`)
*(Draft only — independent grading by Checker 3)*

| C1 (`/20`) | C2 (`/15`) | C3 (`/25`) | C4 (`/25`) | C5 (`/15`) | Draft Total |
|---:|---:|---:|---:|---:|---:|
| `20.0` (Bậc 4) | `15.0` (Bậc 4) | `25.0` (Bậc 4) | `12.5` (Bậc 2; `q_avg=64.85`, 0.15 below 65) | Chờ screenshot A4 | Chờ A4 + V3 |

## External Artifact SHA-256 (outside Git)
- `/Users/apple/Artifacts/google-reviews-cli/c-bar/c-bar_31-12-2026_reviews.json`: `b1bc12b84435c6c169d358717dfcef002103ea3a6e507879c08a53edf8cdc499`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_10_c_bar_clean.json`: `93f039fb42ae492a0d922ca4c0fca35acc23b0b4814ed9de79a00f5b4abf2e37`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_10_c_bar_dedupe_pass2.json`: `bc69cb39ca21d616a2bb33358bdca95862cf9759a11c364c0741ad9b4d7a1b58`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_10_scenarios_v1.json`: `0469baeb3be6404e8bf5e055ea85cc66833d0d10e5b83bf2712b510fd768f4bd`
