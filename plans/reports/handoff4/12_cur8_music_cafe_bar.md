# Handoff 4 — Business 12: CUR8 Music Cafe-Bar (`HCM`)

- **City / District:** `HCM` · `Bến Thành` *(added on explicit user approval `"thêm cur8 và push"` using strictly public Google Maps reviews; zero internal client folder data read or referenced)*
- **Address (Maps):** `49 Phó Đức Chính, Bến Thành, Hồ Chí Minh, Vietnam`
- **Primary Category (Maps verbatim):** `Live music bar` → `gcid:live_music_bar`
- **Status (Maps):** Open / active (`Closes soon · 1 AM · Opens 9 AM Sat` at lookup)
- **`place_id` / `business_id` (`ChIJ...`):** `ChIJrS21qYsvdTER88hCmL5TX0k` (protobuf-derived & round-trip verified against Maps `ftid`, same encoder verified `3/3` on Handoff 3 `!19s` pairs)
- **`source_place_id` (`ftid`):** `0x31752f8ba9b52dad:0x495f53be9842c8f3`
- **Clean URL:** `https://www.google.com/maps/place/CUR8+Music+Cafe-Bar/@10.7683146,106.7005169,17z/data=!3m1!4b1!4m6!3m5!1s0x31752f8ba9b52dad:0x495f53be9842c8f3!8m2!3d10.7683146!4d106.7005169!16s%2Fg%2F11zcjf8kcb`

## Export → Ingest → Translate → Dedupe

| Metric | Value |
|---|---|
| `google_reviews_cli.py` exit | `0` (`completed`, `48.5s`, `END TOKEN reached`, `sort=newest`, `mode=hollow`) |
| Exported unique reviews | `206` (`202 × 5★`, `4 × 4★`, `0 × 1–3★`; `with_attrs=180`, `with_owner=206`, `2026-07-16` → `2026-12-30`) |
| Empty text skipped | `53` |
| Written to clean snapshot (L1) | `153` (`152 × 5★`, `1 × 4★`, `0` forbidden PII keys) |
| Pass 1 ingest (`acc / rej / quar / dup`) | `10 / 136 / 7 / 0` (`min_score=50`, `max_age_days=null`) |
| Local translation (`text_en` pivot + `text_original` check) | `7/7` (`1` acc `rev_0dbdbfbfa41748f6` `q=50`, `6` rej, `0` err) |
| Open quarantine | `0` |
| Pass 2 dedupe (`new / dup`) | `0 / 153` (`0/0/0/153`) |
| Final L1 `accepted` | `11` (`11 × 5★`) |
| `owner_response` (`L1 / accepted / scn linking OR / scn describing OR`) | `153 / 11 / 6 / 6` *(zero reviewer/staff/DJ names in Layer 2 scenarios)* |

## Scenarios (Layer 2 via Live `POST /v1/scenarios`)

- **Count:** `6` (`0 negative · 2 mixed · 4 positive` — Maps contains zero `1–3★` reviews and only one `4★` review with text, which did not clear `min_score=50`)
- **Review links:** `11` unique disjoint links (`0` reuse across scenarios)
- **`quality_score`:** avg **`58.83`** (`50–65`)
- **Coverage:** **`8/10` aspects** (`ambience`, `beverage`, `food_quality`, `music_acoustic`, `pricing_value`, `seating_flow`, `service`, `wait_time`) · **`8/10` journey_stages** (`ambience_live`, `arrival_greeting`, `consumption`, `discovery`, `ordering`, `payment`, `post_visit`, `waiting`)
- **Summary cross-check:** `GET /v1/businesses/ChIJrS21qYsvdTER88hCmL5TX0k/summary` → `scenario_count = 6`, `total_reviews = 153`, `avg_rating = 4.993`

