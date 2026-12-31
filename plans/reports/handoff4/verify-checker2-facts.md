# Verify Report — Checker 2 (`V2-round1`: 100% Fact Parity & Translation Audit)

- **Run ID:** `fnb-scenario-handoff4-20261231-01`
- **Verifier ID:** `V2-round1` (fresh read-only context; zero code/DB/report edits, zero commits)
- **Date:** `2026-12-31`
- **Target DBs (opened strictly `?mode=ro`):**
  - Live: `/Users/apple/Artifacts/fnb-scenario-api/fnb_scenarios_combined.db` (`140` scenarios total = `51` baseline + `89` new)
  - Baseline backup: `/Users/apple/Artifacts/fnb-scenario-api/fnb_scenarios_combined_backup_pre_handoff4.db` (`51` scenarios; `51/51` intact and byte-identical in live DB)
- **Acceptance IDs covered:** `C1` (100% verbatim fact parity across `89/89` newly added scenarios + `0` scenarios for `08` and `11`), `V2` (fact parity + translation audit across all `9` new venues with `translation_status='translated'`)
- **Verdict:** **`PASS (bounded)`** — `0 critical`, `0 major`, **`12 minor`** defects (of which `D1..D8` are concrete wording/year/bleed fixes recommended for the fix loop and `D9..D12` are micro-nuance notes) + `3 minor/info` translation observations (`T1..T3`). Zero fabricated prices, dates, owner promises, or cross-business leaks; zero currency/VAT/negation/AM-PM inversions across `844` new translated rows.

---

## 1. Structural, Baseline & Report Parity Checks (`01..11` + `SUMMARY.md`)

All checks executed directly on `?mode=ro` SQLite connections against `fnb_scenarios_combined.db` and `fnb_scenarios_combined_backup_pre_handoff4.db`.

| Check | Result | Evidence |
|---|---|---|
| Baseline `51` scenarios intact | **PASS** | `0/51` modified or deleted vs backup DB |
| New scenario count | **PASS** | `89` new (`13+12+14+3+9+9+2+0+14+13+0`) |
| `08 Son Ca Music Cafe` (`ChIJCfLRX6RTNDERnrITwqSSIx8`) | **PASS** | `0` scenarios; `1` rejected L1 review (`rev_d407212908f64bd2`, `3★`, `"Đồ uống ngon"`, `q=19`, `HG-REV-02`) |
| `11 Phòng trà Lãng Du` (`ChIJGe5uEQAZQjERMlkZKL3-XcI`) | **PASS** | `0` scenarios; `7` rejected L1 reviews (all `5★` short VI/`other`, `q=0..21`, all `HG-REV-02`) |
| Link integrity (`89/89` new scenarios) | **PASS** | `0` structural issues: exact `business_id` match, `filter_status='accepted'`, `review_count_used == len(links)`, exact rounded `rating_avg`, exact `published_from..to`, `is_synthesized` consistent with link count, disjoint links within each venue |
| `open` quarantine rows (global) | **PASS** | `0` |
| Report claims `01..11` vs live DB | **PASS** (`11/11 MATCH`) | Verified `L1`, `acc`, `tr`, `tr_acc`, `tr_rej`, `own_l1`, `own_acc`, `scn`, `links`, `uniq_links`, `q_avg`, `aspects` count, `journey_stages` count for all 11 venues |
| `aspects` / `journey_stages` enums | **PASS** | Live DB holds exactly `10` distinct aspects (`ambience`, `beverage`, `food_quality`, `hygiene`, `music_acoustic`, `pricing_value`, `reservation`, `seating_flow`, `service`, `wait_time`) and `10` distinct stages (`ambience_live`, `arrival_greeting`, `consumption`, `departure`, `discovery`, `ordering`, `payment`, `post_visit`, `seating`, `waiting`) |

### Per-Venue DB Verification Summary

| # | Business | `L1 / acc` | `tr (acc/rej)` | `own (L1/acc/scn)` | `scn` (`neg/mix/pos`) | Links (uniq) | `q_avg` (`min–max`) | Aspects / Stages | Report vs DB |
|---:|---|---:|---:|---:|---:|---:|---:|---|---|
| 01 | Phòng trà Vừng ơi mở ra | `377 / 44` | `3 (0/3)` | `3 / 1 / 1` | `13 (5/4/4)` | `31 (31)` | `60.38 (54–69)` | `10/10 · 9/10` | MATCH |
| 02 | MZ Club - Live Music | `298 / 32` | `40 (8/32)` | `206 / 28 / 26` | `12 (2/4/6)` | `29 (29)` | `59.08 (51–64)` | `9/10 · 10/10` | MATCH |
| 03 | Bến Thành Music Lounge | `200 / 46` | `2 (0/2)` | `5 / 0 / 0` | `14 (5/4/5)` | `41 (41)` | `63.29 (50–77)` | `10/10 · 10/10` | MATCH |
| 04 | Blue Monkey Bar Saigon | `57 / 3` | `2 (0/2)` | `56 / 3 / 3` | `3 (1/1/1)` | `3 (3)` | `64.67 (50–93)` | `7/10 · 7/10` | MATCH |
| 05 | MIKEY'S ROCK CITY | `196 / 16` | `5 (0/5)` | `116 / 11 / 11` | `9 (3/2/4)` | `16 (16)` | `58.00 (51–68)` | `10/10 · 7/10` | MATCH |
| 06 | MIDDLE CAFE | `195 / 21` | `17 (0/17)` | `105 / 15 / 15` | `9 (3/1/5)` | `21 (21)` | `61.89 (52–84)` | `9/10 · 10/10` | MATCH |
| 07 | Angela Hanoi | `55 / 2` | `28 (2/26)` | `0 / 0 / 0` | `2 (1/0/1)` | `2 (2)` | `55.50 (52–59)` | `6/10 · 4/10` | MATCH |
| 08 | Son Ca Music Cafe | `1 / 0` | `0` | `0 / 0 / 0` | `0` | `0` | `—` | `0/10 · 0/10` | MATCH |
| 09 | The 1920's Lounge | `3,156 / 224` | `626 (68/558)` | `1,170 / 86 / 11` | `14 (5/4/5)` | `38 (38)` | `67.86 (52–82)` | `10/10 · 10/10` | MATCH |
| 10 | C Bar | `446 / 42` | `121 (14/107)` | `0 / 0 / 0` | `13 (4/4/5)` | `27 (27)` | `64.85 (50–87)` | `10/10 · 10/10` | MATCH |
| 11 | Phòng trà Lãng Du | `7 / 0` | `0` | `0 / 0 / 0` | `0` | `0` | `—` | `0/10 · 0/10` | MATCH |

---

## 2. Full 100% Fact Parity Audit (`89/89` New Scenarios)

Every scenario's `scenario_title`, `scenario_description`, `highlights.likes`, `highlights.dislikes`, `rating_avg`, `sentiment`, `published_from..to`, and owner-response claims were checked word-for-word against the verbatim `text_original`, `text_en`, `text_vi`, `sub_ratings_json`, `review_attributes_json`, `likes_count`, and `owner_response_json` of ONLY its linked `raw_review_ids`.

