# Verify Report — Checker 2 (`V2-round2`: Fresh Read-Only Re-Verification after Round-1 Fixes)

- **Run ID:** `fnb-scenario-handoff4-20261231-01`
- **Verifier ID:** `V2-round2` (fresh read-only context; builder ≠ verifier; zero edits to code, DB, existing reports, screenshots, or Git; zero commits/pushes; zero killed server PIDs)
- **Date:** `2026-12-31` (`2027-01-01` `+0700`)
- **Commit audited:** `HEAD = 8817697a7792c8ac39aff248597b44787339b74b` (`12` local commits ahead of `origin/main = a5401d3a5abd09491711589545801ec7526e40fe`)
- **DBs audited (`?mode=ro` strictly):**
  - Live: `/Users/apple/Artifacts/fnb-scenario-api/fnb_scenarios_combined.db` (`31,158,272` B, SHA-256 `d38a5bbd61b9b4a24990d26273b639d5cc95144d52c3a925de57e3daa66c8336`)
  - Backup: `/Users/apple/Artifacts/fnb-scenario-api/fnb_scenarios_combined_backup_pre_handoff4.db` (`17,088,512` B, SHA-256 `c37db29699127f50cac7a521b991869959914139ad99317bbcd0289a44ebfd18`)
- **Live API audited:** `http://127.0.0.1:8765` (PID `82676` alive; PIDs `1329`, `71211`, `83474` also alive)
- **Verdict:** **`PASS (bounded)`** — `0 critical`, `0 major`, `1 minor` (optional editorial double-parenthetical polish in `D7`). All **`12/12`** Round-1 scenario defects (`D1..D12`), **`DEF-V3-04`** (keep `"Wayu secreto"` verbatim), **`V1-01`**, **`V1-02`**, **`09` `4,341`/`4,342` note**, **`11/11` `SUMMARY.md` SHA-256 hashes**, **`8/8` refreshed Swagger UI PNGs** (byte-exact `HTTP 200` + `read_file` pixel audit), DB integrity/baseline preservation, baseline pin (`12/12`), firewall (`AGENT_OK`), and manifest subset seal (`335/335`, `0` mismatches) are independently verified.

---

## 1. FACT Ledger — Defects Found in Round 2

| ID | Severity | Location | Exact Evidence | Action |
|---|---|---|---|---|
| `R2-01` | `minor` | `10` `scn_59639179b3014b14` (`D7`) | Consecutive parentheticals in `scenario_description`: `"...từ nhà hàng nơi khu lounge đặt bên trong (theo đánh giá 2023) (chỉ có món khai vị ít đa dạng)."` Factually accurate; minor style awkwardness only. | Optional future polish (merge into one parenthetical); no Round-3 block needed. |

*(Zero `critical`, zero `major` defects. Note for close-out housekeeping only: `plans/reports/handoff4/SUMMARY.md:77` still reads `Pending fresh read-only V2-round2 audit`, as expected prior to this report landing; parent may leave or update upon sign-off.)*

---

## 2. `D1..D12` Closure Matrix + `DEF-V3-04` Decision (`?mode=ro` + Live `:8765` + Export Parity)

- Exact set of scenarios with `updated_at >= '2026-12-31 17:00:00'` in live DB: **exactly `12`** (`17:03:20.776015..17:03:20.839014`), matching `D1..D12` 1-to-1.
- Live `GET /v1/scenarios/{id}` matches DB verbatim (`id`, `scenario_title`, `scenario_description`, `sentiment`, `rating_avg`, `quality_score`, `highlights.likes`, `highlights.dislikes`): **`13/13`** (`D1..D12` + `DEF-V3-04`).
- Combined export `h4_combined_scenarios_export.json` (`total_scenarios=140`, `live_music_bar_scenarios=127`) matches DB verbatim: **`13/13`**.
- Quick PII/contact regex (`email`, `url`, `phone`, `@handle`) across all `13` scenarios: **`0` hits**. Quantifier scan: **`0` hits** on `D1..D12` (1 colloquial hit `"ăn luôn"` on `DEF-V3-04`). Raw-review personal names (staff, owner, singer, reviewer) remain excluded from all `13` scenarios.

