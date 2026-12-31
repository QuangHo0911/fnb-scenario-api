# Handoff 4 — Business 06: MIDDLE CAFE - LIVEMUSIC BAR (`HAN`)

- **City / District:** `HAN` · `Hoàn Kiếm`
- **Address (Maps):** `Mã Mây/55 P. Hàng Buồm, Phố cổ Hà Nội, Hoàn Kiếm, Hà Nội 100000, Vietnam`
- **Primary Category (Maps verbatim):** `Live music bar` → `gcid:live_music_bar`
- **Status (Maps):** Active (`Closes soon · 12 AM · Opens 8 AM Fri`)
- **`place_id` / `business_id` (`ChIJ...`):** `ChIJuaPNwrmrNTERtTXlW9WDkRw` (protobuf-derived & round-trip verified against Maps `ftid`)
- **`source_place_id` (`ftid`):** `0x3135abb9c2cda3b9:0x1c9183d55be535b5`
- **Clean URL:** `https://www.google.com/maps/place/MIDDLE+CAFE+-+LIVEMUSIC+BAR/@21.0350984,105.8535451,17z/data=!3m1!4b1!4m6!3m5!1s0x3135abb9c2cda3b9:0x1c9183d55be535b5!8m2!3d21.0350984!4d105.8535451!16s%2Fg%2F11tmhw2lg4`

## Export → Ingest → Translate → Dedupe

| Metric | Value |
|---|---|
| `google_reviews_cli.py` exit | `0` (`completed`, `52.3s`, `sort=newest`, `mode=hollow`, via `?q=place_id:` URL after `/place/` search-URL heuristic returned `exit=4`) |
| Exported unique reviews | `246` (`with_attrs=203`, `with_owner=130`) |
| Empty text skipped | `51` |
| Written to clean snapshot (L1) | `195` (`0` forbidden PII keys) |
| Pass 1 ingest (`acc / rej / quar / dup`) | `21 / 157 / 17 / 0` (`min_score=50`, `max_age_days=null`) |
| Local translation (`text_en` pivot + `text_original` check) | `17/17` (`0` acc, `17` rej, `0` err; caught KO AM/PM ambiguity & cover-song subject) |
| Open quarantine | `0` |
| Pass 2 dedupe (`new / dup`) | `0 / 195` (`0/0/0/195`) |
| Final L1 `accepted` | `21` (`1★: 3`, `2★: 2`, `3★: 1`, `5★: 15`) |
| `owner_response` (`L1 / accepted`) | `105 / 15` |

## Scenarios (Layer 2 via Live `POST /v1/scenarios`)

- **Count:** `9` (`3 negative · 1 mixed · 5 positive`)
- **Review links:** `21` unique disjoint links (**`21/21 = 100%` of accepted reviews covered!**)
- **`quality_score`:** avg **`61.89`** (`52–84`)
- **Coverage:** **`9/10` aspects** (no accepted review mentions `reservation`) · **`10/10` journey_stages**
- **Summary cross-check:** `GET /v1/businesses/ChIJuaPNwrmrNTERtTXlW9WDkRw/summary` → `scenario_count = 9`, `total_reviews = 195`

| # | Scenario ID | Sentiment | Rating Avg | `q` | Links | Title |
|---:|---|---|---:|---:|---:|---|
| 1 | `scn_c9319dbc1d7b47aa` | `negative` | `1.0` | `64` | `2` | Tranh cãi hóa đơn bia tối 800.000đ và phản hồi hai chiều giữa khách với chủ quán |
| 2 | `scn_3ecd72460d7a499b` | `negative` | `1.0` | `52` | `1` | Bị áp mức chi tiêu tối thiểu khi chỉ gọi nước xem nhạc sống mà không báo trước; chủ quán bác bỏ |
| 3 | `scn_1ff2ad4254084316` | `negative` | `2.0` | `57` | `2` | Bia không lạnh, hết đồ ăn vặt, bàn bi-a hỏng và quy định mức chi 100.000đ nghe nhạc sống |
| 4 | `scn_6d0c3bca0d2d4a26` | `mixed` | `3.0` | `58` | `1` | Ban nhạc sống đầy năng lượng nhưng phục vụ chậm và tính nhầm thêm cocktail 150.000đ trên hóa đơn |
| 5 | `scn_1ab19f81f8ac433f` | `positive` | `5.0` | `84` | `3` | Trải nghiệm đa dạng tại Phố cổ: nhạc sống theo yêu cầu, bia thủ công, cocktail và phòng bi-a |
| 6 | `scn_9a6706ec377b443f` | `positive` | `5.0` | `63` | `3` | Khách quốc tế quay lại nhiều đêm nhờ nhân viên giỏi tiếng Anh, bia thủ công và không khí giao lưu âm nhạc |
| 7 | `scn_4a646ad1b8dc469c` | `positive` | `5.0` | `64` | `3` | Đêm nhạc jazz, blues, swing với màn solo piano ấn tượng và acoustic bia thủ công gần khu Tạ Hiện |
| 8 | `scn_a3d339e16dd14209` | `positive` | `5.0` | `63` | `4` | Ban ngày yên tĩnh có Wi-Fi làm việc và uống cà phê, ban đêm lên nhạc kèm cocktail espresso martini |
| 9 | `scn_92b7254793e7417e` | `positive` | `5.0` | `52` | `2` | Đồ ăn Việt giá mềm được khách quay lại 3 lần/5 ngày cùng cà phê đá caramel và bia thủ công |

*Note: All individual staff and reviewer names appearing in raw reviews were excluded from Layer 2 scenarios.*

## Builder Draft Rubric (`plans/rubric-scenario-api-live-music-bar.md`)
*(Draft only — independent grading by Checker 3)*

| C1 (`/20`) | C2 (`/15`) | C3 (`/25`) | C4 (`/25`) | C5 (`/15`) | Draft Total |
|---:|---:|---:|---:|---:|---:|
| `15.0` (Bậc 3) | `15.0` (Bậc 4) | `18.75` (Bậc 3) | `12.5` (Bậc 2; `q_avg=61.89 < 65`) | Chờ screenshot A4 | Chờ A4 + V3 |

## External Artifact SHA-256 (outside Git)
- `/Users/apple/Artifacts/google-reviews-cli/middle-cafe-livemusic-bar/middle-cafe-livemusic-bar_31-12-2026_reviews.json`: `631bb6c8a9c4ed8912b69b45965860add617b5775dc81cc21c1560a0afa466d4`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_06_middle_cafe_clean.json`: `d4be03500d3ea2d9e72d2ace2150adabfb746ae3d8f03feee5f23060b114f`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_06_middle_cafe_dedupe_pass2.json`: `5f5cac7095b6b9114c98ab513c3118d13be47e61830f6e2f9a7f2c285d8796de`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_06_scenarios_v1.json`: `da4e4c50e4b53e4e1aceb993f2d735675492e34dc56392e36166415d650cb51b`