### 01 — Phòng trà Vừng ơi mở ra (`13` scenarios)

| # | `scenario_id` | Sent / Avg / Links | Status | Evidence / Defect |
|---:|---|---|---|---|
| 1 | `scn_1999bbb7533b463e` | `pos` / `5.0` / `3` | **PASS** | Weekend morning quiet/teamwork + T6/2025 bag promo (`rev_c1c5f6cbdb17438f`), `3-4 people` attr (`rev_1ff22c65701c488a`), VI+EN singers & white iced coffee (`rev_436128f0a95240e4`). |
| 2 | `scn_38e758c432c746f1` | `mix` / `3.67` / `3` | **PASS** | 5 singers × 4 songs, 120k surcharge (`rev_1449d2efc78946fb`), 20:45 start (`rev_74819d58167a4924`), car parking/AC/mic feedback/tree on stage (`rev_dd227661f3dc4639`). |
| 3 | `scn_41d86f432644405d` | `mix` / `3.0` / `2` | **D9 (`minor`)** | Core facts exact (14/2 theme mismatch, 5 singers off-theme). Slight wording nuance: `"chờ tới 10 phút"` vs attribute `"Up to 10 min"` (`rev_2caf43900f934fa5`). |
| 4 | `scn_4c6dc11197324a6e` | `neg` / `2.0` / `1` | **PASS** | 50% deposit, <19h30 cutoff, rain, arrived before 19h, guard offered chair, confusing checkout queue; `OWN` date `2022-07-26` + apology/kiểm điểm exact. Celebrity names excluded. |
| 5 | `scn_5a6e76d8fa744cc6` | `neg` / `2.0` / `2` | **PASS** | `SUB 4/5/2`, loud band/off-theme (`rev_16c63b51f4e34284`), 20h arrival before 21h acoustic + remix + noisy staff (`rev_982e2c5181594ebd`). |
| 6 | `scn_6c487cf349314226` | `neg` / `1.0` / `2` | **PASS** | Super VIP 550k row 2 right wall, echo/low-end rumble, tight rows (`rev_cb3b64362d4444cc`), >100 seats/fire risk (`rev_e8249ee5fd384a95`). |
| 7 | `scn_6f791405c60a4f3e` | `neg` / `1.0` / `2` | **PASS** | 3–4 rows sightline, yogurt/cake/fruit/drain smell (`rev_c8a9f3d8322f4405`), 1h show, 100k music + 50–200k drinks excl. 10% VAT + 5k parking (`rev_f67a5fe951f24452`). |
| 8 | `scn_99653a320b324d69` | `pos` / `4.33` / `3` | **D1 (`minor`)** | Drops `"rượu"` qualifier: says `"đồ uống pha chế 150.000–200.000đ"` / `"pha chế 150.000–200.000đ"` vs `rev_499d774351a148e5` `"Các loại rượu pha chế từ 150K đến 200K"`. |
| 9 | `scn_9ec96cee261843ee` | `pos` / `5.0` / `3` | **PASS** | Guard umbrella on rainy night, sax, 22h end, max 250k surcharge (`rev_36e11e3ee3ec4791`), free moto parking 2025 (`rev_1cd20f98298241c2`), seat switch + 80k peach/mango tea (`rev_7f5a56d1edcb4f92`; 2023 `Paid parking lot` respected via `"ở các lượt ghé gần đây"`). |
| 10 | `scn_b65e2aa916564c43` | `mix` / `3.0` / `3` | **PASS** | 120k surcharge OK, 60k water (`rev_4d8002c8b7bf4583`), 60k croissant (`rev_aa4a72b189d245c6`), band overpowering vocals in both 2023 reviews (`rev_4d8002c8b7bf4583`, `rev_c880ad08de7a462c`). |
| 11 | `scn_cb0aab7c1be44fc5` | `mix` / `4.0` / `3` | **PASS** | Ground check-in→1F, loud staff whistling (`rev_2b6b7bb6b40842a3`), Sun 20h–22h, tier-2 250k, 850k dried chicken combo, 5k parking, no wheelchair/kids (`rev_2d27744622cb4c35`), dark restroom (`rev_e8d8cd2bc76643a1`). |
| 12 | `scn_d1229d27acd54e69` | `pos` / `5.0` / `3` | **D12 (`minor`)** | Core facts exact (violin, wine out of stock, cocktail menu, reasonable surcharge). Micro-nuance: `"Anh, Pháp, Hoa"` paraphrases `rev_c561cc9dd81c44a3` `"nhạc US, có nhạc Hoa, nhạc Pháp"`. |
| 13 | `scn_fdc4d982577b448c` | `neg` / `1.0` / `1` | **PASS** | Sound/staff praised, film crew boom/handle hit head twice + indifferent glance (`rev_85a67d1d5b7c4f7e`). |

### 02 — MZ Club - Live Music (`12` scenarios)

| # | `scenario_id` | Sent / Avg / Links | Status | Evidence / Defect |
|---:|---|---|---|---|
| 1 | `scn_05802ccc0f9b4d2e` | `mix` / `3.67` / `3` | **D10 (`minor`)** | 200k beer (`rev_9ad5d28948f6482d`), 180k Heineken + 700–800K attr (`rev_f2eca91c7f7641dd`), 180k Corona + no lady-drink/tip pressure (`rev_c8397608ef1342fa` `contrast`). Micro-nuance: `"hứa cải thiện"` slightly stronger than `OWN` `2025-09-17` `"do our best to prepare a better atmosphere and service"`. |
| 2 | `scn_1e532b0fbde7426f` | `neg` / `2.0` / `1` | **PASS** | Lunch 600–700K, medium-well→95%/stone, <200g, Tom Yum lemongrass, cancelled/no charge, `OWN 2022-07-13` sent to chef (`rev_c0d600b61f2b4adf`). |
| 3 | `scn_289935461d8e410a` | `mix` / `3.5` / `2` | **PASS** | Clean/expensive/no shorts (`rev_1d7b1f179fbc4748`, 2019), Spanish restaurant/AC/25-min wait (`rev_a0c84799ac214796`, 2017 explicitly dated). |
| 4 | `scn_32612b93b8cb42a2` | `mix` / `4.0` / `3` | **PASS** | English/old rock/dice/peanuts/no pushy drinks (`rev_28a63d6ad8d24847`; ambiguous `400 VND` omitted), EU resto + upstairs club (`rev_874697b6744d49c7`), `OWN 2023-12-18` `9:00pm–00:30am`, Rock/Blues/Pop, VI/EN/KO/JA (`rev_df105043848a45fb`). |
| 5 | `scn_561d056eafa547e5` | `pos` / `5.0` / `3` | **PASS** | Warm yellow lights (`rev_048db157ab2a41ba`), áo dài greeting/VI singers singing EN (`rev_9bf5174b28524add`), ballad→upbeat/proactive service (`rev_e4ab79a1994643da`). |
| 6 | `scn_72396daff8984ae9` | `pos` / `5.0` / `3` | **PASS** | Weekend live music/slightly pricey (`rev_11031fd68d39432f`), breakfast/cafe→dinner/birthday (`rev_6b089ffd7e294e4f`), 1F live bar 19:30 nightly (`rev_6b271bcd0dda4825`). |
| 7 | `scn_a275ec469d524749` | `pos` / `5.0` / `4` | **PASS** | Noon calamari/pasta (`rev_3d9bfb1729cb436f`), local+western lunch (`rev_7e3cf48dca4b4ded`), 700–800K Wayu secreto medium (`rev_f0546bb1f60c44ce`), goat cheese salad/steak platter (`rev_fcba81d8125c472b`; staff/owner names excluded). |
| 8 | `scn_b780852e41054870` | `pos` / `5.0` / `2` | **PASS** | 3–4 pax, EN/Mandarin/Cantonese, manager welcome, chacha/rumba (`rev_4b719a5fbe5c456d`), post-COVID service (`rev_d8ef092effeb4e27`). |
| 9 | `scn_de1d19c9d74c47b6` | `mix` / `4.0` / `2` | **PASS** | 200–300K outdoor/spilled pour/2 cocktails + `OWN 2022-07-13` (`rev_7055d2d95fac4010`), 400–500K inconsistent service + `OWN 2026-08-16` arranged training (`rev_e963a349df174446`). |
| 10 | `scn_e764a3af7a804eca` | `neg` / `2.0` / `1` | **PASS** | No hardsell, hit/miss service, singing like shouting, 500–600K, no wait, `OWN 2025-06-25` sound review & staff training (`rev_229c4de583104cf3`). |
| 11 | `scn_efea12427643421b` | `pos` / `4.67` / `3` | **PASS** | Veg dinner/rectified 2 misorders (`rev_19a9503759ed4e1b`), custom veg breakfast (`rev_a6445f6d075d44f0`; staff name excluded), 100–200K English breakfast/late espresso-size coffee (`rev_ea9d8c193c784118`). |
| 12 | `scn_fca28cbb763f4a70` | `pos` / `5.0` / `2` | **PASS** | Mood lighting/vocals drowned slightly (`rev_72af1b955d284119`), 500–600K VIP/small dance floor/security (`rev_e1d96671564a4cb4`). |

