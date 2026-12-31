# Handoff 4 Summary — Scaling `gcid:live_music_bar` (15 Venues Target · 14 Verified Active)

- **Run ID:** `fnb-scenario-handoff4-20261231-01`
- **Base commit:** `a5401d3a5abd09491711589545801ec7526e40fe` (`origin/main`, zero `git push`)
- **Live API:** `http://127.0.0.1:8765` (PID `82676`, `fnb_scenarios_combined.db`, `journal_mode=delete`)
- **Pre-run DB state (live hash observed before SQLite `.backup` & appends):** `51c6240e76c303a14b7f24bea13cc1c56aebbb3b34939405db032ac98e88126b` (`51` scenarios = `13` *The Workshop Coffee* + `38` across `3` `gcid:live_music_bar`, `6,490` `raw_reviews`, `136` `scenario_reviews`, `533` `categories`, `802` resolved quarantine rows)
- **Pre-run backup DB:** `/Users/apple/Artifacts/fnb-scenario-api/fnb_scenarios_combined_backup_pre_handoff4.db` (`chmod 600`, SHA-256 `c37db29699127f50cac7a521b991869959914139ad99317bbcd0289a44ebfd18`; created via SQLite `.backup` API, so SQLite page layout differs from the original live file hash while preserving `100%` row-level identity — verified by `V1`)
- **Final live merged DB:** `/Users/apple/Artifacts/fnb-scenario-api/fnb_scenarios_combined.db` (SHA-256 `d38a5bbd61b9b4a24990d26273b639d5cc95144d52c3a925de57e3daa66c8336`, `integrity_check=ok`, `foreign_key_check=[]`, `alembic=0005_review_enrichment_v2`)
- **Final live totals:** `533` `categories`, `11,478` `raw_reviews` (`6,490` base + `4,988` new), **`140`** `scenarios` (`51` base + `89` new; **`127`** `gcid:live_music_bar`), `344` `scenario_reviews` (`136` base + `208` new), `1,646` `ingestion_quarantine` (**`0` open**), `15` distinct businesses (`1` coffee + `14` `gcid:live_music_bar`)

> **Discovery bound (`A1`):** Exhaustive live Google Maps (`hl=en`) searches across `HCM`, `HAN`, and `DAD` confirmed **`11` new active venues** whose exact primary category is literally **`Live music bar`** (`4` HCM + `4` HAN + `3` DAD; **no 5th active `Live music bar` exists in Da Nang**). Combined with the `3` pre-existing Handoff 3 venues = **`14`** verified `gcid:live_music_bar` venues (zero forced `Bar` / `Jazz club` / `Cocktail bar` labels).

## Completed New Venues (`11/11`, Sequential `google-reviews-cli` Exports)