| ID | `scenario_id` (Venue) | Patched Verbatim Evidence (`DESC` / `TITLE` / `HL`) | Linked Source Evidence (`?mode=ro`) | Status |
|---|---|---|---|---|
| `D1` | `scn_99653a320b324d69` (`01`) | `DESC` & `LIKES[1]`: `"rượu pha chế 150.000–200.000đ"` | `rev_499d774351a148e5` (`2026-11-28`): `"Các loại rượu pha chế từ 150K đến 200K."` | **CLOSED** |
| `D2` | `scn_56fa2c3960ae4bd0` (`03`) | `DISL[0]`: `"(tổng hóa đơn 3,6 triệu gồm 2 vé/nước/VAT/phí phục vụ, 12/2024)"` | `rev_b58ff5c670804ca0` (`2024-12-12`): `"Tôi mua 2 vé, tổng là 3tr2, thêm 2 ly nước + thuế VAT + service charge = 3tr6."` | **CLOSED** |
| `D3` | `scn_8612b2482c324091` (`03`) | `TITLE`: `"Ngồi gần loa trong không gian nhà hát thu nhỏ, phụ thu/vé 120k–300k (2023–2024) và lưu ý ghế tựa"` (`"sát sân khấu"` removed) | `rev_e7240ea24f954a06` (`"Ngồi gần loa"`, `"vé 300k"`, `"Ghế tựa ngắn"`), `rev_d12ecac17a85441e` (`"phụ thu 120k"`), `rev_3fd8aa2441354474` (`"không gian nhà hát"`, `"view toàn cảnh"`). Visible live in refreshed PNG `03`. | **CLOSED** |
| `D4` | `scn_00e80ac9962c4274` (`05`) | `DESC`: `"Hai trong ba bài (19/05/2025 và 10/09/2025) có chủ quán phản hồi cảm ơn ngày 13/09/2026."` | `rev_335a4984ea2341c5` (`2025-05-19`, `replied_at: 2026-09-13T18:37:12+00:00`), `rev_4b81d3bff57c4e35` (`2025-05-30`, no `owner_response_json`), `rev_a2a46c2fbfe7417d` (`2025-09-10`, `replied_at: 2026-09-13T18:24:44+00:00`). | **CLOSED** |
| `D5` | `scn_5db7f7b420d94b22` (`05`) | `DESC` & `DISL[0]`: `"200.000++ (gốc ghi \"200,00++\")"` | `rev_d4191d9280cf4a21` (`2026-12-11`): `"pay 200,00++ to get in"`, `"San Miguel for 69,000 ++"`, attr `"₫300–400K"`. | **CLOSED** |
| `D6` | `scn_9a6706ec377b443f` (`06`) | `DESC`: `"Ba đánh giá 5 sao (1–3/2024)"` | Linked dates: `2024-01-11`, `2024-01-27`, `2024-03-28`. | **CLOSED** |
| `D7` | `scn_59639179b3014b14` (`10`) | `DESC`: `"từ nhà hàng nơi khu lounge đặt bên trong (theo đánh giá 2023) (chỉ có món khai vị ít đa dạng)."` (`"kế bên"` removed) | `rev_7c78f5b14fcc4cca` (`2023-07-09`): `"This lounge is inside a restaurant and they don’t serve food from the restaurant?"` | **CLOSED** *(see `R2-01`)* |
| `D8` | `scn_a914670267044bb8` (`10`) | `TITLE`: `"...nhưng tiêu âm ồn khó trò chuyện và khó đậu xe"` (`"khu gần sân khấu"` removed) | `rev_36a74e02f05b448b` (`"accoustics are bad so the live music is extremely loud"`), `rev_965d9e17d6db4dd4` (`"tự tìm (hơi khó)"`). | **CLOSED** |
| `D9` | `scn_41d86f432644405d` (`01`) | `DESC`: `"đứng ở cửa chờ tối đa 10 phút"` | `rev_2caf43900f934fa5`: `ORIG` `"đứng ở cửa 1 hồi lâu"`, `ATTR` `"wait_time": "Up to 10 min"`. | **CLOSED** |
| `D10` | `scn_05802ccc0f9b4d2e` (`02`) | `DESC`: `"cảm ơn và cam kết cố gắng cải thiện"` | `rev_f2eca91c7f7641dd` `OWN 2025-09-17`: `"We will do our best to prepare a better atmosphere and service"`. | **CLOSED** |
| `D11` | `scn_3a85721debfd47be` (`03`) | `DESC`: `"đã gọi 2 ly coca và bắp, đồng thời lịch sự gọi thêm 1 phần nước, vẫn bị nhắc gọi thêm phần nữa..."` | `rev_71867bd518a54404` (`2023-10-13`): `"Mình có mua 2 ly coca cho tụi nhỏ và bắp... Mình cũng lịch sự gọi 1 phần nước."` | **CLOSED** |
| `D12` | `scn_d1229d27acd54e69` (`01`) | `TITLE`, `DESC`, `LIKES[0]`: `"(US, Pháp, Hoa)"` / `"(nhạc US, Hoa, Pháp)"` | `rev_c561cc9dd81c44a3` (`2024-03-03`): `"có nhạc US, có nhạc Hoa, nhạc Pháp"`. | **CLOSED** |
| `DEF-V3-04` | `scn_a275ec469d524749` (`02`) | Kept `"thịt Wayu secreto"` verbatim (`DESC` & `LIKES[0]`) | `rev_f0546bb1f60c44ce` (`other/es`): **`text_original`**: `"Comimos secreto de Wayu al punto, que estaba delicioso."` · `text_en` (MT): `"Wayuu secreto"` · `text_vi`: `"thịt Wayu secreto chín vừa"`. | **VERIFIED — KEEP VERBATIM** *(correct)* |

