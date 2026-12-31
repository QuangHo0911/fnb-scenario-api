# Handoff 4 — Business 02: MZ Club - Live Music (`HCM`)

- **City / District:** `HCM` · `Bến Thành`
- **Address (Maps):** `56 Bùi Thị Xuân, Bến Thành, Hồ Chí Minh 71009, Vietnam`
- **Primary Category (Maps verbatim):** `Live music bar` → `gcid:live_music_bar`
- **Status (Maps):** Open (`Open · Closes 1 AM` at time of check)
- **`place_id` / `business_id` (`ChIJ...`):** `ChIJzfA75jwvdTERNtCH4CU0HIA` (protobuf-derived & round-trip verified against Maps `ftid`)
- **`source_place_id` (`ftid`):** `0x31752f3ce63bf0cd:0x801c3425e087d036`
- **Clean URL:** `https://www.google.com/maps/place/MZ+Club+-+Live+Music/@10.771469,106.689808,17z/data=!3m1!4b1!4m6!3m5!1s0x31752f3ce63bf0cd:0x801c3425e087d036!8m2!3d10.771469!4d106.689808!16s%2Fg%2F1tnqdg_d`

## Export → Ingest → Translate → Dedupe

| Metric | Value |
|---|---|
| `google_reviews_cli.py` exit | `0` (`completed`, `60.2s`, `sort=newest`, `mode=hollow`) |
| Exported unique reviews | `534` (`with_attrs=197`, `with_owner=335`) |
| Empty text skipped | `236` |
| Written to clean snapshot (L1) | `298` (`0` forbidden PII keys) |
| Pass 1 ingest (`acc / rej / quar / dup`) | `24 / 234 / 40 / 0` (`min_score=50`, `max_age_days=null`) |
| Local translation (`text_en` pivot + `text_original` check) | `40/40` (`8` acc, `32` rej, `0` err; fixed DE VAT inversion, ZH `yuan→VND`, KO `bartender` mistranslation, ES lunch time) |
| Open quarantine | `0` |
| Pass 2 dedupe (`new / dup`) | `0 / 298` (`0/0/0/298`) |
| Final L1 `accepted` | `32` (`2★: 2`, `3★: 3`, `4★: 7`, `5★: 20`) |
| `owner_response` (`L1 / accepted`) | `206 / 28` |

## Scenarios (Layer 2 via Live `POST /v1/scenarios`)

- **Count:** `12` (`2 negative · 4 mixed · 6 positive`)
- **Review links:** `29` unique disjoint links (incl. `contrast` role in `scn_05802ccc0f9b4d2e`)
- **`quality_score`:** avg **`59.08`** (`51–64`)
- **Coverage:** **`9/10` aspects** (no accepted review mentions `reservation`) · **`10/10` journey_stages**
- **Summary cross-check:** `GET /v1/businesses/ChIJzfA75jwvdTERNtCH4CU0HIA/summary` → `scenario_count = 12`, `total_reviews = 298`

| # | Scenario ID | Sentiment | Rating Avg | `q` | Links | Title |
|---:|---|---|---:|---:|---:|---|
| 1 | `scn_e764a3af7a804eca` | `negative` | `2.0` | `55` | `1` | Âm thanh ban nhạc bị phản ánh chói như hét và phục vụ thất thường; quán phản hồi rà soát kỹ thuật |
| 2 | `scn_1e532b0fbde7426f` | `negative` | `2.0` | `53` | `1` | Bò bít tết chín quá kỹ và súp chưa chuẩn vị bữa trưa, nhưng phục vụ chu đáo và hủy tính tiền món lỗi |
| 3 | `scn_05802ccc0f9b4d2e` | `mixed` | `3.67` | `51` | `3` | Bia giá 180.000–200.000đ/chai gây tranh cãi về độ đáng tiền dù không gian sang trọng |
| 4 | `scn_de1d19c9d74c47b6` | `mixed` | `4.0` | `62` | `2` | Chỗ ngồi trong nhà lẫn ngoài trời thoải mái và ban nhạc ổn, nhưng đồ uống trung bình và phục vụ chưa đều |
| 5 | `scn_289935461d8e410a` | `mixed` | `3.5` | `62` | `2` | Sạch sẽ và nhạc hay nhưng giá cao, cần lưu ý quy định trang phục và thời gian chờ món lịch sử |
| 6 | `scn_32612b93b8cb42a2` | `mixed` | `4.0` | `57` | `3` | Khách quốc tế khen có thể chỉ gọi một ly nghe rock cũ không bị ép mời rượu, nhạc từ 21h đến 0h30 |
| 7 | `scn_fca28cbb763f4a70` | `positive` | `5.0` | `55` | `2` | Bầu không khí club sang trọng có chút lấn giọng ở vài đoạn nhưng ánh đèn và phục vụ vẫn giữ nhiệt |
| 8 | `scn_561d056eafa547e5` | `positive` | `5.0` | `64` | `3` | Ban nhạc chơi máu lửa, giọng ca đa dạng từ ballad tới nhạc sôi động và đón tiếp chủ động |
| 9 | `scn_b780852e41054870` | `positive` | `5.0` | `64` | `2` | Sạch sẽ, quản lý đến bàn chào hỏi và không khí giao lưu đa thế hệ nhảy chacha, rumba trước sân khấu |
| 10 | `scn_72396daff8984ae9` | `positive` | `5.0` | `60` | `3` | Mô hình đa năng sáng cà phê tối nhạc sống, phù hợp cả hẹn hò lẫn tiệc sinh nhật và gặp gỡ bạn bè |
| 11 | `scn_a275ec469d524749` | `positive` | `5.0` | `64` | `4` | Bữa trưa, tối và ẩm thực Á–Âu được khen đáng tiền dù mức giá phân khúc cao |
| 12 | `scn_efea12427643421b` | `positive` | `4.67` | `62` | `3` | Linh hoạt phục vụ bữa sáng, món chay tùy chỉnh và xử lý nhanh khi ghi nhầm món |

*Note: All reviewer/staff/owner names appearing in raw reviews or owner replies were excluded from Layer 2 scenarios. Ambiguous `400 VND` figure in `rev_28a63d6ad8d24847` was deliberately omitted from scenario claims. Historical 2017 review is explicitly dated.*

## Builder Draft Rubric (`plans/rubric-scenario-api-live-music-bar.md`)
*(Draft only — independent grading by Checker 3)*

| C1 (`/20`) | C2 (`/15`) | C3 (`/25`) | C4 (`/25`) | C5 (`/15`) | Draft Total |
|---:|---:|---:|---:|---:|---:|
| `20.0` (Bậc 4) | `15.0` (Bậc 4) | `25.0` (Bậc 4) | `12.5` (Bậc 2; `q_avg=59.08 < 65`) | Chờ screenshot A4 | Chờ A4 + V3 |

## External Artifact SHA-256 (outside Git)
- `/Users/apple/Artifacts/google-reviews-cli/mz-club-live-music/mz-club-live-music_31-12-2026_reviews.json`: `2d06e6285046cb44dea2ec9ca03db35992e750f0933aa2b49c4561c3adb3f13b`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_02_mz_club_live_music_clean.json`: `e242a9d01c3c5391e00fcd31dae441c5db782c375977c86005407452bdd9748b`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_02_mz_club_live_music_dedupe_pass2.json`: `0cdf483f2129c676522bd098f58a8798ba384c722f8fcab5abec61c24e57be2f`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_02_scenarios_v1.json`: `5738386ef491b75e158a9311cb60afc6f1d3f363a07b3b431af48c976c11cd6d`
