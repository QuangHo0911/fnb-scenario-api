# Handoff 4 Verification — Checker 3 (`V3`: PII, Visual Proof & Independent Rubric Scorecard)

- **Run ID:** `fnb-scenario-handoff4-20261231-01`
- **Verifier ID:** `V3-round1` (fresh read-only context; zero edits to code, DB, or existing reports; zero commits)
- **Scope Verified:** `A4`, `C2`, `V3` (`HG-1`, `HG-4`, link-level `HG-2`, schema/dedupe-level `HG-3`, independent `C1..C5` scoring of all `11` new venues)
- **DB Audited (read-only `?mode=ro`):** `/Users/apple/Artifacts/fnb-scenario-api/fnb_scenarios_combined.db` (`alembic_version = 0005_review_enrichment_v2`, `PRAGMA integrity_check = ok`, `PRAGMA foreign_key_check = []`)
- **Live API Read-Only Cross-Check:** `http://127.0.0.1:8765` (`140` total scenarios = `51` baseline + `89` new; `127` `gcid:live_music_bar`)
- **Overall Verdict (`V3`):** **`PASS (bounded)`** — `0` critical defects, `0` major defects, `4` minor hygiene/UX observations; `7/11` new venues `PASS` rubric (`76.25–88.75/100`) and `4/11` venues (`04`, `07`, `08`, `11`) honestly `FAIL` solely due to scarce `min_score=50` accepted reviews (`0–3` reviews, zero fabrication).

---

## 1. Check 1 — Recursive PII Scan on Clean Snapshots & DB Layer 1 (`HG-1`)

### 1a. All 11 `h4_*_clean.json` Snapshots (`4,988` reviews total)
- Recursively scanned every key (exact + normalized alphanumeric + substring watch-list across `author`, `author_name`, `reviewer`, `profile_url`, `profile_picture`, `avatar_url`, `reviewer_id`, `user_id`, `author_review_count`, `contributor_id`, `email`, `phone`, `telephone`, `mobile`, `gaia_id`, `handle`, `username`, etc.).
- **Result:** **`0` forbidden/watch key hits** across all `11/11` files (`377 + 298 + 200 + 57 + 196 + 195 + 55 + 1 + 3,156 + 446 + 7 = 4,988` reviews).
- Note on filename convention: venue `08` snapshot is named `h4_08_son_ca_clean.json` (shorter slug than `son_ca_music_cafe`), harmless.