### 03 — Bến Thành Music Lounge (`14` scenarios)

| # | `scenario_id` | Sent / Avg / Links | Status | Evidence / Defect |
|---:|---|---|---|---|
| 1 | `scn_1a9c409a315048a4` | `neg` / `1.0` / `3` | **PASS** | 120k orange juice + reused straw (`rev_116cb84d95614fd6`), 10k evening parking/80k water/120k watermelon (`rev_40fa933262494664`; profanity paraphrased), rushed waiter/guard (`rev_df49166b6b174844`). |
| 2 | `scn_3a85721debfd47be` | `neg` / `1.0` / `2` | **D11 (`minor`)** | Video vs livestream incident exact (`rev_49b133c22d2d4bb8`, singer excluded). In `rev_71867bd518a54404`, `"đã gọi 2 ly coca và bắp vẫn bị nhắc gọi thêm phần nước"` omits that she also ordered 1 drink (`"cũng lịch sự gọi 1 phần nước"`) right before staff requested another. |
| 3 | `scn_3f3f976f2209489a` | `mix` / `4.0` / `3` | **PASS** | ~1.6M ticket/80k surcharge/200–300k cocktails (`rev_235633012958494f`), >20 visits/early bill (`rev_98ef3922190d4856`), ~100k water/flat seating/early bill (`rev_c48319b52756465a`). |
| 4 | `scn_56fa2c3960ae4bd0` | `neg` / `1.67` / `3` | **D2 (`minor`)** | `DESC` exact (`2 vé tổng 3,2 triệu`, total bill `3,6 triệu`). `highlights.dislikes[0]` mislabels `"(vé tổng 3,6 triệu, 12/2024)"` instead of total bill incl. 2 drinks + VAT + service charge (`rev_b58ff5c670804ca0`). |
| 5 | `scn_8612b2482c324091` | `pos` / `5.0` / `3` | **D3 (`minor`)** | Title says `"Ngồi sát sân khấu ... vé phổ thông từ 120k–300k"`; linked reviews say `"gần loa"` (`rev_e7240ea24f954a06`) & `"view toàn cảnh"` (`rev_3fd8aa2441354474`), never `"sát sân khấu"`; `120k` is a 2023 non-headliner *surcharge* (`rev_d12ecac17a85441e`), not same tier type as `300k` ticket. |
| 6 | `scn_86e9a09555fc4625` | `pos` / `5.0` / `4` | **PASS** | A-list singers (`rev_063f24d5304845a8`), mocktail Sắc Màu (`rev_347e2687d66640f4`), sound/lighting/band (`rev_4d857a5d50664cd0`), stainless steel cups/District 1 (`rev_bb45693e61384445`). |
| 7 | `scn_900b6a2368254223` | `neg` / `1.33` / `3` | **PASS** | 1M right-side/TV/AC (`rev_329d36f0b7e7447b`), low ceiling/~300 seats/smoke/mid-song billing/Thu near midnight (`rev_33802340565a4444`), 1M An Đông wing behind band (`rev_39f8d9df10d3487b`). Names excluded. |
| 8 | `scn_a08f7b7be0f2417e` | `mix` / `2.67` / `3` | **PASS** | Rear side pillar+glass (`rev_49d4bc741ab7416e`), pillar/weak drink (`rev_bde4f6f78c054981`), 2M sofa foot traffic + no closing farewell (`rev_c7ab1b59e12d4e0a`). |
| 9 | `scn_b299a160f73349a1` | `neg` / `1.0` / `3` | **PASS** | Manual Messenger ticketing/midnight notice/seat loss (`rev_5da184cb5dea46dc`), 19:30 call→cancelled (`rev_d5af0cb16de34782`), 19:30–20:15 toilet block (`rev_dfae45e10e764637`). |
| 10 | `scn_ce3e249fafcb45d2` | `mix` / `3.0` / `2` | **PASS** | Mid-back chair discomfort/harsh late volume/limited car garage 900K–1M (`rev_56ec7f7e05304ed3`), 20h→~21h delay (`rev_82784a2455d5436d`). |
| 11 | `scn_cfcaa051a7e94d92` | `mix` / `4.0` / `3` | **PASS** | 120k boxed-taste OJ in steel cup (`rev_3b5b76daa2fa4303`), An Đông echo improved 2nd half (`rev_abcffc06ce9b4e2b`), wing blocked/12k garage/no kids or wheelchair (`rev_b774b2b4f1e145de`). |
| 12 | `scn_e2b461e725ff4af5` | `pos` / `5.0` / `3` | **PASS** | Fast FB staff/slightly dark/side views (`rev_099e6e0977604750`), drink combos/online booking suggestions (`rev_8b46847423714f44`), fanpage bank transfer (`rev_f7dd576e1e0e402b`). |
| 13 | `scn_f1e74e3414fc4d5b` | `pos` / `5.0` / `3` | **PASS** | Bình Trưng Tây 1 500k/monitor delay/20:20 open/135k pineapple VAT/12k parking (`rev_1172b3ab522f4b6c`), central/book early (`rev_c70b0b870d384aa5`), Bình Tây 1 600k/100k soft drink/5k fee (`rev_d11d4e84da244a04`). Names excluded. |
| 14 | `scn_f23f99575cc743eb` | `pos` / `5.0` / `3` | **PASS** | 12k parking 3h (`rev_702ffc48bd334c7b`), Organ standout (`rev_89833ca608634e6b`), Updated 1/2025 200k overly sweet mocktail (`rev_c4bf3ec7b884436d`). |

