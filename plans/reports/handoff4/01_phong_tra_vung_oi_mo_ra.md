# Handoff 4 — Business 01: Phòng trà Vừng ơi mở ra (`HCM`)

- **City / District:** `HCM` · `Xuân Hòa`
- **Address (Maps):** `61 Trần Quốc Thảo, Xuân Hòa, Hồ Chí Minh, Vietnam`
- **Primary Category (Maps verbatim):** `Live music bar` → `gcid:live_music_bar`
- **Status (Maps):** Active (open schedule; `Closed · Opens 8:30 AM Fri` at time of late-evening check)
- **`place_id` / `business_id` (`ChIJ...`):** `ChIJrydL4UQvdTERVpLsRU7G2Yo` (protobuf-derived & round-trip verified against Maps `ftid`)
- **`source_place_id` (`ftid`):** `0x31752f44e14b27af:0x8ad9c64e45ec9256`
- **Clean URL:** `https://www.google.com/maps/place/Ph%C3%B2ng+tr%C3%A0+V%E1%BB%ABng+%C6%A1i+m%E1%BB%9F+ra/@10.780558,106.6887174,17z/data=!3m1!4b1!4m6!3m5!1s0x31752f44e14b27af:0x8ad9c64e45ec9256!8m2!3d10.780558!4d106.6887174!16s%2Fg%2F11j2p42sy1`

## Export → Ingest → Translate → Dedupe

| Metric | Value |
|---|---|
| `google_reviews_cli.py` exit | `0` (`completed`, `68.1s`, `sort=newest`, `mode=hollow`) |
| Exported unique reviews | `693` (`with_attrs=167`, `with_owner=3`) |
| Empty text skipped | `316` |
| Written to clean snapshot (L1) | `377` (`0` forbidden PII keys) |
| Pass 1 ingest (`acc / rej / quar / dup`) | `44 / 330 / 3 / 0` (`min_score=50`, `max_age_days=null`) |
| Local translation (`text_en` pivot + `text_original` check) | `3/3` (`0` acc, `3` rej, `0` err; caught KO typo `라이브얀주` → live music) |
| Open quarantine | `0` |
| Pass 2 dedupe (`new / dup`) | `0 / 377` (`0/0/0/377`) |
| Final L1 `accepted` | `44` (`1★: 5`, `2★: 3`, `3★: 6`, `4★: 14`, `5★: 16`) |
| `owner_response` (`L1 / accepted / linked scn`) | `3 / 1 / 1` |

## Scenarios (Layer 2 via Live `POST /v1/scenarios`)

- **Count:** `13` (`5 negative · 4 mixed · 4 positive`)
- **Review links:** `31` unique disjoint links (zero reuse across scenarios)
- **`quality_score`:** avg **`60.38`** (`54–69`)
- **Coverage:** **`10/10` aspects** · **`9/10` journey_stages** (excl. unused 10th enum)
- **Summary cross-check:** `GET /v1/businesses/ChIJrydL4UQvdTERVpLsRU7G2Yo/summary` → `scenario_count = 13`, `total_reviews = 377`