### 1b. Value Scan on Clean Snapshots & DB Layer 1 (`raw_reviews`, `?mode=ro`)
- **DB `accepted` rows across 11 new venues (`text_original`, `text_en`, `text_vi`, `owner_response_json`):**
  - Emails: **`0`**
  - Phone numbers: **`0`**
  - URLs: **`0`**
  - `@handles`: **`1` benign false positive** (`rev_55dba5471234494e`, *The 1920's Lounge*, `text_en`: `@Update: Since I visit often...`, literal edit marker, not a user handle).
- **Clean JSON `owner_response.text` (Layer 1 raw replies from Google Maps, outside Git):**
  - `h4_02_mz_club_live_music_clean.json`: `5` replies contain the venue's **public business hotline** (redacted `0906******`, all in non-accepted rows) and `1` reply links the venue's public Facebook page (non-accepted row).
  - `h4_05_mikeys_rock_city_clean.json`: `1` reply links the venue's public Facebook page (non-accepted row).
  - Greeting-line scan across `1,661` clean JSON owner replies (`144` in `accepted` DB rows) found **public owner greetings addressing reviewers by first/full name** inside raw `owner_response.text` on venues `02` (*MZ Club*), `05` (*MIKEY'S ROCK CITY*), and `09` (*The 1920's Lounge*) (redacted here; e.g., `Dear <NAME>`, `Hi <NAME>`, `Cảm ơn <NAME>`). No author metadata field (`author`, `profile_url`, etc.) exists in snapshots or DB; `GET /v1/scenarios` does **not** expose `owner_response_json`. Logged as **minor** Layer 1 privacy-hygiene observation (`DEF-V3-01`).
- **DB `non-accepted` rows (`text_original`, `text_en`, `owner_response_json`):** `0` email hits, `0` phone hits, and `0` `facebook.com` URL hits (`LIKE` cross-check confirmed `0` rows in DB `raw_reviews.owner_response_json` retain MZ Club's hotline or `facebook.com` URL — scrubbed on ingest, while clean JSON snapshots outside Git still hold those `5` hotline / `2` FB URL occurrences).
- **Public repo firewall & Artifact seal:**
  - `python3 /Users/apple/opc/spine/public_firewall.py /Users/apple/Products/fnb-scenario-api/plans/reports/handoff4` → **`AGENT_OK`**
  - `python3 /Users/apple/opc/spine/public_firewall.py /Users/apple/Products/fnb-scenario-api/plans` → **`AGENT_OK`**
  - `/Users/apple/Artifacts/manifest.json`: **`137` entries** matching `fnb-scenario-api/handoff4` or `fnb_scenarios_combined.db` (`24` PNGs included), **`0` mismatches**.
  - Report-listed external SHA-256 hashes checked against disk: **`41/41` OK (`0` bad)**.

---

## 2. Check 2 — Layer 2 PII, Name, Physical-Description & Contact Scan (`HG-1`)

- **Scope:** All **`89`** new scenarios (`scenario_title`, `scenario_description`, `highlights.likes`, `highlights.dislikes`, `district`) + all `13` Markdown files in `plans/reports/handoff4/*.md` (excluding this newly created report).
- **API response schema check (`GET /v1/scenarios?limit=200&offset=0`):** keys = `['aspects', 'business_name', 'category', 'created_at', 'district', 'highlights', 'highlights.dislikes', 'highlights.likes', 'id', 'journey_stages', 'location', 'quality_score', 'rating_avg', 'scenario_description', 'scenario_title', 'sentiment', 'source', 'updated_at']` — **zero** author/PII keys.
- **Contacts / URLs / `@handles` in 89 scenarios:**
  - True emails / phone numbers / URLs / `@handles`: **`0`**.
  - `4` regex hits (`013300.000`, `013200.000`) inspected verbatim and confirmed as JSON Unicode-escape regex artifacts from en-dash `"\u2013"` immediately preceding price amounts (`200.000\u2013300.000đ`, `50.000\u2013200.000đ`, `150.000\u2013200.000đ`, `180.000\u2013200.000đ`).
- **Contacts / URLs / `@handles` in `plans/reports/handoff4/*.md`:**
  - True personal phones / emails / `@handles` / unauthorized URLs: **`0`**.
  - All regex hits confirmed benign: run ID (`20261231-01`), Google Maps coordinates/ftid URLs (`@lat,lon`, `0x...`), and scenario ID (`scn_40921b8474794040`).
- **Proper-noun & owner-greeting name cross-check across 89 scenarios:**
  - True-capitalized mid-sentence scan + role/honorific regex + cross-check of extracted `owner_response` greeting names against same-business scenario text: **`0` reviewer, staff, owner, manager, singer, or celebrity names leaked**.
  - Flagged tokens manually audited against linked reviews:
    - `Jack Daniel's Honey` (`scn_f7f1d4e4bfe24a8c`) — whiskey brand (matches `rev_3ff2eb49541d4cf3`).
    - `San Miguel` (`scn_5db7f7b420d94b22`) — beer brand (matches `rev_d4191d9280cf4a21`).
    - `Wayu secreto` (`scn_a275ec469d524749`) — pork dish (minor spelling typo vs `Wayuu secreto` in `rev_f0546bb1f60c44ce` → `DEF-V3-04`).
    - `Sweet as her` (`scn_0a71e5b3d45940f0`), `Love is Blue` (`scn_7cfe30b99e414c6a`), `Sắc Màu` (`scn_86e9a09555fc4625`) — cocktail/mocktail names.
    - `Quan Thoại`, `Quảng Đông`, `Tagalog`, `Bisaya`, `Reopening party`, venue/district/brand/genre/currency names — all benign.
    - Owner-greeting cross-check matches (`Hai`, `Cho`, `đón`, `đánh`, `ăn`, `Daniel`) — all ordinary Vietnamese words or `Jack Daniel's Honey`.
- **Identifiable physical descriptions across 89 scenarios:** **`0` violations**.
  - Keyword matches manually verified benign: `dây buộc tóc` (restroom amenity), `áo khoác` (left-behind jacket), `áo dài truyền thống` (general uniform in 2023), `quần ngắn` (dress code), `quần áo` (smoke smell), `áo khách` (cockroach falling on shirt), `bác bảo vệ` (generic role), `decor xinh` / `nhân viên dễ thương` (generic non-identifying praise), `ban nhạc lớn tuổi` (aggregate band description), nationality terms (`khách Hàn`, `khách Nhật`, `khách Việt`, `đội ngũ người Philippines`) describing demographics/language without identifying an individual.

---

## 3. Check 3 — Visual Inspection of All 24 Swagger UI Screenshots (`A4`, `HG-4`)

Directory: `/Users/apple/Artifacts/fnb-scenario-api/handoff4/screenshots/` (**`24` PNGs**: `2` merged + `11` per-venue `/scenarios` + `11` per-venue `/summary`). Every PNG was opened directly with `read_file`; because the `11` full-page `/summary` PNGs are very tall (`2768×8866` to `2768×17346`), high-resolution top/footer/header crops were also generated in scratch and inspected with `read_file` to verify every digit of `business_id`, `business_name`, `district`, `total_reviews`, `scenario_count`, `content-length`, and `HTTP 200` against live `:8765` GET responses.

| # | PNG Filename | Dims (px) | File (B) | HTTP | `content-length` (PNG / Live GET) | Visible Target / Key Fields | UTF-8 VI | Visual Verdict |
|---:|---|---|---:|:-:|---|---|---|---|
| M1 | `h4_all_live_music_bar_scenarios_swagger.png` | `2880×2000` | `390,860` | `200` | `286157 / 286157` | `category_code=gcid:live_music_bar&limit=200` (`127` live); shows 1st item `scn_4071984c1a444111` (C Bar) | Crisp | PASS (`DEF-V3-03` minor) |
| M2 | `h4_all_scenarios_total_swagger.png` | `2880×2000` | `377,736` | `200` | `310232 / 310232` | `limit=200&offset=0` (`140` live); shows 1st item `scn_4071984c1a444111` (C Bar) | Crisp | PASS (`DEF-V3-03` minor) |
| 01a | `h4_01_phong_tra_vung_oi_mo_ra_scenarios_swagger.png` | `2880×2000` | `384,178` | `200` | `31100 / 31100` | `ChIJrydL4UQvdTERVpLsRU7G2Yo` · Phòng trà Vừng ơi mở ra · Xuân Hòa · `scn_1999bbb7533b463e` | Crisp | PASS |
| 01b | `h4_01_phong_tra_vung_oi_mo_ra_summary_swagger.png` | `2768×15306` | `2,242,621` | `200` | `4667 / 4667` | `ChIJrydL4UQvdTERVpLsRU7G2Yo` · `total=377` · `scenario_count=13` | Crisp (crop) | PASS (`DEF-V3-02` minor) |
| 02a | `h4_02_mz_club_live_music_scenarios_swagger.png` | `2880×2000` | `390,931` | `200` | `27403 / 27403` | `ChIJzfA75jwvdTERNtCH4CU0HIA` · MZ Club - Live Music · Bến Thành · `scn_efea12427643421b` | Crisp | PASS |
| 02b | `h4_02_mz_club_live_music_summary_swagger.png` | `2768×15522` | `2,135,182` | `200` | `3847 / 3847` | `ChIJzfA75jwvdTERNtCH4CU0HIA` · `total=298` · `scenario_count=12` | Crisp (crop) | PASS (`DEF-V3-02` minor) |
| 03a | `h4_03_ben_thanh_music_lounge_scenarios_swagger.png` | `2880×2000` | `399,071` | `200` | `34133 / 34133` | `ChIJ86SLou0vdTER8ScdhpwGUDc` · Bến Thành Music Lounge · Sài Gòn · `scn_8612b2482c324091` | Crisp | PASS |
| 03b | `h4_03_ben_thanh_music_lounge_summary_swagger.png` | `2768×15394` | `2,141,936` | `200` | `3963 / 3963` | `ChIJ86SLou0vdTER8ScdhpwGUDc` · `total=200` · `scenario_count=14` | Crisp (crop) | PASS (`DEF-V3-02` minor) |
| 04a | `h4_04_blue_monkey_bar_saigon_scenarios_swagger.png` | `2880×2000` | `374,420` | `200` | `6723 / 6723` | `ChIJL529z7UndTER2pKWcTPXdRg` · Blue Monkey Bar Saigon · An Khánh · `scn_b9552a3f36874eb0` | Crisp | PASS |
| 04b | `h4_04_blue_monkey_bar_saigon_summary_swagger.png` | `2768×12482` | `1,709,177` | `200` | `2512 / 2512` | `ChIJL529z7UndTER2pKWcTPXdRg` · `total=57` · `scenario_count=3` | Crisp (crop) | PASS (`DEF-V3-02` minor) |
| 05a | `h4_05_mikeys_rock_city_scenarios_swagger.png` | `2880×2000` | `402,791` | `200` | `19991 / 19991` | `ChIJgbmqORqrNTERlxd9HTk5Acc` · MIKEY'S ROCK CITY... · Tây Hồ · `scn_ae672e96a3fa450d` | Crisp | PASS |
| 05b | `h4_05_mikeys_rock_city_summary_swagger.png` | `2768×15842` | `2,133,385` | `200` | `3777 / 3777` | `ChIJgbmqORqrNTERlxd9HTk5Acc` · `total=196` · `scenario_count=9` | Crisp (crop) | PASS (`DEF-V3-02` minor) |
| 06a | `h4_06_middle_cafe_scenarios_swagger.png` | `2880×2000` | `377,780` | `200` | `20180 / 20180` | `ChIJuaPNwrmrNTERtTXlW9WDkRw` · MIDDLE CAFE - LIVEMUSIC BAR · Hoàn Kiếm · `scn_92b7254793e7417e` | Crisp | PASS |
| 06b | `h4_06_middle_cafe_summary_swagger.png` | `2768×13762` | `1,856,644` | `200` | `2928 / 2928` | `ChIJuaPNwrmrNTERtTXlW9WDkRw` · `total=195` · `scenario_count=9` | Crisp (crop) | PASS (`DEF-V3-02` minor) |
| 07a | `h4_07_angela_hanoi_scenarios_swagger.png` | `2880×2000` | `366,157` | `200` | `4349 / 4349` | `ChIJMSax9XqrNTERcpcUMwHFfNo` · Angela Hanoi... · Ngọc Hà · `scn_43a05f68cc5b49b3` | Crisp | PASS |
| 07b | `h4_07_angela_hanoi_summary_swagger.png` | `2768×12354` | `1,709,158` | `200` | `2526 / 2526` | `ChIJMSax9XqrNTERcpcUMwHFfNo` · `total=55` · `scenario_count=2` | Crisp (crop) | PASS (`DEF-V3-02` minor) |
| 08a | `h4_08_son_ca_music_cafe_scenarios_swagger.png` | `2880×2000` | `237,031` | `200` | `2 / 2` | `ChIJCfLRX6RTNDERnrITwqSSIx8` · `[]` (honest 0 accepted) | N/A (empty) | PASS |
| 08b | `h4_08_son_ca_music_cafe_summary_swagger.png` | `2768×8866` | `1,291,943` | `200` | `1332 / 1332` | `ChIJCfLRX6RTNDERnrITwqSSIx8` · `total=1` · `scenario_count=0` | Crisp (crop) | PASS (`DEF-V3-02` minor) |
| 09a | `h4_09_the_1920s_lounge_scenarios_swagger.png` | `2880×2000` | `384,369` | `200` | `33581 / 33581` | `ChIJp5h-DjMYQjERTMBHOnlub0o` · The 1920's Lounge · Hải Châu · `scn_24cbe5823dc244e2` | Crisp | PASS |
| 09b | `h4_09_the_1920s_lounge_summary_swagger.png` | `2768×17346` | `2,420,039` | `200` | `4957 / 4957` | `ChIJp5h-DjMYQjERTMBHOnlub0o` · `total=3156` · `scenario_count=14` | Crisp (crop) | PASS (`DEF-V3-02` minor) |
| 10a | `h4_10_c_bar_scenarios_swagger.png` | `2880×2000` | `390,128` | `200` | `27366 / 27366` | `ChIJh8C0GlYXQjERhjmDp-ik-Uc` · C Bar · Ngũ Hành Sơn · `scn_4071984c1a444111` | Crisp | PASS |
| 10b | `h4_10_c_bar_summary_swagger.png` | `2768×14850` | `2,081,885` | `200` | `3731 / 3731` | `ChIJh8C0GlYXQjERhjmDp-ik-Uc` · `total=446` · `scenario_count=13` | Crisp (crop) | PASS (`DEF-V3-02` minor) |
| 11a | `h4_11_phong_tra_lang_du_scenarios_swagger.png` | `2880×2000` | `238,146` | `200` | `2 / 2` | `ChIJGe5uEQAZQjERMlkZKL3-XcI` · `[]` (honest 0 accepted) | N/A (empty) | PASS |
| 11b | `h4_11_phong_tra_lang_du_summary_swagger.png` | `2768×9570` | `1,367,908` | `200` | `1555 / 1555` | `ChIJGe5uEQAZQjERMlkZKL3-XcI` · `total=7` · `scenario_count=0` | Crisp (crop) | PASS (`DEF-V3-02` minor) |

**All `24/24` PNGs match live `:8765` `HTTP 200` `content-length` byte-for-byte; zero errors, zero clipping of live JSON response bodies, zero wrong venues, zero PII visible.**

---

## 4. Check 4 — Independent Rubric Scorecard (`plans/rubric-scenario-api-live-music-bar.md`)

**Scoring formula:** `(Bậc / 4) × Trọng số`. **Pass threshold:** Total `>= 75/100`, `4/4` Hard Gates `ĐẠT`, and no criterion at `Bậc 1`.
**Calibration notes applied independently from DB/API/PNG evidence:**
- **`HG-2` footnote (`*`):** V3 verified `208/208` `scenario_reviews` link strictly to the matching `business_id` with `filter_status='accepted'` and `is_synthesized` matches link count (`0` mismatches); full verbatim fact parity against linked review text belongs to Checker 2 (`V2`).
- **`HG-3` footnote (`†`):** V3 verified `alembic_version = 0005_review_enrichment_v2`, `PRAGMA integrity_check = ok`, `PRAGMA foreign_key_check = []`, and `11/11` pass-2 dedupe JSONs reporting `0/0/0/N`. Uncached `pytest` belongs to Checker 1 (`V1`).
- **`C1` strict calibration vs *Workshop* exemplar:** *The Workshop Coffee* (`476/476` translated, `1,908` `en`/rejected `pending`, `open quarantine = 0`) is calibrated at **Bậc 3 (`15.0`)**. All 11 new venues also retain `en`/`mixed` `accepted` rows as `pending` (`text_vi=null`, `0` non-EN/non-mixed foreign rows left untranslated), and `02/05/09` retain raw `owner_response` greetings/business contacts in Layer 1 (and `09` exported `4,341/4,342`), so V3 independently scores **Bậc 3 (`15.0`)** across all 11 venues rather than promoting `02/09/10` to Bậc 4.
- **`C3` & `C4` thresholds:** strictly enforced (`>= 12` scns + `9–10` stages + `>= 8` aspects for C3 Bậc 4; `q_avg >= 65` AND `>= 2` links/scn for C4 Bậc 3; `< 5` scns = C3 Bậc 1).
- **`C5`:** venues `01..07, 09, 10` receive **Bậc 4 (`15.0`)** (both `/scenarios` and `/summary` PNGs verified + `SUMMARY.md` side-by-side table + `manifest.json` sealed); `08` and `11` receive **Bậc 3 (`11.25`)** (empty `[]` `/scenarios` and `08` empty `sub_ratings_avg` due to single short review).

| # | Venue (`City`) | `HG-1` | `HG-2*` | `HG-3†` | `HG-4` | C1 (`/20`) | C2 (`/15`) | C3 (`/25`) | C4 (`/25`) | C5 (`/15`) | Total (`/100`) | Verdict | Builder Delta (`max \|Δ\|`) |
|---:|---|:-:|:-:|:-:|:-:|---:|---:|---:|---:|---:|---:|---|---|
| 01 | Phòng trà Vừng ơi mở ra (`HCM`) | ĐẠT | ĐẠT* | ĐẠT† | ĐẠT | `15.0` (B3) | `15.0` (B4) | `25.0` (B4) | `12.5` (B2) | `15.0` (B4) | **`82.50`** | **PASS** | `0` bậc |
| 02 | MZ Club - Live Music (`HCM`) | ĐẠT | ĐẠT* | ĐẠT† | ĐẠT | `15.0` (B3) | `15.0` (B4) | `25.0` (B4) | `12.5` (B2) | `15.0` (B4) | **`82.50`** | **PASS** | `-1` bậc on C1 (`B3` vs `B4`) |
| 03 | Bến Thành Music Lounge (`HCM`) | ĐẠT | ĐẠT* | ĐẠT† | ĐẠT | `15.0` (B3) | `15.0` (B4) | `25.0` (B4) | `12.5` (B2) | `15.0` (B4) | **`82.50`** | **PASS** | `0` bậc |
| 04 | Blue Monkey Bar Saigon (`HCM`) | ĐẠT | ĐẠT* | ĐẠT† | ĐẠT | `15.0` (B3) | `15.0` (B4) | `6.25` (B1) | `12.5` (B2) | `15.0` (B4) | **`63.75`** | **FAIL** *(data-limited: 3 acc)* | `0` bậc |
| 05 | MIKEY'S ROCK CITY (`HAN`) | ĐẠT | ĐẠT* | ĐẠT† | ĐẠT | `15.0` (B3) | `15.0` (B4) | `18.75` (B3) | `12.5` (B2) | `15.0` (B4) | **`76.25`** | **PASS** | `0` bậc |
| 06 | MIDDLE CAFE - LIVEMUSIC BAR (`HAN`) | ĐẠT | ĐẠT* | ĐẠT† | ĐẠT | `15.0` (B3) | `15.0` (B4) | `18.75` (B3) | `12.5` (B2) | `15.0` (B4) | **`76.25`** | **PASS** | `0` bậc |
| 07 | Angela Hanoi (`HAN`) | ĐẠT | ĐẠT* | ĐẠT† | ĐẠT | `15.0` (B3) | `15.0` (B4) | `6.25` (B1) | `12.5` (B2) | `15.0` (B4) | **`63.75`** | **FAIL** *(data-limited: 2 acc)* | `0` bậc |
| 08 | Son Ca Music Cafe (`HAN`) | ĐẠT | N/A (0) | ĐẠT† | ĐẠT | `15.0` (B3) | `15.0` (B4) | `6.25` (B1) | `6.25` (B1) | `11.25` (B3) | **`53.75`** | **FAIL** *(data-limited: 0 acc)* | `0` bậc |
| 09 | The 1920's Lounge (`DAD`) | ĐẠT | ĐẠT* | ĐẠT† | ĐẠT | `15.0` (B3) | `15.0` (B4) | `25.0` (B4) | `18.75` (B3) | `15.0` (B4) | **`88.75`** | **PASS** | `-1` bậc on C1 (`B3` vs `B4`) |
| 10 | C Bar (`DAD`) | ĐẠT | ĐẠT* | ĐẠT† | ĐẠT | `15.0` (B3) | `15.0` (B4) | `25.0` (B4) | `12.5` (B2) | `15.0` (B4) | **`82.50`** | **PASS** | `-1` bậc on C1 (`B3` vs `B4`) |
| 11 | Phòng trà Lãng Du (`DAD`) | ĐẠT | N/A (0) | ĐẠT† | ĐẠT | `15.0` (B3) | `15.0` (B4) | `6.25` (B1) | `6.25` (B1) | `11.25` (B3) | **`53.75`** | **FAIL** *(data-limited: 0 acc)* | `0` bậc |

- **Builder-Delta Calibration Flag (`> 1` level):** **`0` flags**! Maximum divergence across all `44` scored criterion pairs (`C1..C4 × 11`) is `1` level (`-1` on `C1` for `02, 09, 10`). Note `C5` had no builder draft score (`Chờ screenshot A4`).
- **Honest notes for data-limited venues:**
  - `04` (*Blue Monkey Bar Saigon*, `57` L1 / `3` accepted, `q_avg=64.67`, `3/3` include `owner_response`): genuinely `3` reviews passed `min_score=50`; threshold not lowered, `3` truthful `1:1` scenarios authored (`1/1/1`), next highest rejected review scored `47`.
  - `07` (*Angela Hanoi*, `55` L1 / `2` accepted, `q_avg=55.50`): genuinely `2` reviews passed `min_score=50` (both translated from KO); no accepted review mentions `music_acoustic`; next highest rejected review scored `49`.
  - `08` (*Son Ca Music Cafe*, `1` L1 / `0` accepted): only `1` text review (`"Đồ uống ngon"`, `score=19`, `HG-REV-02`); correctly authored `0` scenarios.
  - `11` (*Phòng trà Lãng Du*, `7` L1 / `0` accepted): all `7` short Vietnamese reviews failed `HG-REV-02` (`max score=21`); correctly authored `0` scenarios.

---

## 5. Defects List (`critical | major | minor`)

- **Critical:** `0`
- **Major:** `0`
- **Minor (`4`):**
  1. **`DEF-V3-01` (Layer 1 Privacy Hygiene):** Raw `owner_response.text` preserved verbatim inside clean JSONs and Layer 1 `raw_reviews.owner_response_json` (outside Git) contains public reviewer greeting names on `02`, `05`, and `09`, plus MZ Club's public hotline (`5` replies) and public Facebook URLs (`02`: `1`, `05`: `1`) in non-accepted rows. Not exposed by `GET /v1/scenarios` and not an author metadata leak, but if Layer 1 `/v1/raw-reviews` is ever shared externally, add an optional `owner_response` name/contact scrubber.
  2. **`DEF-V3-02` (Visual Ergonomics — Tall `/summary` PNGs):** All `11` full-page `/summary` PNGs are `2768×8866` to `2768×17346` px, so single-view previews downscale text and require zooming/cropping to inspect JSON fields. Future captures can add cropped viewport top+bottom summary shots alongside full-page captures.
  3. **`DEF-V3-03` (Visual Proof — Merged List View):** Both merged PNGs (`h4_all_live_music_bar_scenarios_swagger.png`, `h4_all_scenarios_total_swagger.png`) clearly confirm `HTTP 200` and distinct `content-length` (`286157` vs `310232`), but the fixed Swagger JSON viewport displays only the 1st item (`scn_4071984c1a444111`, C Bar) rather than visibly showing multiple venues or total array counts (`127` / `140`).
  4. **`DEF-V3-04` (Minor Dish Spelling):** `scn_a275ec469d524749` (*MZ Club*) writes `Wayu secreto` whereas linked review `rev_f0546bb1f60c44ce` spells `Wayuu secreto`. Harmless single-letter typo; straightforward `PATCH` polish if builder runs a fix pass.

---

## 6. What Could NOT Be Verified (Delegated / Out of Scope for `V3`)

1. **Full verbatim fact parity** of all `89` scenario claims against linked `raw_review_ids` and translation spot-checks (`>= 3` foreign reviews/venue) — owned by **Checker 2 (`V2`)**.
2. **Uncached `uv run pytest -v --cache-clear`**, backup DB SHA-256 verification, baseline `51`-scenario diff, and per-business `git log` / commit-count audit — owned by **Checker 1 (`V1`)**.
3. **Live Google Maps GBP re-check** (`Live music bar` primary category and open status) — performed by discovery `browser` subagent prior to ingest; V3 did not reopen live Maps.
4. **Handoff 3 / Workshop baseline PII scan** — V3 scanned the `11` new handoff4 venues (`89` scenarios, `4,988` clean JSON reviews); pre-existing `51` baseline scenarios were not re-audited.
5. **Re-running full `artifact_seal.py verify /Users/apple/Artifacts`** across unrelated heavy folders — V3 verified all `137` manifest entries covering `fnb-scenario-api/handoff4` and `fnb_scenarios_combined.db` directly against disk SHA-256 (`0` mismatches).

## 7. Verdict

**`PASS (bounded)`** — `HG-1` (`PASS` for snapshots, Layer 2 scenarios, API response, screenshots, and Git repo boundary), `HG-4` (`PASS` across all `24/24` PNGs), link-level `HG-2` (`208/208` valid), schema/dedupe-level `HG-3` (`ok` / `0005` / `11/11` pass-2 dedupe `0`), zero `critical`/`major` defects, zero `> 1`-level rubric calibration divergences, `7/11` venues `PASS` (`76.25–88.75/100`), and `4/11` venues honestly `FAIL` due to real data scarcity.