### 04 — Blue Monkey Bar Saigon (`3` scenarios)

| # | `scenario_id` | Sent / Avg / Links | Status | Evidence / Defect |
|---:|---|---|---|---|
| 1 | `scn_5db8f80b8110421e` | `neg` / `3.0` / `1` | **PASS** | `SUB 2/4`, manager watching, left before drinks, `OWN 2026-04-06` exact (`rev_ac58c0e799914ad6`). |
| 2 | `scn_90d6ae8d434e48d2` | `mix` / `4.0` / `1` | **PASS** | Mexican night, taco stand, 40m→5 cold oily calamari, +20m burnt/shrivelled, 600–700K, `SUB 2/5/5`, `OWN 2026-04-13` exact (`rev_9aba0a9b98644416`). |
| 3 | `scn_b9552a3f36874eb0` | `pos` / `5.0` / `1` | **PASS** | Vintage, cocktails, snacks, 100–200K, no wait, `SUB 5/5/5`, `OWN 2026-01-21` exact (`rev_3ccf32ea266b4f0b`). |

### 05 — MIKEY'S ROCK CITY (`9` scenarios)

| # | `scenario_id` | Sent / Avg / Links | Status | Evidence / Defect |
|---:|---|---|---|---|
| 1 | `scn_00e80ac9962c4274` | `pos` / `5.0` / `3` | **D4 (`minor`)** | Dishes/languages/patio exact. Says `"Cả hai bài tháng 5 và 9/2025 đều có chủ quán phản hồi ... 13/09/2026"` — ambiguous because there are **2** May 2025 reviews (`rev_335a4984ea2341c5` 19/05 has `OWN`, `rev_4b81d3bff57c4e35` 30/05 has **NO `OWN`**) plus 1 Sep 2025 (`rev_a2a46c2fbfe7417d` has `OWN`). |
| 2 | `scn_08967927fa6c4e45` | `neg` / `2.0` / `1` | **PASS** | `SUB 4/4/1`, no-smoking signs ignored, `OWN 2026-09-13` policy consistency (`rev_b6fff7ffaf7d4b55`). |
| 3 | `scn_13a017df41bc4747` | `pos` / `5.0` / `2` | **PASS** | `~300K`, 2→1 portion, repellent (`rev_2c8a9b569be94dc4`, `OWN 2024-08-14`), Grab `$8–$10`, free karaoke noise (`rev_371d642a3fdb4dd4`, `OWN 2026-09-13`). |
| 4 | `scn_463012c0a1f34d29` | `pos` / `5.0` / `3` | **PASS** | 200–300K lunch (`rev_76ef1290b4c646f5`), 100–200K dinner, live band stage, adobo slightly oily + `OWN 2026-09-13` (`rev_cf3f3c1dc38642f6`), spacious 2021 (`rev_e79f579f587e495c`). |
| 5 | `scn_59dac99107ae4d4a` | `neg` / `2.0` / `1` | **PASS** | `SUB 3/2/3`, 200–300K, warm beer, counter-only service, drunk foreigners, karaoke mics failed, `OWN 2026-09-13` new location/1 mic (`rev_fbdf98c44e084c4b`). |
| 6 | `scn_5db7f7b420d94b22` | `mix` / `3.0` / `1` | **D5 (`minor`)** | Raw text typo `"200,00++"` silently normalized to `"200.000++"` (`rev_d4191d9280cf4a21`; corroborated by `San Miguel 69,000++` and `300–400K` attr). Add `(gốc ghi "200,00++")`. |
| 7 | `scn_7204c5f1b1a445db` | `mix` / `3.0` / `1` | **PASS** | `SUB 3/2/5`, 500–600K dinner, vegan menu attr, greasy except adobo, slow (`rev_3c1dd1f9a26f44b8`). |
| 8 | `scn_ae672e96a3fa450d` | `pos` / `5.0` / `3` | **PASS** | Australia, off-menu TJ hotdog, dinuguan, `OWN 2026-09-13` (`rev_5f185b7eb6df4c02`), no reservation needed (`rev_b85ddf36a51a445f`), 2019 veg options/languages (`rev_e7d1f4c24d744fe0`). |
| 9 | `scn_e1c4029f56954033` | `neg` / `2.0` / `1` | **PASS** | `SUB 1/1/3`, 100–200K, 1.5h+ wait, 2→1 portions, flooded streets, same-day `OWN 2026-09-18` miscommunication/1 mic/separate karaoke room (`rev_63f955df694c4595`). |

### 06 — MIDDLE CAFE - LIVEMUSIC BAR (`9` scenarios)

| # | `scenario_id` | Sent / Avg / Links | Status | Evidence / Defect |
|---:|---|---|---|---|
| 1 | `scn_1ab19f81f8ac433f` | `pos` / `5.0` / `3` | **PASS** | Weekend bands/requests/billiards (`rev_391a9fde739d4387`; staff name excluded), `5-8 people` (`rev_8ae9c8896b4649de`), Sat 100–200K/non-alcoholic/billiards room (`rev_a828cd83dce741a0`). |
| 2 | `scn_1ff2ad4254084316` | `neg` / `2.0` / `2` | **PASS** | 400–500K, warm beer, no peanuts/cashews, 50s/60s, `OWN 2026-06-24` (`rev_01097a6c15ac448a`), 100–200K, broken pool table, 100k min spend upfront (`rev_dec58ba105454e15`). |
| 3 | `scn_3ecd72460d7a499b` | `neg` / `1.0` / `1` | **PASS** | Water-only unannounced min spend, `OWN 2025-05-02` `"You said something wrong about us"` (`rev_112e2e20cc0d4da4`). |
| 4 | `scn_4a646ad1b8dc469c` | `pos` / `5.0` / `3` | **PASS** | Thu 10PM, 400–500K, jazz/blues/swing, sight-reading pianist, `OWN 2026-06-29` (`rev_5cdbced2f8114dda`), 200–300K craft beer (`rev_a9e5deb9fb834dca`), ~1 AM, Tạ Hiện, rock (`rev_c62703f321d3427b`). |
| 5 | `scn_6d0c3bca0d2d4a26` | `mix` / `3.0` / `1` | **PASS** | `SUB 3/1/4`, 300–400K, `Very loud` in `DESC`, 150k extra cocktail removed, `OWN 2026-08-10` bill-print policy (`rev_14908c1bd3a9404e`). (Tiny nuance in `DISL[0]`: `"khá lớn"` vs `"Very loud"`.) |
| 6 | `scn_92b7254793e7417e` | `pos` / `5.0` / `2` | **PASS** | Daily return/caramel iced coffee 100–200K (`rev_2616fe3d056b4381`), 3× in 5 days/spring rolls/beef noodle salad `<100K` (`rev_26efa3dccaf94d01`). |
| 7 | `scn_9a6706ec377b443f` | `pos` / `5.0` / `3` | **D6 (`minor`)** | `DESC` says `"Ba đánh giá 5 sao (2023–2024)"`, but all 3 linked reviews are in **2024** (`2024-01-11`, `2024-01-27`, `2024-03-28`). DB `published_from..to` is correct (`2024-01-11..2024-03-28`). Content accurate; staff names excluded. |
| 8 | `scn_a3d339e16dd14209` | `pos` / `5.0` / `4` | **PASS** | Espresso martini (`rev_2a0fede556ff4e20`), cold brew milk foam/tiramisu/latte (`rev_7d981c34b5774204`), day Wi-Fi + evening live music (`rev_df20382442bc402b`), stadium seating (`rev_df4937f556454ceb`). |
| 9 | `scn_c9319dbc1d7b47aa` | `neg` / `1.0` / `2` | **PASS** | 200k lunch + 800k beer, `OWN 2024-09-08` 8 cans on stormy night + apology (`rev_4b39a601c8bc4e9f`), pricey/normal taste `SUB 1/1` (`rev_9a192951f55a42c4`). |