*Note on `DEF-V3-04`:* `"Wayuu"` appears only in Google's machine `text_en` translation; the reviewer's Spanish `text_original` literally reads `"secreto de Wayu"` (single `u`). Keeping `"Wayu secreto"` verbatim obeys strict `HG-2` source-text fidelity rather than silently rewriting to `"Wayuu"` (or guessing `"Wagyu"`).

---

## 3. DB Integrity, Baseline Preservation & Live API Parity (`?mode=ro`)

- **Backup & Live Integrity:**
  - `backup`: `PRAGMA integrity_check = [('ok',)]`, `PRAGMA foreign_key_check = []`.
  - `live`: `PRAGMA integrity_check = [('ok',)]`, `PRAGMA foreign_key_check = []`.
  - `alembic_version`: `['0005_review_enrichment_v2']`.
  - `ingestion_quarantine`: `[('resolved', 1646)]` (**`0` open**).
- **Final Counts:** `categories=533`, `raw_reviews=11,478`, `scenarios=140` (`127` `gcid:live_music_bar` via `primary_category_code`), `scenario_reviews=344`, `distinct_raw_biz=15`, `distinct_scn_biz=13`.
- **Link & Schema Integrity:** `mismatches=0`, `cross_biz=0`, `non_acc=0`, `dup_links=0`, `orphan=0`, `place_mismatch=0`, `synth_bad=0`.
- **Baseline Row-by-Row Preservation (backup → live):**
  - `scenarios`: `51 → 140` (`missing=0, modified=0, added=89`)
  - `raw_reviews`: `6,490 → 11,478` (`missing=0, modified=0, added=4,988`)
  - `scenario_reviews`: `136 → 344` (`missing=0, modified=0, added=208`)
  - `categories` (`pk=['category_code']`): `533 → 533` (`missing=0, modified=0, added=0`)
  - `ingestion_quarantine` (`pk=['id']`): `802 → 1,646` (`missing=0, modified=0, added=844`)
  - `alembic_version` (`pk=['version_num']`): `1 → 1` (`missing=0, modified=0, added=0`)
  - `source_category_mappings` (`pk=['id']`): `1,115 → 1,115` (`missing=0, modified=1, added=0`; only `pk=(12,)` `gcid:live_music_bar`: `review_count 3752 → 8740` `+4,988`, `updated_at 2026-12-30 12:33:15.686203 → 2026-12-31 16:50:36.809707`)
- **Live HTTP API Check (`:8765`):**
  - `GET /health` → `200 {'status': 'ok', 'service': 'fnb-scenario-api', 'version': '0.1.0'}`
  - `GET /v1/scenarios?limit=200&offset=0` → `200`, `len=140`, `content-length=310438` (exact byte match)
  - `GET /v1/scenarios?category_code=gcid:live_music_bar&limit=200&offset=0` → `200`, `len=127`, `content-length=286363` (exact byte match)
  - All `5` unchanged per-venue `/v1/scenarios` endpoints (`04=6723`, `07=4349`, `08=2`, `09=33581`, `11=2`) also match Round-1 `V3` `content-length` byte-for-byte.