| # | City | Business Name | `place_id` (`ChIJ...`) | Export Exit | Raw / L1 / Acc | Quar Translated | Dedupe P2 | Scenarios (`neg/mix/pos`) | `q_avg` | Aspects / Stages | Commit | Report |
|---:|---|---|---|---:|---|---:|---|---:|---:|---|---|---|
| 01 | `HCM` | Phòng trà Vừng ơi mở ra | `ChIJrydL4UQvdTERVpLsRU7G2Yo` | `0` (`completed`) | `693 / 377 / 44` | `3/3` | `0/377` | `13` (`5/4/4`) | `60.38` | `10/10 · 9/10` | `0683fd9` | [01_phong_tra_vung_oi_mo_ra.md](01_phong_tra_vung_oi_mo_ra.md) |
| 02 | `HCM` | MZ Club - Live Music | `ChIJzfA75jwvdTERNtCH4CU0HIA` | `0` (`completed`) | `534 / 298 / 32` | `40/40` | `0/298` | `12` (`2/4/6`) | `59.08` | `9/10 · 10/10` | `75a5dc4` | [02_mz_club_live_music.md](02_mz_club_live_music.md) |
| 03 | `HCM` | Bến Thành Music Lounge | `ChIJ86SLou0vdTER8ScdhpwGUDc` | `0` (`completed`) | `351 / 200 / 46` | `2/2` | `0/200` | `14` (`5/4/5`) | `63.29` | `10/10 · 10/10` | `5a5b352` | [03_ben_thanh_music_lounge.md](03_ben_thanh_music_lounge.md) |
| 04 | `HCM` | Blue Monkey Bar Saigon | `ChIJL529z7UndTER2pKWcTPXdRg` | `0` (`completed`) | `131 / 57 / 3` | `2/2` | `0/57` | `3` (`1/1/1`) | `64.67` | `7/10 · 7/10` | `4cf00a3` | [04_blue_monkey_bar_saigon.md](04_blue_monkey_bar_saigon.md) |
| 05 | `HAN` | MIKEY'S ROCK CITY - Philippine Bar & Restaurant Hanoi, Vietnam | `ChIJgbmqORqrNTERlxd9HTk5Acc` | `0` (`completed`) | `357 / 196 / 16` | `5/5` | `0/196` | `9` (`3/2/4`) | `58.00` | `10/10 · 7/10` | `85a0aa5` | [05_mikeys_rock_city.md](05_mikeys_rock_city.md) |
| 06 | `HAN` | MIDDLE CAFE - LIVEMUSIC BAR | `ChIJuaPNwrmrNTERtTXlW9WDkRw` | `0` (`completed`) | `246 / 195 / 21` | `17/17` | `0/195` | `9` (`3/1/5`) | `61.89` | `9/10 · 10/10` | `e3070b6`* | [06_middle_cafe.md](06_middle_cafe.md) |
| 07 | `HAN` | Angela Hanoi - Dance Show & Live Music Bar | `ChIJMSax9XqrNTERcpcUMwHFfNo` | `0` (`completed`) | `74 / 55 / 2` | `28/28` | `0/55` | `2` (`1/0/1`) | `55.50` | `6/10 · 4/10` | `ecc4629`* | [07_angela_hanoi.md](07_angela_hanoi.md) |
| 08 | `HAN` | Son Ca Music Cafe | `ChIJCfLRX6RTNDERnrITwqSSIx8` | `0` (`completed`) | `12 / 1 / 0` | `0` | `0/1` | `0` (`0/0/0`) | `—` | `0/10 · 0/10` | `9671d99` | [08_son_ca_music_cafe.md](08_son_ca_music_cafe.md) |
| 09 | `DAD` | The 1920's Lounge | `ChIJp5h-DjMYQjERTMBHOnlub0o` | `0` (`completed`) | `4,341** / 3,156 / 224` | `626/626` | `0/3,156` | `14` (`5/4/5`) | `67.86` | `10/10 · 10/10` | `8855bf3` | [09_the_1920s_lounge.md](09_the_1920s_lounge.md) |
| 10 | `DAD` | C Bar | `ChIJh8C0GlYXQjERhjmDp-ik-Uc` | `0` (`completed`) | `659 / 446 / 42` | `121/121` | `0/446` | `13` (`4/4/5`) | `64.85` | `10/10 · 10/10` | `74ee9ce` | [10_c_bar.md](10_c_bar.md) |
| 11 | `DAD` | Phòng trà Lãng Du | `ChIJGe5uEQAZQjERMlkZKL3-XcI` | `0` (`completed`) | `13 / 7 / 0` | `0` | `0/7` | `0` (`0/0/0`) | `—` | `0/10 · 0/10` | `474b4c1` | [11_phong_tra_lang_du.md](11_phong_tra_lang_du.md) |

*\* `V1-03`: commit `ecc4629` (`07_angela_hanoi.md`) landed before `e3070b6` (`06_middle_cafe.md`) while `06` used canonical `?q=place_id:` retry; still exactly `1` local commit per completed business (`11` total).*
*\*\* Venue `09` displayed `4,342` reviews on Maps; CLI exported `4,341` (`99.98%`, `END TOKEN reached`, 1-review delta).*

## Independent Rubric Scorecard (`V3`, `plans/rubric-scenario-api-live-music-bar.md`)

`7/11` **PASS** (`76.25–88.75/100`, `4/4` Hard Gates `ĐẠT`) · `4/11` honest data-limited **FAIL** (`0–3` accepted reviews at `min_score=50`, zero threshold lowering or fabrication) · **`0` builder-vs-verifier deltas `> 1` level** (`-1` on `C1` for `02/09/10`, calibrated strictly to *The Workshop Coffee* `B3`).

