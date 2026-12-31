# Independent Verification Report — Business 12: `CUR8 Music Cafe-Bar`

- **Verifier Role:** Independent Read-Only Checker (`builder ≠ verifier`; zero edits to code, DB, snapshots, or existing reports)
- **Target:** `ChIJrS21qYsvdTER88hCmL5TX0k` (`ftid`: `0x31752f8ba9b52dad:0x495f53be9842c8f3`, `HCM` · `Bến Thành`, `gcid:live_music_bar`)
- **Builder Report Audited:** [12_cur8_music_cafe_bar.md](file:///Users/apple/Products/fnb-scenario-api/plans/reports/handoff4/12_cur8_music_cafe_bar.md)
- **Rubric Applied:** [rubric-scenario-api-live-music-bar.md](file:///Users/apple/Products/fnb-scenario-api/plans/rubric-scenario-api-live-music-bar.md)
- **Scope Bounds:** Read-only audit of SQLite (`mode=ro`), JSON snapshots, raw export, 4 Swagger PNG screenshots, `public_firewall.py`, and `artifact_seal.py verify`. `pytest` and live localhost HTTP requests were **not** re-executed to preserve read-only/sandbox boundaries.

---

## 1. Acceptance IDs & Checks Summary

| ID | Check | Result | Evidence |
|---|---|---|---|
| `CHK-1` | DB Integrity, Counts & No-op Dedupe | **PASS** | `6` exact CUR8 scenarios, `11` unique disjoint links (`0` overlap, all `accepted`, same `business_id`, `Accepted−Linked=∅`, `Linked−Accepted=∅`), `0` open quarantine (`7/7` resolved CUR8; `1,653/1,653` global), `dedupe_pass2 = 0/0/0/153` (`total: 153`), `alembic_version = 0005_review_enrichment_v2`. Combined DB: `16` distinct biz in `raw_reviews` (`14` in `scenarios`), `15` `gcid:live_music_bar` biz, `11,631` `raw_reviews`, `146` `scenarios` (`133` `gcid:live_music_bar`, `13` `gcid:cafe`), `355` `scenario_reviews`. Raw export: `206` (`202×5★`, `4×4★`, `0×1–3★`), `53` empty skipped, `153` L1 (`152×5★`, `1×4★` `rev_78eace0fcb4145b8` `q=36 < 50`). Protobuf `ChIJ` → `ftid` round-trip **exact match**. Clean URL has `ftid`, `0` tracking params. `source_category_mappings` id `12` (`Live music bar` → `gcid:live_music_bar`, `approved`). |
| `CHK-2` | Fact Parity (`HG-2`) | **PASS (bounded)** | All `6` scenarios compared verbatim against all `11` linked `raw_reviews` rows. `0` fabrications, `0` misattributions, `0` wrong dates, `0` cross-scenario bleed. `4` minor wording/aggregation nuances (`m1`–`m4`). |
| `CHK-3` | Translations (`7/7`) | **PASS (bounded)** | `7/7` in `h4_12_translations_vi.json` match DB verbatim (`text_original`, `text_en`, `text_vi`). Accurate meanings (`rev_92b4a4222eb24e0e` even sharper than `text_en`). `3` minor localization nuances (`m5`). |
| `CHK-4` | Zero PII & Repo Hygiene (`HG-1`) | **PASS (bounded)** | `clean.json`: `0` forbidden author PII keys, `0` emails/phones/URLs in review text. DB `raw_reviews` CUR8: `0` real phones/emails/URLs (`2` redacted to `[REDACTED_PHONE]`). Layer 2 (`6` scenarios): `0` reviewer/staff/DJ names (verified against raw authors + accepted-review named persons; `'hai'` hits are strictly the Vietnamese numeral *two*), `0` emails, `0` phones, `0` URLs, `0` `@handles`. `public_firewall.py`: `AGENT_OK`. `artifact_seal.py verify /Users/apple/Artifacts`: `AGENT_OK` (`713/713`). Minor L1 note (`m6`): `clean.json` keeps `2` unredacted venue contact phone numbers inside `owner_response.text` (redacted in DB) and L1 `owner_response` retains reviewer first-name greetings (`141/206` raw). |
| `CHK-5` | Visual Screenshots (`HG-4`) | **PASS (bounded)** | All `4` PNGs inspected via `read_file` (+ 6 zoomed slices of the 11,566 px summary PNG): all `HTTP 200`, `application/json`, `server: uvicorn`, crisp UTF-8 Vietnamese. Exact headers: `scenarios` CUR8 `content-length: 12960` (`17:32:43 GMT`), `summary` CUR8 `content-length: 2748` (`17:33:23 GMT`, `scenario_count: 6`, `total_reviews: 153`, `avg_rating: 4.993`, `CUR8 Music Cafe-Bar`, `gcid:live_music_bar` — every field matches DB), `category_code=gcid:live_music_bar` `content-length: 299322` (`17:32:38 GMT`), all scenarios `content-length: 323397` (`17:32:40 GMT`). Minor note (`m7`): scrollable `<pre>` in `scenarios_swagger.png` truncates visually mid-`scn_185c1aad291e41f4`. |
| `CHK-6` | Artifact SHA-256 Parity | **PASS (bounded)** | All `6` SHA-256 digests listed in builder report match disk bytes; `artifact_seal.py` verifies all `713/713`. Minor note (`m8`): builder report omits `3` of `9` CUR8/H4 files (`h4_12_translations_vi.json`, `h4_all_live_music_bar_scenarios_swagger.png`, `h4_all_scenarios_total_swagger.png`). |

---

## 2. Scenario-by-Scenario Fact Parity (`HG-2`)

| Scenario ID | Sentiment / `q` / Links | Dates & Attributes Checked | Parity Finding |
|---|---|---|---|
| `scn_1f5c352328b94d58` | `positive` / `54` / `2` (`rev_620faa17add9489f`, `rev_75f0a8dedac34cd6`) | `2026-07-30` → `2026-08-30`, `₫200–300K`, `5.0`, `is_synthesized=1`, owner replies confirm 3 floors & Sound Lab (`oldies`), quotes US `"first floor"` transparently | OK (`m4`: intro blends `âm thanh tốt` from VI review and `Attentive staff`/`Great drinks` from EN review) |
| `scn_44ce11d6021d471a` | `mixed` / `65` / `1` (`rev_ce10013b6a7b4f6f`) | `2026-08-06`, owner reply `2026-11-07`, `₫200–300K`, `5.0` (`sub_ratings 4/4/5`), `is_synthesized=0`, soft-opening, unorganized records, drinks good not mind-blowing, overstaffed/not busy, laptops on main/ground floor | OK (exact date, reply, & nuance parity) |
| `scn_e4bf54c71ddb402c` | `mixed` / `50` / `1` (`rev_0dbdbfbfa41748f6`) | `2026-10-16`, owner reply `2026-10-31`, `₫100–200K`, `Moderate noise`, `5.0`, `is_synthesized=0`, group liked music, beer pricey, perceived live venue on floors 2–3 | OK (does **not** inherit `"thỉnh thoảng"` from `text_vi`) |
| `scn_7408035df60542b0` | `positive` / `64` / `2` (`rev_83a87d8ccf254348`, `rev_90ebb84cca3249d3`) | `2026-07-25` → `2026-10-18`, `₫100–200K` + `₫1,000,000+`, `No wait`, `Soft Signal` passion fruit mocktail, day bar, outstanding service, both owner replies confirmed | OK (`m2`: highlight pairs `No wait` attr specifically with *buổi chiều*; source says `"leisurely afternoon or evening"`) |
| `scn_b728f579151e4d26` | `positive` / `62` / `2` (`rev_dad2f36a7c4d4739`, `rev_f09b73254abb4593`) | `2026-09-20` → `2026-10-29` (`upd 2026-10-31`), `₫300–400K`, Saturday solo house/garage/tribal+Latin house, open ~2 mo, Ben Thanh Market walk, Fri/Sat DJ upstairs, pick own record, 8–10pm pre-game deal; omits DJ & staff names | OK (`m3`: highlight specifies `"Ưu đãi đồ uống"` for `"pre game deal"`; description phrasing is exact) |
| `scn_185c1aad291e41f4` | `positive` / `58` / `3` (`rev_7350a706bdd04189`, `rev_9b8dea1491db4021`, `rev_b43321cb394140b0`) | `2026-10-04` → `2026-10-23`, `₫100–200K` to `₫300–400K`, early quiet vs later evening reply confirmed | OK (`m1`: `"đồng loạt"` overstates uniformity across the 3 reviews; `"sôi động hơn"` slightly intensifies owner reply `"does change once the evening gets going"`) |

Also verified: `6/6` scenarios link & describe `owner_response` (`11/11` accepted reviews have `owner_response`); `8/10` aspects (`ambience`, `beverage`, `food_quality`, `music_acoustic`, `pricing_value`, `seating_flow`, `service`, `wait_time`); `8/10` journey_stages (`ambience_live`, `arrival_greeting`, `consumption`, `discovery`, `ordering`, `payment`, `post_visit`, `waiting`); `q_avg = 58.83` (`50–65`).

---

## 3. Translation Audit (`7/7` · `h4_12_translations_vi.json`)

| Review ID | Lang | `q` / Status | DB Parity (`orig/en/vi`) | Quality Verdict |
|---|---|---|---|---|
| `rev_49760421278a4ec1` | `zh` | `37` / `rejected` | `True/True/True` | Accurate (`非常优惠` → `rất hợp lý` slightly softer, natural VI). |
| `rev_92c03abb9b694b1b` | `ja` | `48` / `rejected` | `True/True/True` | Accurate (`2階` rendered `tầng 2` per JP/EN numbering; `夕方` → `buổi tối`). |
| `rev_c1e406e09a4b4578` | `de` | `36` / `rejected` | `True/True/True` | Accurate (`Projektion` → `máy chiếu phim`, minor apparatus vs image wording). |
| `rev_0dbdbfbfa41748f6` | `ko` | `50` / **`accepted`** | `True/True/True` | Accurate (`m5`: adds `"thỉnh thoảng"` not present in KO/EN source; not propagated to L2). |
| `rev_92b4a4222eb24e0e` | `ko` | `29` / `rejected` | `True/True/True` | Accurate — truer to KO `전혀 아쉽지 않는곳!` than `text_en` pivot. |
| `rev_ccb3706cc49f4afd` | `ru` | `30` / `rejected` | `True/True/True` | Accurate (`мониторы` → `dàn loa kiểm âm`). |
| `rev_29e78843e92744b1` | `ko` | `24` / `rejected` | `True/True/True` | Accurate (`가창력있는 보컬` → `giọng ca nội lực`). |

---

## 4. Defects Summary

- **Critical:** `0`
- **Major:** `0`
- **Minor (`8`):**
  - `m1` (`scn_185c1aad291e41f4`): `"đồng loạt"` aggregates unevenly across 3 reviews (2/3 mention music, 1/3 explicitly says `cocktail`, 1/3 says `stylish/cozy`, 1/3 says `warm and attentive`); `"sôi động hơn"` slightly intensifies owner reply wording.
  - `m2` (`scn_7408035df60542b0`): Highlight ties `wait_time: "No wait"` specifically to *buổi chiều* (`rev_83a87d8ccf254348` says `"afternoon or evening"`).
  - `m3` (`scn_b728f579151e4d26`): Highlight adds `"đồ uống"` to `"pre game deal"` (description keeps it exact).
  - `m4` (`scn_1f5c352328b94d58`): Intro blends distinct praise points across the 2 reviews (`âm thanh tốt` vs `Attentive staff`/`Great drinks`).
  - `m5` (`h4_12_translations_vi.json`): `rev_0dbdbfbfa41748f6` `text_vi` inserts `"thỉnh thoảng"` not in KO/EN; `rev_92c03abb9b694b1b` keeps JP/EN `tầng 2`; `rev_c1e406e09a4b4578` says `máy chiếu phim` for `Projektion`.
  - `m6` (`clean.json` / L1 `owner_response`): `clean.json` retains `2` unredacted venue contact phone numbers in `owner_response.text` (both redacted to `[REDACTED_PHONE]` in DB); L1 `owner_response` retains reviewer first-name greetings (`141/206` raw). Zero leakage to Layer 2 scenarios.
  - `m7` (`scenarios_swagger.png`): Scrollable `<pre>` box displays only the top portion of `scn_185c1aad291e41f4`, not all `6` scenarios visually.
  - `m8` (`12_cur8_music_cafe_bar.md`): SHA-256 table omits `3/9` H4 CUR8/aggregate artifacts (`h4_12_translations_vi.json`, `h4_all_live_music_bar_scenarios_swagger.png`, `h4_all_scenarios_total_swagger.png`), though all are sealed in `manifest.json`.

---

## 5. Independent Rubric Score (`V`)

| Criterion | Weight | Independent Level / Score | Builder Draft | Delta | Rationale |
|---|---:|---:|---:|---:|---|
| **C1.** Layer 1 cleanliness & completeness | `/20` | **B3 (`15.00`)** | `15.0` (B3) | `0` | 100% text reviews ingested (`153`), `0` open quarantine, `sub_ratings`/`attributes`/`owner_response`/`is_local_guide` intact, pass 2 dedupe `0/0/0/153`. Held at B3 due to `m6` (`clean.json` venue phones) and no standalone batch-error/false-positive PII audit log. |
| **C2.** `gcid:*` classification & identity | `/15` | **B4 (`15.00`)** | `15.0` (B4) | `0` | `Live music bar` → `gcid:live_music_bar` (`approved` id `12`), clean URL, `secondary=[]`, and `ChIJ` ↔ `ftid` protobuf round-trip independently confirmed exact. |
| **C3.** Sentiment & CX journey coverage | `/25` | **B2 (`12.50`)** | `12.5` (B2) | `0` | Data-limited: `6` scenarios (`0` negative, `2` mixed, `4` positive), `8/10` aspects (`music_acoustic` included), `8/10` stages, `6/6` `owner_response`. Cannot reach B3 (`< 9` scenarios, no `negative`). |
| **C4.** Vietnamese quality & fidelity | `/25` | **B2 (`12.50`)** | `12.5` (B2) | `0` | Crisp titles (`49–95` chars), separated likes/dislikes, zero major fact errors (`m1`–`m4` minor). Held at B2: `q_avg = 58.83 < 65` and `2/6` single-link scenarios. |
| **C5.** Summary & evidence | `/15` | **B3 (`11.25`)** | `15.0` (B4) | `-1` level (`-3.75`) | All summary fields match DB and all `4` PNGs pass `HTTP 200` UTF-8 + SHA-256 seal; strictly scored B3 because literal B4 requires a 3-venue side-by-side comparison table (absent in single-venue report), plus `m7` and `m8`. |
| **Total** | **`/100`** | **`66.25`** | **`70.00`** | **`-3.75`** | **No criterion delta `> 1` level.** **Rubric Verdict: `FAIL (data-limited)`** (`66.25 < 75.0`). |

- **Hard Gates:** `HG-1` PASS (bounded) · `HG-2` PASS (bounded) · `HG-3` PASS (bounded; `pytest` not re-run) · `HG-4` PASS (bounded).

---

PASS (bounded)