### 07 — Angela Hanoi - Dance Show & Live Music Bar (`2` scenarios)

| # | `scenario_id` | Sent / Avg / Links | Status | Evidence / Defect |
|---:|---|---|---|---|
| 1 | `scn_43a05f68cc5b49b3` | `pos` / `5.0` / `1` | **PASS** | `ja` review (`rev_d5dd5c7341a749f7`), `3-4 people`, `1M+`, `No wait`, `No special event`, `SUB 5/5/5`, all staff speak Japanese (`"皆日本語を話すことができます"`), lost jacket delivered to hotel. |
| 2 | `scn_d0e66a30b4c94270` | `neg` / `1.0` / `1` | **PASS** | `ko` review (`rev_5f3c19dbf4704370`): `likes_count=8` verified in DB; `~2M` seating fee, `3→6` wine glasses, `$85` 12-yr bottle, `1.8M→7.2M`, `1.5h`, prior `>200k` `1→2–3`, framed neutrally as 1 customer's report w/o owner reply. (See `T1` on minor VI omission.) |

### 09 — The 1920's Lounge (`14` scenarios)

| # | `scenario_id` | Sent / Avg / Links | Status | Evidence / Defect |
|---:|---|---|---|---|
| 1 | `scn_0a71e5b3d45940f0` | `pos` / `5.0` / `3` | **PASS** | Jazz dancing/fries (`rev_2ee6419fd2544c74`), 100–200k/`"sweet as her"` (`rev_86f0f82cf6f14d70`), emotional/free (`rev_e92ccdaea0514e09`). |
| 2 | `scn_1ee74a7c7a4e4f7f` | `mix` / `3.33` / `3` | **PASS** | 210k non-alc/250k alc, 2h 21–23h, shredded cheese (`rev_31bff0ce5c8c42e6`), missing Old Fashioned (`rev_5aae7068eb854609`), dry martini/gentleman/Tuesday vocalists + `OWN 2025-08-24` (`rev_d86951b105204ab0`). |
| 3 | `scn_24cbe5823dc244e2` | `pos` / `5.0` / `3` | **PASS** | Vintage/modern, not overwhelming (`rev_3cc1e9dd96a94edf`), warm lighting (`rev_af1b5fb0e5b949d1`), smile from door/red wine (`rev_b9a31dfbfb32440d`). |
| 4 | `scn_3325eb15690e487c` | `pos` / `5.0` / `3` | **PASS** | Midweek quiet/wine/jazz (`rev_c44a475fe75e4fe5`), oily food/smoke+shisha (`rev_d05f7c01f9884d5b`), 5–8 pax/free street parking/hair ties/sanitary pads/hand towels/large mirror (`rev_e8f1b6cbd8954fd3`). |
| 5 | `scn_490f47119cae4953` | `neg` / `1.5` / `2` | **PASS** | Door treatment + `OWN 2024-10-25` Reopening party (`rev_4c3b39fa73f64851`; clothing/race terms omitted), 1M+/chased after paying (`rev_7a9130eef2fc4dc1`). |
| 6 | `scn_4f83233aa11844fd` | `neg` / `1.5` / `2` | **PASS** | 21:45→22:18→~1h, `"5 minutes"` 3× (`rev_92b78e8c7de545e2`), 20+20m, band finished, R&B/pop (`rev_97e9c73cdf474287`). |
| 7 | `scn_5e7f907de9b448bb` | `neg` / `1.0` / `3` | **PASS** | Ceiling cockroaches, no table move/full price (`rev_3c9cc454707e4497`), wall/floor + same-day `OWN 2024-04-01` (`rev_5dfeec09d672448f`), fell into shirt/sorry in passing (`rev_6150e5a0fdbe42a8`). |
| 8 | `scn_63388b9efa8e40d0` | `neg` / `1.0` / `2` | **PASS** | 1h cocktail+mocktail (`rev_2254a03b3dfb4a81`), `ko` exact 50m food + 20m water (`rev_51e12cd1c80e4f0d`). |
| 9 | `scn_7e89faf23e4c42d4` | `mix` / `3.33` / `3` | **PASS** | Pressured for 4-top/skimpy Old Fashioned (`rev_1d1c756edf5546ff`), piano obstruction + `OWN 2025-03-30` (`rev_a3bce1063d6f456b`), >1.7M bill, `<10 yrs`, no wheelchair, free parking, `"cái chợ"` (`rev_b4e4fdaae6804bb9`). |
| 10 | `scn_b179262efc694491` | `mix` / `3.33` / `3` | **PASS** | `ko` 9→9:30/sore throat+nose (`rev_043df1a460fb4f7f`), 200–230k cocktail/60k water/no air purifier (`rev_a04b104468a1428a`), `ko` 210k fee + ~200k drinks, 2h VI+pop duet (`rev_d2006f0e03bb4bc5`). |
| 11 | `scn_bf5c78079ea84b6e` | `pos` / `4.67` / `3` | **PASS** | Group of 6/1M+ (`rev_20ccef0a28044e41`), Google phone booking/anniversary/630k no tax/free sweet potato chips/`>1M` w/ tip (`rev_30ec2904863647da`), 2019 21h–23h30 (sometimes 21h15) (`rev_61ddd71dae234e38`). |
| 12 | `scn_cf7a9fd327dd4964` | `mix` / `3.33` / `3` | **PASS** | 8:30PM, 45m + 1h (=105m) + 3rd missing, 10:20PM 5★ ask (`rev_069072a549d245e0`), 3 drinks out of stock (`rev_1274c0a5f85e45c8`), Thu jazz/G&T lime/ice/noisy regulars (`rev_c7c1389fd3cc4052`). |
| 13 | `scn_e8f9c6be59254944` | `pos` / `5.0` / `3` | **PASS** | All `SUB 5/5/5`, signature cocktail (`rev_086ef20c1900468c`), Jazz Age/dim lighting (`rev_a1b261fed8cf433c`), 400–500K + `OWN 2025-08-24` (`rev_f538667db6b744c9`). |
| 14 | `scn_f7f1d4e4bfe24a8c` | `neg` / `2.0` / `2` | **PASS** | Sun empty/no cranberry/no JD Honey/refused Grey Goose upgrade/DJ (`rev_3ff2eb49541d4cf3`), solo refused 4-top/dark/arrogant (`rev_87b24e61d5694a38`). |