| # | Venue (`City`) | C1 (`/20`) | C2 (`/15`) | C3 (`/25`) | C4 (`/25`) | C5 (`/15`) | Total (`/100`) | Verdict |
|---:|---|---:|---:|---:|---:|---:|---:|---|
| 01 | Phòng trà Vừng ơi mở ra (`HCM`) | `15.0` (B3) | `15.0` (B4) | `25.0` (B4) | `12.5` (B2) | `15.0` (B4) | **`82.50`** | **PASS** |
| 02 | MZ Club - Live Music (`HCM`) | `15.0` (B3) | `15.0` (B4) | `25.0` (B4) | `12.5` (B2) | `15.0` (B4) | **`82.50`** | **PASS** |
| 03 | Bến Thành Music Lounge (`HCM`) | `15.0` (B3) | `15.0` (B4) | `25.0` (B4) | `12.5` (B2) | `15.0` (B4) | **`82.50`** | **PASS** |
| 04 | Blue Monkey Bar Saigon (`HCM`) | `15.0` (B3) | `15.0` (B4) | `6.25` (B1) | `12.5` (B2) | `15.0` (B4) | **`63.75`** | **FAIL** *(data-limited: 3 acc)* |
| 05 | MIKEY'S ROCK CITY (`HAN`) | `15.0` (B3) | `15.0` (B4) | `18.75` (B3) | `12.5` (B2) | `15.0` (B4) | **`76.25`** | **PASS** |
| 06 | MIDDLE CAFE - LIVEMUSIC BAR (`HAN`) | `15.0` (B3) | `15.0` (B4) | `18.75` (B3) | `12.5` (B2) | `15.0` (B4) | **`76.25`** | **PASS** |
| 07 | Angela Hanoi (`HAN`) | `15.0` (B3) | `15.0` (B4) | `6.25` (B1) | `12.5` (B2) | `15.0` (B4) | **`63.75`** | **FAIL** *(data-limited: 2 acc)* |
| 08 | Son Ca Music Cafe (`HAN`) | `15.0` (B3) | `15.0` (B4) | `6.25` (B1) | `6.25` (B1) | `11.25` (B3) | **`53.75`** | **FAIL** *(data-limited: 0 acc)* |
| 09 | The 1920's Lounge (`DAD`) | `15.0` (B3) | `15.0` (B4) | `25.0` (B4) | `18.75` (B3) | `15.0` (B4) | **`88.75`** | **PASS** |
| 10 | C Bar (`DAD`) | `15.0` (B3) | `15.0` (B4) | `25.0` (B4) | `12.5` (B2) | `15.0` (B4) | **`82.50`** | **PASS** |
| 11 | Phòng trà Lãng Du (`DAD`) | `15.0` (B3) | `15.0` (B4) | `6.25` (B1) | `6.25` (B1) | `11.25` (B3) | **`53.75`** | **FAIL** *(data-limited: 0 acc)* |

## 3-Checker Verification & Round-1 Fix Log

- **Round 1 Verdicts:**
  - `V1` ([verify-checker1-schema-git.md](verify-checker1-schema-git.md)): `PASS (bounded)` — `0 critical, 0 major, 3 minor` (`V1-01..03`). Uncached `uv run pytest -v --cache-clear`: `66 passed, 1 warning, 0 skipped` (`3.46s`).
  - `V2` ([verify-checker2-facts.md](verify-checker2-facts.md)): `PASS (bounded)` — `0 critical, 0 major, 12 minor` (`D1..D12`), `0` translation errors across `844` rows (`T1` minor omission, `T2..T3` info).
  - `V3` ([verify-checker3-pii-visual-rubric.md](verify-checker3-pii-visual-rubric.md)): `PASS (bounded)` — `0 critical, 0 major, 4 minor` (`DEF-V3-01..04`). `24/24` Swagger UI PNGs `HTTP 200` byte-exact; `0` PII in clean keys, DB Layer 2, API, screenshots, or Git.