---

## 4. Refreshed Swagger UI Screenshots (`8/8` `HTTP 200` + `read_file` High-Res Pixel Audit)

All `8` refreshed PNGs under `/Users/apple/Artifacts/fnb-scenario-api/handoff4/screenshots/` were inspected directly via `read_file` (`MediaResolution="high"`) and cross-checked against live `GET` `content-length` and `SUMMARY.md` SHA-256 digests (`8/8` match).

| # | PNG Filename | Live `GET` `bytes` / PNG `content-length` | `date` Header (GMT) | Visible Venue / ID / Body Check | UTF-8 VI / PII | Verdict |
|---:|---|---|---|---|---|---|
| M1 | `h4_all_live_music_bar_scenarios_swagger.png` | `286363 / 286363` (`HTTP 200`) | `17:03:33` | `category_code=gcid%3Alive_music_bar&limit=200&offset=0` · `scn_4071984c1a444111` (C Bar, DAD, Ngũ Hành Sơn) | Crisp / None | **PASS** |
| M2 | `h4_all_scenarios_total_swagger.png` | `310438 / 310438` (`HTTP 200`) | `17:03:36` | `limit=200&offset=0` · `scn_4071984c1a444111` (C Bar, DAD, Ngũ Hành Sơn) | Crisp / None | **PASS** |
| 01 | `h4_01_phong_tra_vung_oi_mo_ra_scenarios_swagger.png` | `31104 / 31104` (`HTTP 200`) | `17:03:39` | `ChIJrydL4UQvdTERVpLsRU7G2Yo` · Phòng trà Vừng ơi mở ra (HCM, Xuân Hòa) · `scn_1999bbb7533b463e` | Crisp / None | **PASS** |
| 02 | `h4_02_mz_club_live_music_scenarios_swagger.png` | `27419 / 27419` (`HTTP 200`) | `17:03:41` | `ChIJzfA75jwvdTERNtCH4CU0HIA` · MZ Club - Live Music (HCM, Bến Thành) · `scn_efea12427643421b` | Crisp / None | **PASS** |
| 03 | `h4_03_ben_thanh_music_lounge_scenarios_swagger.png` | `34228 / 34228` (`HTTP 200`) | `17:03:44` | `ChIJ86SLou0vdTER8ScdhpwGUDc` · Bến Thành Music Lounge (HCM, Sài Gòn) · `scn_8612b2482c324091` (patched `D3` title visibly confirmed!) | Crisp / None | **PASS** |
| 05 | `h4_05_mikeys_rock_city_scenarios_swagger.png` | `20032 / 20032` (`HTTP 200`) | `17:03:46` | `ChIJgbmqORqrNTERlxd9HTk5Acc` · MIKEY'S ROCK CITY... (HAN, Tây Hồ) · `scn_ae672e96a3fa450d` | Crisp / None | **PASS** |
| 06 | `h4_06_middle_cafe_scenarios_swagger.png` | `20179 / 20179` (`HTTP 200`) | `17:03:49` | `ChIJuaPNwrmrNTERtTXlW9WDkRw` · MIDDLE CAFE - LIVEMUSIC BAR (HAN, Hoàn Kiếm) · `scn_92b7254793e7417e` | Crisp / None | **PASS** |
| 10 | `h4_10_c_bar_scenarios_swagger.png` | `27417 / 27417` (`HTTP 200`) | `17:03:51` | `ChIJh8C0GlYXQjERhjmDp-ik-Uc` · C Bar (DAD, Ngũ Hành Sơn) · `scn_4071984c1a444111` | Crisp / None | **PASS** |

*Note:* All 8 timestamps (`17:03:33..17:03:51 GMT`, `Thu, 31 Dec 2026`) occur strictly after DB patch `updated_at` (`17:03:20 UTC`), confirming fresh live renders from `uvicorn`.

---

## 5. Docs, Git, Baseline Pin, Public Firewall & Artifact Seal Subset