### 10 — C Bar (`13` scenarios)

| # | `scenario_id` | Sent / Avg / Links | Status | Evidence / Defect |
|---:|---|---|---|---|
| 1 | `scn_0ab3028020fd49e7` | `mix` / `4.0` / `1` | **PASS** | `SUB 1/5/5`, 300–400K, 9–11p, free bottomless peanuts, contactless no-surcharge card, bad bruschetta/garlic bread (`rev_44894253da7f418f`). |
| 2 | `scn_1315b937c1d0458e` | `mix` / `3.0` / `2` | **PASS** | Dry chicken skewers + 10% EUR card surcharge (`rev_6ad44c3b09104ecc`), `ko` fried fish bone bleeding gum (`rev_8f03e01c6ccf43fe`). |
| 3 | `scn_1bf33f9c3ee24d42` | `pos` / `5.0` / `3` | **PASS** | 3×/400–500K/spirits/low lights (`rev_39fb2406a43d4f57`), `ko` An Thượng/Sun night/M+F rock (`rev_7c9cec2e9dd841e8`), `ko` piano melody (`rev_f3af958a327e4b23`). |
| 4 | `scn_2ebcea39246b4c54` | `neg` / `1.0` / `1` | **PASS** | `ru` 700–800K, `SUB 1/1/3`, Fri birthday/no musicians/wrong cocktail/rubbery scallops/burnt snails (`rev_23b35c94507e4fb7`). |
| 5 | `scn_4071984c1a444111` | `pos` / `5.0` / `3` | **PASS** | 9h band/100–200K/no wait (`rev_27c256134ea34342`), AC/couches/400–500K (`rev_60403451212e460e`), blues+reggae/200–300K (`rev_ad10531109b14232`). |
| 6 | `scn_40921b8474794040` | `neg` / `1.5` / `2` | **PASS** | 9+ pax/very loud/watered-down cocktails (`rev_1a542b81f0224b92`), `tr` >500 capacity/≥2× market price/empty (`rev_61545ee6517d4fc7`). |
| 7 | `scn_59639179b3014b14` | `neg` / `2.0` / `1` | **D7 (`minor`)** | Cross-review bleed: `DESC` says `"nhà hàng kế bên"`, whereas `rev_7c78f5b14fcc4cca` says `"This lounge is inside a restaurant"` (`"next door"` came from `rev_c878a4c8a17a42bc` in `scn_df1ce8981c974752`). |
| 8 | `scn_59b88eea3fb746f1` | `mix` / `3.0` / `2` | **PASS** | Hovering/pressuring order/limited non-alc (`rev_821b32e318ee41a4`), rectified duck/5m wait/2 staff phones 2m (`rev_8ee07c88960a4dd0`). |
| 9 | `scn_7cfe30b99e414c6a` | `pos` / `5.0` / `3` | **PASS** | Love is Blue/Huda tap (`rev_44aaa6324ef049da`), `de` 500–600K/`"Sitz nie auf dem trockenen"` (`rev_b5a49c0dc8724380`), 100–200K/no wait (`rev_bb8358a986f94ad5`). |
| 10 | `scn_7f9f7bc8795c48e1` | `pos` / `5.0` / `3` | **PASS** | `ko` 1-month stay/daily/solo/signature (`rev_8824f77c8dc4483e`), adjoining resto traditional music (`rev_92c6265908c74292`), Australia 22nd anniversary/400–500K (`rev_d345ffd9341e43d8`). |
| 11 | `scn_8d6ea63d6ae54110` | `neg` / `1.0` / `1` | **PASS** | `ko` 200–300K, `SUB 1/1/1`, restroom→moved to corner for group (`rev_63fd5f3fda5a448f`). |
| 12 | `scn_a914670267044bb8` | `mix` / `4.0` / `2` | **D8 (`minor`)** | Cross-scenario bleed in `scenario_title`: `"âm khu gần sân khấu ồn"` — neither `rev_36a74e02f05b448b` (`"accoustics are bad so the live music is extremely loud"`) nor `rev_965d9e17d6db4dd4` mentions stage proximity (`"closer to the stage"` belongs to `rev_0faf020aac7c4604` in `scn_df1ce8981c974752`). |
| 13 | `scn_df1ce8981c974752` | `pos` / `5.0` / `3` | **PASS** | Updated review/cold beer/9:00–11:30 PM/sides+back (`rev_0faf020aac7c4604`), left-side independent entry (`rev_b496289adbc84b47`), `ko` duck breast/king prawn tempura/Huda+Blanc/150k cocktails/solo bar (`rev_c878a4c8a17a42bc`). |

### Highlights Separation & Quantifier Check

- Automated scan across all `89` scenarios for quantifier inflation (`tất cả`, `luôn`, `mọi`, `toàn bộ`, `100%`, `chưa từng`, `duy nhất`, `không bao giờ`, `hoàn toàn`, `chắc chắn`, `hầu hết`, `đa số`) returned `7` hits; manual check confirmed all `7` trace verbatim to source (`toàn bộ nhân viên` ← `皆`; `luôn giữ ly không bị cạn` ← `nie auf dem trockenen`; `không bao giờ ra` ← `never arrived at all`; `luôn thay đổi` ← `luôn thay đổi`; `ăn luôn` = colloquial Vietnamese; `mọi khâu` ← `모든 게`; `hoàn toàn xứng đáng` ← `more than worth it`).
- Automated scan of `highlights.likes` vs `highlights.dislikes` returned `8` keyword hits; manual inspection confirmed **0** actual praise/complaint swaps (all were expected negations or constructive service-recovery praises such as owner apologies / order corrections).

---

## 3. Translation Audit (`translation_status='translated'`, `844` New Rows)

### 3.1 Automated Strict Scan (All `844/844` New Translated Rows)

Regex scan across all `844` new rows checking `KRW_to_VND`, `YUAN_to_VND`, `YEN_to_VND`, `EUR_missing`, `USD_missing`, `VAT_INV_INCL`, `VAT_INV_EXCL`, `KO_COOL_INV`, `KO_TASTE_INV`, `KO_KIND_INV`, `AM_PM_SUSPECT`, and `EMPTY_VI`: **`0` flags.**

### 3.2 Manual Verbatim Comparison (`text_vi` vs `text_original` + `text_en`)