- **Round-1 Fixes Applied (`12/12` live HTTP `PATCH /v1/scenarios/{id}`, `0` link/rating/sentiment changes):**
  - `D1` (`01 scn_99653a320b324d69`): restored `"rượu pha chế 150.000–200.000đ"` in `scenario_description` and `highlights.likes[1]`.
  - `D2` (`03 scn_56fa2c3960ae4bd0`): fixed `highlights.dislikes[0]` label to `"(tổng hóa đơn 3,6 triệu gồm 2 vé/nước/VAT/phí phục vụ, 12/2024)"`.
  - `D3` (`03 scn_8612b2482c324091`): fixed `scenario_title` to `"Ngồi gần loa ... phụ thu/vé 120k–300k (2023–2024) và lưu ý ghế tựa"`.
  - `D4` (`05 scn_00e80ac9962c4274`): clarified `"Hai trong ba bài (19/05/2025 và 10/09/2025) có chủ quán phản hồi cảm ơn ngày 13/09/2026."`.
  - `D5` (`05 scn_5db7f7b420d94b22`): appended `(gốc ghi "200,00++")` in `scenario_description` and `highlights.dislikes[0]`.
  - `D6` (`06 scn_9a6706ec377b443f`): corrected `"(2023–2024)"` → `"(1–3/2024)"`.
  - `D7` (`10 scn_59639179b3014b14`): fixed `"từ nhà hàng kế bên"` → `"từ nhà hàng nơi khu lounge đặt bên trong (theo đánh giá 2023)"`.
  - `D8` (`10 scn_a914670267044bb8`): fixed `scenario_title` `"âm khu gần sân khấu ồn"` → `"tiêu âm ồn khó trò chuyện"`.
  - `D9` (`01 scn_41d86f432644405d`): `"chờ tới 10 phút"` → `"chờ tối đa 10 phút"`.
  - `D10` (`02 scn_05802ccc0f9b4d2e`): `"cảm ơn và hứa cải thiện"` → `"cảm ơn và cam kết cố gắng cải thiện"`.
  - `D11` (`03 scn_3a85721debfd47be`): added `"đồng thời lịch sự gọi thêm 1 phần nước"`.
  - `D12` (`01 scn_d1229d27acd54e69`): `"(Anh, Pháp, Hoa)"` → `"(US, Pháp, Hoa)"` in title, description, and `highlights.likes[0]`.
  - `V1-01`, `V1-02`: updated column header to `Scenarios (neg/mix/pos)`, updated status/hashes, documented SQLite `.backup` layout delta (`51c6240e...` vs `c37db296...`), added `09` `4,341`/`4,342` note in [00_discovery_plan.md](00_discovery_plan.md).
- **Explicitly Kept As-Is (Evidence-Verified):**
  - `DEF-V3-04` (`02 scn_a275ec469d524749`): kept `"Wayu secreto"` verbatim — `raw_reviews.text_original` (`rev_f0546bb1f60c44ce`) literally writes `"secreto de Wayu"` (`"Wayuu"` only appears in `text_en`).
  - `T1` (`07 rev_5f3c19dbf4704370`): minor omission of bottled-water switch / car model in `text_vi`; all monetary & count figures exact.
  - `DEF-V3-01`: raw Layer 1 `owner_response.text` in clean JSONs (outside Git) keeps public reviewer greeting names (`02/05/09`) and `5` hotline / `2` FB URL hits (scrubbed from DB `raw_reviews.owner_response_json` on ingest; not exposed by `GET /v1/scenarios`).
  - `DEF-V3-02` / `DEF-V3-03`: inherent Swagger UI full-page height / scrollable response box traits (all `24/24` PNGs verified crisp & `HTTP 200` byte-exact).
- **Round-2 Verification:** `V2-round2` ([verify-checker2-facts-round2.md](verify-checker2-facts-round2.md)) — **`PASS (bounded)`** (`0 critical`, `0 major`, `1 minor` optional editorial note `R2-01` double-parenthetical in `D7`). Confirmed `12/12` `D1..D12` closed, `DEF-V3-04` keep-verbatim verified, `51/51` baseline preserved, `8/8` refreshed PNGs `HTTP 200` byte-exact, `11/11` `SUMMARY.md` hashes `OK`, `12/12` pin `OK`, `335/335` seal subset `OK`, `AGENT_OK`.

## Key External Artifacts & SHA-256 (Outside Git, Sealed in `/Users/apple/Artifacts/manifest.json`)