| # | Scenario ID | Sentiment | Rating Avg | `q` | Links | Title |
|---:|---|---|---:|---:|---:|---|
| 1 | `scn_6c487cf349314226` | `negative` | `1.0` | `58` | `2` | Sắp xếp ghế san sát và loa bố trí gây ồ, echo nặng dù đặt hạng ghế Super VIP |
| 2 | `scn_6f791405c60a4f3e` | `negative` | `1.0` | `56` | `2` | Đồ uống, đồ ăn nhẹ và lối vào bị chê kém chất lượng, chi phí phụ thu cộng thêm cao |
| 3 | `scn_4c6dc11197324a6e` | `negative` | `2.0` | `67` | `1` | Nhân viên check-in cứng nhắc khi khách cọc đến trước; quán phản hồi xin lỗi và kiểm điểm |
| 4 | `scn_5a6e76d8fa744cc6` | `negative` | `2.0` | `60` | `2` | Trải nghiệm âm nhạc tụt cảm xúc vì dàn nhạc quá lớn, lệch chủ đề và lúc chờ trước giờ diễn |
| 5 | `scn_fdc4d982577b448c` | `negative` | `1.0` | `56` | `1` | Âm thanh và nhân viên được khen nhưng ekip quay phim va chạm vào đầu khách thiếu tôn trọng |
| 6 | `scn_b65e2aa916564c43` | `mixed` | `3.0` | `60` | `3` | Phụ thu 120.000đ được xem là hợp lý nhưng giá nước/bánh cao và dàn nhạc đôi lúc lấn giọng hát |
| 7 | `scn_41d86f432644405d` | `mixed` | `3.0` | `58` | `2` | Ban nhạc chơi tốt nhưng bài hát lệch tên chủ đề và từng xảy ra chờ xếp lại bàn đặt dịp lễ |
| 8 | `scn_38e758c432c746f1` | `mixed` | `3.67` | `59` | `3` | Vị trí dễ tìm và có không khí cổ điển nhưng ghế nhỏ sát nhau, âm phòng kín hơi chói |
| 9 | `scn_cb0aab7c1be44fc5` | `mixed` | `4.0` | `69` | `3` | Quy trình check-in, bảo vệ và trà xoài tốt nhưng cần chỉnh đèn nhà vệ sinh và giữ trật tự trong đêm nhạc |
| 10 | `scn_99653a320b324d69` | `positive` | `4.33` | `65` | `3` | Không gian biệt thự xưa ấm cúng, yên tĩnh trên lầu với đêm nhạc theo chủ đề cho cặp đôi |
| 11 | `scn_d1229d27acd54e69` | `positive` | `5.0` | `60` | `3` | Ban nhạc violin và dàn ca sĩ hát đa ngôn ngữ (Anh, Pháp, Hoa) tạo cảm giác thư giãn |
| 12 | `scn_9ec96cee261843ee` | `positive` | `5.0` | `63` | `3` | Bảo vệ cầm dù đón tối mưa, hỗ trợ đổi chỗ ngồi và giữ xe máy miễn phí ở các lượt ghé gần đây |
| 13 | `scn_1999bbb7533b463e` | `positive` | `5.0` | `54` | `3` | Đa công năng cả sáng lẫn tối: yên tĩnh làm việc ban ngày và nhạc sống ấm cúng khi lên đèn |

*Note: Title of `scn_d1229d27acd54e69` patched post-creation to remove `"Việt"` so it matches `rev_c561cc9dd81c44a3` verbatim (`Anh, Pháp, Hoa`). Historical 2017 reviews referencing the old `17 Ngô Thời Nhiệm` address and staff/singer/celebrity names were deliberately excluded from claims.*

## Builder Draft Rubric (`plans/rubric-scenario-api-live-music-bar.md`)
*(Draft only — independent grading will be performed by Checker 3)*

| C1 (`/20`) | C2 (`/15`) | C3 (`/25`) | C4 (`/25`) | C5 (`/15`) | Draft Total |
|---:|---:|---:|---:|---:|---:|
| `15.0` (Bậc 3) | `15.0` (Bậc 4) | `25.0` (Bậc 4) | `12.5` (Bậc 2; `q_avg=60.38 < 65`) | Chờ screenshot A4 | Chờ A4 + V3 |

## External Artifact SHA-256 (outside Git)
- `/Users/apple/Artifacts/google-reviews-cli/phong-tra-vung-oi-mo-ra/phong-tra-vung-oi-mo-ra_31-12-2026_reviews.json`: `bb3abd72fa7fe25ef40ad49f7cf0f3e8e4d7f8a26c9c7c1e2d2b42b29ff30c56`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_01_phong_tra_vung_oi_mo_ra_clean.json`: `e780a07188ea3c1ea1d303c965ef44e6ca02c0c928177a55277c956d94627a4f`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_01_phong_tra_vung_oi_mo_ra_dedupe_pass2.json`: `f6df4af6a881b246c8e0d4e40d470c28e5513a3efa104d056ba1d2eafb9633e2`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_01_scenarios_v1.json`: `0a4f1c5949b11960c29632e21178290d89cfc9d90ea1c6eb5cf9508c7a17b45d`