| # | Scenario ID | Sentiment | Rating Avg | `q` | Links | Title |
|---:|---|---|---:|---:|---:|---|
| 1 | `scn_1f5c352328b94d58` | `positive` | `5.0` | `54` | `2` | Mô hình 3 tầng tách bạch giữa cà phê ban ngày, bar chill và không gian DJ/Sound Lab buổi tối |
| 2 | `scn_44ce11d6021d471a` | `mixed` | `5.0` | `65` | `1` | Listening bar ấm cúng nhưng còn hạn chế giai đoạn chạy thử: đĩa chưa gọn, khách làm việc laptop |
| 3 | `scn_e4bf54c71ddb402c` | `mixed` | `5.0` | `50` | `1` | Nhạc hay, không khí dễ chịu nhưng giá bia hơi cao |
| 4 | `scn_7408035df60542b0` | `positive` | `5.0` | `64` | `2` | Lựa chọn ban ngày dễ chịu với mocktail chanh dây không cồn và không gian ấm cúng |
| 5 | `scn_b728f579151e4d26` | `positive` | `5.0` | `62` | `2` | Sàn nhảy ấm cúng gần chợ Bến Thành, tự chọn đĩa than và ưu đãi 20:00–22:00 |
| 6 | `scn_185c1aad291e41f4` | `positive` | `5.0` | `58` | `3` | Cocktail ngon, âm nhạc đúng gu và gợi ý ghé muộn để cảm nhận trọn vẹn không khí |

## Rubric Scorecard (`plans/rubric-scenario-api-live-music-bar.md`)
*(Honest data-limited score — `0` `negative` reviews exist on Maps and only `11` accepted reviews cleared `min_score=50`; independent verification in [verify-cur8-independent.md](verify-cur8-independent.md) `PASS (bounded)`, `0 critical · 0 major · 8 minor`)*

| Source | C1 (`/20`) | C2 (`/15`) | C3 (`/25`) | C4 (`/25`) | C5 (`/15`) | Total (`/100`) | Result |
|---|---:|---:|---:|---:|---:|---:|---|
| **Independent (`V`)** | `15.00` (B3) | `15.00` (B4) | `12.50` (B2) | `12.50` (B2) | `11.25` (B3) | **`66.25`** | **FAIL (data-limited)** |
| Builder Draft | `15.00` (B3) | `15.00` (B4) | `12.50` (B2) | `12.50` (B2) | `15.00` (B4) | `70.00` | FAIL (data-limited) |

*(`C5` Δ `-1` level = `-3.75 pts`, zero criteria > 1 level. Layer 1 `clean.json` outside Git retains `2` venue contact phone hits in `owner_response`, automatically redacted to `[REDACTED_PHONE]` in DB `raw_reviews.owner_response_json` and `0` exposure in Layer 2 `scenarios`.)*

## External Artifact SHA-256 (outside Git, sealed in `/Users/apple/Artifacts/manifest.json`)
- `/Users/apple/Artifacts/google-reviews-cli/cur8-music-cafe-bar/cur8-music-cafe-bar_01-01-2027_reviews.json`: `4256cf5dc0e5f948f91d1e33035069f171085249aaf7d65ce374d345d62c85de`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_12_cur8_music_cafe_bar_clean.json`: `a0b4de63fb005a768685d5b0d8b0a76b423c738a441a7035d63ff08dc4bf7245`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_12_cur8_music_cafe_bar_dedupe_pass2.json`: `8ea862518f592d3d3603a98a693516fa2d2f4a9211a3cc26f8ec33dbb78251f0`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_12_scenarios_v1.json`: `0cccdce9795e2c664dfc240e365ab8fdd76a232555a64c4c71902471105e24a9`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_combined_scenarios_export.json`: `dafd1f94c50ef9c3adee91e6016f554c58e780451b35775a136ab95d6020b1b9`
- `/Users/apple/Artifacts/fnb-scenario-api/fnb_scenarios_combined.db`: `f1c5f29eccfd51a2f4bd57e209aae0c9bbc061b464ac57b58611ca731ed9c728`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/screenshots/h4_12_cur8_music_cafe_bar_scenarios_swagger.png`: `18a25b1b6347f3082b1ac2718063d375e50761e1becd68a244c8e331f281e666`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/screenshots/h4_12_cur8_music_cafe_bar_summary_swagger.png`: `ef86d8f60fa0d7f54095f3341495de6b73dd0eed57f565df5f2cae2c1975d693`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/screenshots/h4_all_live_music_bar_scenarios_swagger.png`: `52a9ad98c30e32f38f0adc801765db290599388c20dc42b483095b160d9f1497`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/screenshots/h4_all_scenarios_total_swagger.png`: `87048c9b001eb0fa86f0c303e58d51cdef5544de42835de6be387d72a6ff3989`
