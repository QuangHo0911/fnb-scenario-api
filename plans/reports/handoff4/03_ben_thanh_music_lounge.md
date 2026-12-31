# Handoff 4 — Business 03: Bến Thành Music Lounge (`HCM`)

- **City / District:** `HCM` · `Sài Gòn`
- **Address (Maps):** `6 Mạc Đĩnh Chi, Sài Gòn, Hồ Chí Minh, Vietnam`
- **Primary Category (Maps verbatim):** `Live music bar` → `gcid:live_music_bar`
- **Status (Maps):** Active (`Closed · Opens 9 AM Fri` at late-evening check)
- **`place_id` / `business_id` (`ChIJ...`):** `ChIJ86SLou0vdTER8ScdhpwGUDc` (protobuf-derived & round-trip verified against Maps `ftid`)
- **`source_place_id` (`ftid`):** `0x31752feda28ba4f3:0x3750069c861d27f1`
- **Clean URL:** `https://www.google.com/maps/place/B%E1%BA%BFn+Th%C3%A0nh+Music+Lounge/@10.7839763,106.7008019,17z/data=!3m1!4b1!4m6!3m5!1s0x31752feda28ba4f3:0x3750069c861d27f1!8m2!3d10.7839763!4d106.7008019!16s%2Fg%2F11jzb0hlsn`

## Export → Ingest → Translate → Dedupe

| Metric | Value |
|---|---|
| `google_reviews_cli.py` exit | `0` (`completed`, `48.3s`, `sort=newest`, `mode=hollow`) |
| Exported unique reviews | `351` (`with_attrs=164`, `with_owner=6`) |
| Empty text skipped | `151` |
| Written to clean snapshot (L1) | `200` (`0` forbidden PII keys) |
| Pass 1 ingest (`acc / rej / quar / dup`) | `46 / 152 / 2 / 0` (`min_score=50`, `max_age_days=null`) |
| Local translation (`text_en` pivot + `text_original` check) | `2/2` (`0` acc, `2` rej, `0` err) |
| Open quarantine | `0` |
| Pass 2 dedupe (`new / dup`) | `0 / 200` (`0/0/0/200`) |
| Final L1 `accepted` | `46` (`1★: 11`, `2★: 4`, `3★: 4`, `4★: 6`, `5★: 21`) |
| `owner_response` (`L1 / accepted`) | `5 / 0` |

## Scenarios (Layer 2 via Live `POST /v1/scenarios`)

- **Count:** `14` (`5 negative · 4 mixed · 5 positive`)
- **Review links:** `41` unique disjoint links (`0` reuse across scenarios)
- **`quality_score`:** avg **`63.29`** (`50–77`)
- **Coverage:** **`10/10` aspects** · **`10/10` journey_stages**
- **Summary cross-check:** `GET /v1/businesses/ChIJ86SLou0vdTER8ScdhpwGUDc/summary` → `scenario_count = 14`, `total_reviews = 200`