| Check | Result | Verbatim Evidence |
|---|---|---|
| `V1-01` (`SUMMARY.md` column header) | **CLOSED** | Line 15 reads `Scenarios (neg/mix/pos)`. |
| `V1-02` (`SUMMARY.md` status & backup layout note) | **CLOSED** | Lines 6–10 record pre-run live hash `51c6240e...`, backup hash `c37db296...` with SQLite `.backup` layout explanation, final live DB hash `d38a5bbd...`, and Round-1 fix log. |
| `09` `4,341`/`4,342` delta note | **VERIFIED** | Present in `plans/reports/handoff4/00_discovery_plan.md:16` and `plans/reports/handoff4/SUMMARY.md:25,30`. |
| `SUMMARY.md` SHA-256 table (`11/11`) | **PASS** | `11/11 OK` (`fnb_scenarios_combined.db`, backup DB, `h4_combined_scenarios_export.json`, and all `8` refreshed PNGs match disk sizes & 64-hex SHA-256). |
| `git show --stat 8817697` | **PASS** | Touches only `plans/reports/handoff4/00_discovery_plan.md` (`+2`) and `plans/reports/handoff4/SUMMARY.md` (`+93/-23`). |
| `git log --oneline a5401d3..HEAD` | **PASS** | `COMMIT_COUNT=12` (`0683fd9..8817697`), `origin/main = a5401d3a5abd09491711589545801ec7526e40fe` (`0` pushed). Total changed tracked files: `16`, all strictly under `plans/` (`0` raw/DB/PNG/PII/Handoff-3 overlap). |
| Sibling repos clean | **PASS** | `google-reviews-cli` (`baf0e31`) `dirty=''`; `google-reviews-scraper-pro` (`11bb576`) `dirty=''`. |
| `plans/pin/handoff4-baseline.sha256` | **PASS** | `shasum -a 256 -c` → `12/12 OK`. |
| `public_firewall.py` | **PASS** | `AGENT_OK: Sạch — không thấy lộ mật khẩu/từ khóa cấm trong fnb-scenario-api`. |
| `/Users/apple/Artifacts/manifest.json` subset | **PASS** | `updatedAt: 2026-12-31T17:04:01+00:00`; `fnb-scenario-api/` + `google-reviews-cli/`: `disk_files=335`, `missing_in_manifest=0`, `hash_mismatch=0`, `missing_on_disk=0`. Unsealed macOS metadata files noted separately: `['fnb-scenario-api/.DS_Store', 'google-reviews-cli/.DS_Store']`. |
| Server PIDs alive | **PASS** | `1329` (`http.server 8765`), `71211` (`fnb-supplier-api`), `82676` (`fnb-scenario-api`), `83474` (`fnb-supplier-api`). |

---

## 6. What Could NOT Be Verified (Bounded Scope)

1. Unchanged `77` Handoff 4 scenarios' prose (`V2-round1` audited all `89/89`; `V2-round2` confirmed `51/51` baseline rows byte-identical and only `D1..D12` have `updated_at >= 2026-12-31 17:00:00`, without re-reading the untouched `77` scenarios verbatim).
2. Uncached `uv run pytest -v --cache-clear` was not re-run in Round 2 (no `src/`, `scripts/`, or `tests/` files changed; `V1-round1` recorded `66 passed, 1 warning, 0 skipped`).
3. The `11` `/summary` PNGs and `5` unchanged `/scenarios` PNGs (`04/07/08/09/11`) were not re-opened visually in Round 2 (live API `content-length` for `04/07/08/09/11` IS re-verified byte-exact against `V3-round1`, and all `335` manifest entries match disk).
4. Live Google Maps metadata / Da Nang exhaustiveness / full `844` manual translation reads remain as bounded in Round 1.
5. Original byte-level pre-run live DB file hash (`51c6240e...`) prior to SQLite `.backup` copy (`c37db296...`) cannot be re-hashed retroactively; row-level identity is verified `100%`.

## 7. Verdict

**`PASS (bounded)`** — `0 critical`, `0 major`, `1 minor` (`R2-01` optional editorial double-parenthetical polish in `D7`). Safe to treat Round-1 fixes (`D1..D12`, `DEF-V3-04` keep-verbatim, `V1-01`, `V1-02`, `09` delta note, `8` refreshed PNGs, seal & commit `8817697`) as verified and closed.