| # | Total / Acc | Manually Read (Full) | Key IDs & Languages Verified | Result |
|---:|---:|---:|---|---|
| 01 | `3 / 0` | **`3`** (`100%`) | `rev_7bc0c133b67f4e94` (`de`), `rev_b9c6174022574c96` (`ko`, typo `라이브얀주` → nhạc sống), `rev_c9d0416c4f1e4bea` (`zh-Hans`) | **PASS** |
| 02 | `40 / 8` | **`11`** (incl. **`8/8`** acc) | All 8 acc: `rev_3d9bfb1729cb436f` (`fr/es`), `rev_f0546bb1f60c44ce` (`other/es`), `rev_874697b6744d49c7` (`fr`), `rev_c8397608ef1342fa` (`ko`), `rev_f2eca91c7f7641dd` (`ko`), `rev_9ad5d28948f6482d` (`ko`), `rev_28a63d6ad8d24847` (`zh-Hant`, notes missing `千` in `400越南盾`), `rev_e963a349df174446` (`zh-Hans`) + 3 rej: `rev_c1cfd53f99a04a07` (`de` MwSt `+VAT` exact!), `rev_b8849432184d466a` (`ko` `10.000 won`), `rev_eee5f160dac94a7d` (`ko` `60.000–70.000 won`) | **PASS** (`T2`, `T3`) |
| 03 | `2 / 0` | **`2`** (`100%`) | `rev_381c3428ad4f4fe8` (`ja`), `rev_489ee44c288847d1` (`fr`) | **PASS** |
| 04 | `2 / 0` | **`2`** (`100%`) | `rev_2492663778d447eb` (`ko`), `rev_a55e7fe977864664` (`fr`) | **PASS** |
| 05 | `5 / 0` | **`5`** (`100%`) | `rev_049f01f2c80748f8` (`fr/es`), `rev_3aa6d142a20e4240` (`ja`), `rev_87e08bdabc5f4078` (`other/pt`), `rev_ab2acd1d4b764fcc` (`zh-Hans`), `rev_d691d935605b4f73` (`de`) | **PASS** |
| 06 | `17 / 0` | **`8`** | `rev_37d16f24a0c44497` (`fr/es`), `rev_5c3be3e95edb4e04` (`other/es`), `rev_ea970c43192c4005` (`de`), `rev_061d8bca75c748b2` (`other/it`), `rev_8792451d976b441a` (`other/it`), `rev_cb29bff9506f462c` (`ja`), `rev_404e48dcce2b4f62` (`th`), `rev_ff76683d58374614` (`de`) | **PASS** |
| 07 | `28 / 2` | **`6`** (incl. **`2/2`** acc) | Both acc: `rev_5f3c19dbf4704370` (`ko`), `rev_d5dd5c7341a749f7` (`ja`) + 4 rej: `rev_be59b520682e4055` (`ko`), `rev_dc3c2f51b2fa479f` (`ja`), `rev_e38e81b202f04a4b` (`ko`, fixed Google EN first-person inversion `"we don't put on a show"` → `"quán cũng không có show diễn"`!), `rev_0f5902da44ed4c8b` (`ja`) | **PASS** (`T1`) |
| 09 | `626 / 68` | **`15`** full (incl. **`3/3`** cited in scn) | Cited: `rev_51e12cd1c80e4f0d` (`ko`), `rev_043df1a460fb4f7f` (`ko`), `rev_d2006f0e03bb4bc5` (`ko`, `23.000 won`) + `rev_393a00f1c37c4fc6` (`ko`, `40.000 won`), `rev_4a26d7c8b8694e70` (`ko`, `540.000 đồng` incl. tax), `rev_9771b7f547124db8` (`ko`, `500k`/`1.2M VND`), `rev_bdcdeac45164488c` (`ko`, `990k VND`), `rev_6f48e8688878461f` (`zh-Hans`, `9:30 PM`), `rev_ee21833843054097` (`zh-Hant`), `rev_a1f07626b1d24371` (`other/pt`), `rev_6736ddcec8d54cb6` (`th`), `rev_0bc388cebcf14ec3` (`other/no`), `rev_7a39ccb50fec4dec` (`ko/vi`, verbatim VI preserved), `rev_a616030221e34add` (`other/da`), `rev_bf2bc049de3d4036` (`other/es`) | **PASS** (`T3`) |
| 10 | `121 / 14` | **`15`** (incl. **`9/9`** cited in scn) | All 9 cited: `rev_8f03e01c6ccf43fe` (`ko`), `rev_7c9cec2e9dd841e8` (`ko`), `rev_f3af958a327e4b23` (`ko`), `rev_23b35c94507e4fb7` (`ru`), `rev_61545ee6517d4fc7` (`other/tr`), `rev_b5a49c0dc8724380` (`de`), `rev_8824f77c8dc4483e` (`ko`), `rev_63fd5f3fda5a448f` (`ko`), `rev_c878a4c8a17a42bc` (`ko`, `30.000 won`) + 6 tricky: `rev_40c9909c8e45417a` (`ko`, fixed `Mike Beach`→`biển Mỹ Khê`), `rev_5e7f58142e114c37` (`th`), `rev_7e86e518865e4a60` (`ko`), `rev_82cfa70b7db94874` (`ko`, fixed Google EN negation inversion → `"không đáng tiền"`!), `rev_ef672aff88674feb` (`ko`, fixed `Chilly`→`chill`), `rev_cc528114c3094dbd` (`ko`, fixed `Live Itda`→`có nhạc sống`) | **PASS** |

*Notable translation wins verified:* `07 rev_e38e81b202f04a4b`, `10 rev_82cfa70b7db94874` (caught negation inversion!), `10 rev_40c9909c8e45417a` (`Mike Beach→Mỹ Khê`), `10 rev_cc528114c3094dbd` (`Live Itda`), `10 rev_ef672aff88674feb` (`Chilly→chill`), `02 rev_c1cfd53f99a04a07` (DE `MwSt` added on top), `02 rev_28a63d6ad8d24847` (honest missing-`千` note), `01 rev_b9c6174022574c96` (`라이브얀주` typo).

---

## 4. Defects List (`critical | major | minor`)

### Scenario Fact-Parity Defects (`0 critical · 0 major · 12 minor`)