| Artifact Path | Size / Note | SHA-256 |
|---|---|---|
| `/Users/apple/Artifacts/fnb-scenario-api/fnb_scenarios_combined.db` | Final live merged DB (`140` scn, `11,478` rev) | `d38a5bbd61b9b4a24990d26273b639d5cc95144d52c3a925de57e3daa66c8336` |
| `/Users/apple/Artifacts/fnb-scenario-api/fnb_scenarios_combined_backup_pre_handoff4.db` | Pre-run backup (`chmod 600`, `51` scn) | `c37db29699127f50cac7a521b991869959914139ad99317bbcd0289a44ebfd18` |
| `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_combined_scenarios_export.json` | Combined API export (`total=140`, `lmb=127`) | `66cd34be3130d1e4d6b1cb4f468920065ba43fc69246cbb9e1dcce88b90e309a` |
| `/Users/apple/Artifacts/fnb-scenario-api/handoff4/screenshots/h4_all_live_music_bar_scenarios_swagger.png` | Refreshed `HTTP 200`, `len=286363` (`127` lmb) | `1838ca3249b184094394cd16248b047c2a4555c89e8c9feade97802874ff6343` |
| `/Users/apple/Artifacts/fnb-scenario-api/handoff4/screenshots/h4_all_scenarios_total_swagger.png` | Refreshed `HTTP 200`, `len=310438` (`140` total) | `23f5619214db8d130bf3b13bd1e38ad61563b821aa9899656a6926ab3e818ef6` |
| `/Users/apple/Artifacts/fnb-scenario-api/handoff4/screenshots/h4_01_phong_tra_vung_oi_mo_ra_scenarios_swagger.png` | Refreshed `HTTP 200`, `len=31104` | `d707eee1c91091c4afe6523bb69e373ba85b1b8f97dc897577b7c90f0bc9616c` |
| `/Users/apple/Artifacts/fnb-scenario-api/handoff4/screenshots/h4_02_mz_club_live_music_scenarios_swagger.png` | Refreshed `HTTP 200`, `len=27419` | `35882be5aac8a8156d77e11a3cb5a6c65ee7c1c4ca754ed4536e351aaf6b5ee9` |
| `/Users/apple/Artifacts/fnb-scenario-api/handoff4/screenshots/h4_03_ben_thanh_music_lounge_scenarios_swagger.png` | Refreshed `HTTP 200`, `len=34228` | `f775e8458f8efa747d509cc041dcb0efd8ee0557367eeb0a7bb178a3c8bb451c` |
| `/Users/apple/Artifacts/fnb-scenario-api/handoff4/screenshots/h4_05_mikeys_rock_city_scenarios_swagger.png` | Refreshed `HTTP 200`, `len=20032` | `df38eccd69eea0ad7eb0e00210af689e02c5f48aee692ffbc424f721b66a7dee` |
| `/Users/apple/Artifacts/fnb-scenario-api/handoff4/screenshots/h4_06_middle_cafe_scenarios_swagger.png` | Refreshed `HTTP 200`, `len=20179` | `6155f28d1507c180843716a9da9e994dd9c09e6bf520154da29adf55f99ef038` |
| `/Users/apple/Artifacts/fnb-scenario-api/handoff4/screenshots/h4_10_c_bar_scenarios_swagger.png` | Refreshed `HTTP 200`, `len=27417` | `c4476751537c57ce12052a2f7e41f5666c18f343927ab0e100f0573288109f32` |

*Per-venue raw/clean/dedupe/scenarios SHA-256 hashes live in each individual `01_..11_*.md` report. All `11` `/summary` PNGs and `5` unchanged `/scenarios` PNGs (`04/07/08/09/11`) remain exact matches to [verify-checker3-pii-visual-rubric.md](verify-checker3-pii-visual-rubric.md).*

## Post-Handoff 4 Addendum: Business 12 — CUR8 Music Cafe-Bar (`HCM`, User-Approved)

Added strictly from public Google Maps reviews (`"thêm cur8 và push"`, zero internal client data read or referenced):
- **Live merged DB (`fnb_scenarios_combined.db`):** SHA-256 **`f1c5f29eccfd51a2f4bd57e209aae0c9bbc061b464ac57b58611ca731ed9c728`**
- **Updated live `:8765` totals:** **`16` businesses** (`1` `gcid:cafe` + **`15` `gcid:live_music_bar`**: `6` HCM + `5` HAN + `4` DAD), **`11,631` `raw_reviews`** (`+153`), **`1,653` resolved quarantine (`0` open)**, **`146` `scenarios`** (`133` `gcid:live_music_bar` + `13` `gcid:cafe`, `+6`), **`355` `scenario_reviews`** (`+11`)
- **CUR8 report & independent audit:** [12_cur8_music_cafe_bar.md](12_cur8_music_cafe_bar.md) · [verify-cur8-independent.md](verify-cur8-independent.md) (`PASS (bounded)`, `0 crit · 0 maj · 8 min`, independent rubric **`66.25/100`** data-limited FAIL — `202 × 5★`, `4 × 4★`, `0 × 1–3★` on Maps)
- **Updated merged export & screenshots (`713/713` sealed `AGENT_OK`):**
  - `h4_combined_scenarios_export.json` (`dafd1f94c50ef9c3adee91e6016f554c58e780451b35775a136ab95d6020b1b9`)
  - `h4_all_live_music_bar_scenarios_swagger.png` (`52a9ad98c30e32f38f0adc801765db290599388c20dc42b483095b160d9f1497`, `len=299322`, `133` lmb)
  - `h4_all_scenarios_total_swagger.png` (`87048c9b001eb0fa86f0c303e58d51cdef5544de42835de6be387d72a6ff3989`, `len=323397`, `146` total)