| # | Scenario ID | Sentiment | Rating Avg | `q` | Links | Title |
|---:|---|---|---:|---:|---:|---|
| 1 | `scn_3a85721debfd47be` | `negative` | `1.0` | `66` | `2` | Thái độ nhân viên thiếu tinh tế khi yêu cầu dừng quay video và ép gọi nước với khách đi kèm trẻ nhỏ |
| 2 | `scn_900b6a2368254223` | `negative` | `1.33` | `66` | `3` | Bố trí khán phòng chật, nhiều ghế cánh gà bị ban nhạc che khuất tầm nhìn sân khấu |
| 3 | `scn_1a9c409a315048a4` | `negative` | `1.0` | `68` | `3` | Nước cam 120.000đ nhạt, giá đồ uống đắt và phục vụ/giữ xe gây bức xúc |
| 4 | `scn_b299a160f73349a1` | `negative` | `1.0` | `57` | `3` | Quy trình bán vé nhắn tin thủ công, báo hủy show hoặc chặn ra ngoài đi vệ sinh gây ức chế |
| 5 | `scn_56fa2c3960ae4bd0` | `negative` | `1.67` | `63` | `3` | Khách hạng vé cao bức xúc vì người vé thấp tự đổi chỗ, sai lệch sơ đồ ghế 300k/500k và thu tiền vội vàng |
| 6 | `scn_a08f7b7be0f2417e` | `mixed` | `2.67` | `60` | `3` | Âm nhạc hay nhưng vị trí hai bên dính cột/kính che khuất và khu sofa 2 triệu bị khách qua lại nhiều |
| 7 | `scn_ce3e249fafcb45d2` | `mixed` | `3.0` | `50` | `2` | Ghế tựa lưng gây mỏi, chỗ đậu ô tô hạn chế và nhạc khuya đôi lúc mở lớn gây chát tiếng |
| 8 | `scn_3f3f976f2209489a` | `mixed` | `4.0` | `57` | `3` | Trải nghiệm gần gũi nghệ sĩ nhưng không gian nhỏ hẹp, kèm phụ thu đồ uống và mang hóa đơn sớm |
| 9 | `scn_cfcaa051a7e94d92` | `mixed` | `4.0` | `61` | `3` | Âm thanh có lúc dội vang/trống lớn hoặc đồ uống không tương xứng nhưng vẫn có góc nhìn và ban nhạc tốt |
| 10 | `scn_f1e74e3414fc4d5b` | `positive` | `5.0` | `75` | `3` | Trải nghiệm đêm nhạc chỉn chu ở khu nâng bậc Bình Trưng Tây 1 với hướng dẫn check-in nhanh gọn |
| 11 | `scn_f23f99575cc743eb` | `positive` | `5.0` | `77` | `3` | Âm thanh sống động, ban nhạc xuất sắc và nhân viên chu đáo dù đồ uống còn gây ý kiến trái chiều |
| 12 | `scn_e2b461e725ff4af5` | `positive` | `5.0` | `67` | `3` | Đặt chỗ qua fanpage thuận tiện, nhiều show nghệ sĩ tên tuổi nhưng góp ý bổ sung đặt vé online và combo nước |
| 13 | `scn_86e9a09555fc4625` | `positive` | `5.0` | `61` | `4` | Check-in và phục vụ dễ thương, dùng ly inox thân thiện môi trường cùng mocktail Sắc Màu được khen |
| 14 | `scn_8612b2482c324091` | `positive` | `5.0` | `58` | `3` | Ngồi sát sân khấu trong không gian nhà hát thu nhỏ, vé phổ thông từ 120k–300k và lưu ý âm loa/ghế tựa |

*Note: Title of `scn_900b6a2368254223` patched post-creation to remove `"hoặc cột"` (pillar obstruction belongs to `scn_a08f7b7be0f2417e`, not scenario 02). All singer/musician names and physical descriptions were excluded from Layer 2 scenarios, and quoted profanity in `rev_40fa933262494664` was neutrally paraphrased.*

## Builder Draft Rubric (`plans/rubric-scenario-api-live-music-bar.md`)
*(Draft only — independent grading by Checker 3)*

| C1 (`/20`) | C2 (`/15`) | C3 (`/25`) | C4 (`/25`) | C5 (`/15`) | Draft Total |
|---:|---:|---:|---:|---:|---:|
| `15.0` (Bậc 3) | `15.0` (Bậc 4) | `25.0` (Bậc 4) | `12.5` (Bậc 2; `q_avg=63.29 < 65`) | Chờ screenshot A4 | Chờ A4 + V3 |

## External Artifact SHA-256 (outside Git)
- `/Users/apple/Artifacts/google-reviews-cli/ben-thanh-music-lounge/ben-thanh-music-lounge_31-12-2026_reviews.json`: `d6f3f857e7dd5d2bcc716863d35b1d0ce9690530f87ea73602256d74151a0329`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_03_ben_thanh_music_lounge_clean.json`: `b1ec19fbdf8488a962d73425fbf54bb0defbf9c2ab3311b4b7b5683acb1a2167`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_03_ben_thanh_music_lounge_dedupe_pass2.json`: `c2d1a05294780de6226b19061ab5f6a72b4adcc099bf030cc82de8037310baea`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_03_scenarios_v1.json`: `3bd95336734068cf8dfcfdce42e64a4c73a4e9a2a15544f387b43529433faa71`