| ID | Severity | Venue / `scenario_id` | Exact Quote | Linked Review Evidence | Suggested Fix |
|---|---|---|---|---|---|
| `D1` | `minor` | `01` `scn_99653a320b324d69` | `"đồ uống pha chế 150.000–200.000đ"` / `"pha chế 150.000–200.000đ"` | `rev_499d774351a148e5`: `"Các loại rượu pha chế từ 150K đến 200K."` | Restore `"rượu pha chế 150.000–200.000đ"` in `scenario_description` and `highlights.likes[1]`. |
| `D2` | `minor` | `03` `scn_56fa2c3960ae4bd0` | `highlights.dislikes[0]`: `"(vé tổng 3,6 triệu, 12/2024)"` | `rev_b58ff5c670804ca0`: `"Tôi mua 2 vé, tổng là 3tr2, thêm 2 ly nước + thuế VAT + service charge = 3tr6."` | Change to `"(tổng hóa đơn 3,6 triệu gồm 2 vé/nước/VAT/phí phục vụ, 12/2024)"`. |
| `D3` | `minor` | `03` `scn_8612b2482c324091` | `scenario_title`: `"Ngồi sát sân khấu ... vé phổ thông từ 120k–300k"` | `rev_e7240ea24f954a06`: `"gần loa"`, `"vé 300k"`; `rev_d12ecac17a85441e`: `"ngày không có ca sĩ nổi tiếng chỉ phụ thu 120k"`; `rev_3fd8aa2441354474`: `"view toàn cảnh"`. | Change to `"Ngồi gần loa trong không gian nhà hát thu nhỏ, phụ thu/vé 120k–300k (2023–2024)..."`. |
| `D4` | `minor` | `05` `scn_00e80ac9962c4274` | `"Cả hai bài tháng 5 và 9/2025 đều có chủ quán phản hồi ... 13/09/2026"` | `3` linked reviews are in May–Sep 2025: `rev_335a4984ea2341c5` (19/05, `OWN`), `rev_4b81d3bff57c4e35` (30/05, **no `OWN`**), `rev_a2a46c2fbfe7417d` (10/09, `OWN`). | Change to `"Hai trong ba bài (19/05/2025 và 10/09/2025) có chủ quán phản hồi cảm ơn ngày 13/09/2026."`. |
| `D5` | `minor` | `05` `scn_5db7f7b420d94b22` | `"200.000++"` | `rev_d4191d9280cf4a21`: `"pay 200,00++ to get in"` (missing one zero typo; `San Miguel 69,000++`, `300–400K` attr). | Keep `200.000++` and append `(gốc ghi "200,00++")` for audit traceability. |
| `D6` | `minor` | `06` `scn_9a6706ec377b443f` | `"Ba đánh giá 5 sao (2023–2024)"` | Linked dates: `2024-01-11`, `2024-01-27`, `2024-03-28` (none in 2023). | Change to `"Ba đánh giá 5 sao (1–3/2024)"`. |
| `D7` | `minor` | `10` `scn_59639179b3014b14` | `"từ nhà hàng kế bên"` | `rev_7c78f5b14fcc4cca`: `"This lounge is inside a restaurant and they don’t serve food from the restaurant?"` (`"kế bên"` bled from `rev_c878a4c8a17a42bc`). | Change to `"từ nhà hàng nơi khu lounge đặt bên trong (theo đánh giá 2023)"`. |
| `D8` | `minor` | `10` `scn_a914670267044bb8` | `scenario_title`: `"âm khu gần sân khấu ồn"` | `rev_36a74e02f05b448b`: `"accoustics are bad so the live music is extremely loud"` (no stage-proximity phrase; bled from `scn_df1ce8981c974752`). | Change to `"tiêu âm ồn khó trò chuyện"`. |
| `D9` | `minor` | `01` `scn_41d86f432644405d` | `"đứng ở cửa chờ tới 10 phút"` | `rev_2caf43900f934fa5`: `ORIG` `"đứng ở cửa 1 hồi lâu"`, `ATTR` `"Up to 10 min"`. | Optional polish: `"chờ tối đa 10 phút"`. |
| `D10` | `minor` | `02` `scn_05802ccc0f9b4d2e` | `"cảm ơn và hứa cải thiện"` | `rev_f2eca91c7f7641dd` `OWN 2025-09-17`: `"do our best to prepare a better atmosphere and service"`. | Optional polish: `"cảm ơn và cam kết cố gắng cải thiện"`. |
| `D11` | `minor` | `03` `scn_3a85721debfd47be` | `"đã gọi 2 ly coca và bắp vẫn bị nhắc gọi thêm phần nước"` | `rev_71867bd518a54404`: also says `"cũng lịch sự gọi 1 phần nước"` before staff requested another. | Optional polish: mention the 1 additional drink ordered by the mother. |
| `D12` | `minor` | `01` `scn_d1229d27acd54e69` | `"(Anh, Pháp, Hoa)"` | `rev_c561cc9dd81c44a3`: `"nhạc US, có nhạc Hoa, nhạc Pháp"`. | Optional polish: `"US, Pháp, Hoa"` (no substantive error). |

### Translation Observations (`0 critical · 0 major · 3 minor/info`)

| ID | Severity | Venue / `raw_review_id` | Observation | Suggested Action |
|---|---|---|---|---|
| `T1` | `minor` | `07` `rev_5f3c19dbf4704370` (`ko`) | `text_vi` omits `"생수로 바꿔 마시고"` (hostess switched to bottled water) and `"벤츠 GLE"` (Mercedes GLE). All core amounts (`200k`, `2M`, `85 USD`, `3→6`, `1.8M→7.2M`, `1.5h`) are exact. | Optional: note bottled-water switch in `text_vi`. |
| `T2` | `info` | `02` `rev_c8397608ef1342fa` (`ko`) | `text_vi` omits `'Mei mei'` / `"흰옷"` — consistent with PII/appearance hygiene (`C2`). | Keep as-is. |
| `T3` | `info` | `02`/`09` (`fr/es`, `other/es`, `ko/vi`) | Upstream `raw_reviews.language` bucket mislabels some Spanish reviews as `fr`/`other` and one bilingual KO+VI review as `ko/vi`; `original_language_raw` and `text_vi` are accurate. | Informational only (do not alter raw L1 ingestion behavior in this audit). |

---

## 5. What Could NOT Be Verified (Audit Boundaries)

1. Exhaustive manual reading of all `844` translated `text_vi` strings was NOT performed; coverage combined a strict regex anomaly scan across `844/844` rows (`0` flags) with manual verbatim comparison of `67` full reviews (`100%` of accepted translated rows cited in scenarios across all 9 venues, `100%` of translated rows for `01`/`03`/`04`/`05`, plus rare-language and tricky currency/negation/VAT rows in `02`/`06`/`07`/`09`/`10`). The `65` unlinked accepted translated rows in `09` and `5` unlinked accepted translated rows in `10` were covered by the automated scan (`0` flags), plus full manual reads of `rev_393a00f1c37c4fc6`, `rev_4a26d7c8b8694e70`, `rev_9771b7f547124db8`, `rev_bdcdeac45164488c`, `rev_bf2bc049de3d4036` and `240`-char prefix previews of `rev_9fc67e673ffc4d34`, `rev_0c9d158f43354bb9`, `rev_1435bc697386411b`, `rev_14c2390613d2483e`, `rev_288deb1547494da7`, `rev_56d12e29f7dd4d82`.
2. External/live checks outside `V2` scope: Google Maps place metadata/URLs, raw CLI export completeness, HTTP `:8765` live screenshots, Git commit hygiene, `pytest`, `public_firewall.py`, `artifact_seal.py`, PII sweeps on clean snapshots, and independent rubric scoring belong to `V1` and `V3`.
3. Sub-text nuance in `"02_mz_club_live_music.md"` / `"06_middle_cafe.md"` / `"09_the_1920s_lounge.md"` / `"10_c_bar.md"` claiming exact list of every rejected review typo caught during translation was spot-checked on key examples rather than exhaustively re-adjudicated across rejected rows.
