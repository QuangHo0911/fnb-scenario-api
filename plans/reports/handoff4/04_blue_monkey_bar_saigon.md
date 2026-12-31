# Handoff 4 — Business 04: Blue Monkey Bar Saigon (`HCM`)

- **City / District:** `HCM` · `An Khánh`
- **Address (Maps):** `Hẻm 199m Nguyễn Văn Hưởng, An Khánh, Hồ Chí Minh 713000, Vietnam`
- **Primary Category (Maps verbatim):** `Live music bar` → `gcid:live_music_bar`
- **Status (Maps):** Open (`Open · Closes 2 AM`)
- **`place_id` / `business_id` (`ChIJ...`):** `ChIJL529z7UndTER2pKWcTPXdRg` (protobuf-derived & round-trip verified against Maps `ftid`)
- **`source_place_id` (`ftid`):** `0x317527b5cfbd9d2f:0x1875d733719692da`
- **Clean URL:** `https://www.google.com/maps/place/Blue+Monkey+Bar+Saigon/@10.813641,106.7334308,17z/data=!3m1!4b1!4m6!3m5!1s0x317527b5cfbd9d2f:0x1875d733719692da!8m2!3d10.813641!4d106.7334308!16s%2Fg%2F11yn8j412k`

## Export → Ingest → Translate → Dedupe

| Metric | Value |
|---|---|
| `google_reviews_cli.py` exit | `0` (`completed`, `40.7s`, `sort=newest`, `mode=hollow`) |
| Exported unique reviews | `131` (`with_attrs=97`, `with_owner=117`) |
| Empty text skipped | `74` |
| Written to clean snapshot (L1) | `57` (`0` forbidden PII keys) |
| Pass 1 ingest (`acc / rej / quar / dup`) | `3 / 52 / 2 / 0` (`min_score=50`, `max_age_days=null`) |
| Local translation (`text_en` pivot + `text_original` check) | `2/2` (`0` acc, `2` rej, `0` err) |
| Open quarantine | `0` |
| Pass 2 dedupe (`new / dup`) | `0 / 57` (`0/0/0/57`) |
| Final L1 `accepted` | `3` (`3★: 1`, `4★: 1`, `5★: 1`) |
| `owner_response` (`L1 / accepted / linked scn`) | `56 / 3 / 3` |

## Scenarios (Layer 2 via Live `POST /v1/scenarios`)

- **Count:** **`3`** (`1 negative · 1 mixed · 1 positive` — constrained honestly by `3` accepted reviews at `min_score=50`; threshold not lowered)
- **Review links:** `3` unique disjoint links (`is_synthesized=false`, `1` review/scenario, **`3/3` include `owner_response`**)
- **`quality_score`:** avg **`64.67`** (`50–93`)
- **Coverage:** **`7/10` aspects** · **`7/10` journey_stages**
- **Summary cross-check:** `GET /v1/businesses/ChIJL529z7UndTER2pKWcTPXdRg/summary` → `scenario_count = 3`, `total_reviews = 57`

| # | Scenario ID | Sentiment | Rating Avg | `q` | Links | Title |
|---:|---|---|---:|---:|---:|---|
| 1 | `scn_5db8f80b8110421e` | `negative` | `3.0` | `50` | `1` | Thiếu điều phối quầy bar khiến khách chờ đồ uống quá lâu phải bỏ về; quán xin lỗi cải thiện quy trình |
| 2 | `scn_90d6ae8d434e48d2` | `mixed` | `4.0` | `93` | `1` | Đêm nhạc Mexico sôi động, đồ uống và phục vụ tốt nhưng món mực chiên chờ 40–60 phút bị nguội rồi cháy |
| 3 | `scn_b9552a3f36874eb0` | `positive` | `5.0` | `51` | `1` | Không gian vintage, ban nhạc sôi động, cocktail đa dạng và nhân viên thân thiện với mức giá dễ chịu |

## Builder Draft Rubric (`plans/rubric-scenario-api-live-music-bar.md`)
*(Draft only — independent grading by Checker 3; honest Bậc 1 on C3 due to `< 5` scenarios caused by genuine `3` accepted reviews)*

| C1 (`/20`) | C2 (`/15`) | C3 (`/25`) | C4 (`/25`) | C5 (`/15`) | Draft Total |
|---:|---:|---:|---:|---:|---:|
| `15.0` (Bậc 3) | `15.0` (Bậc 4) | `6.25` (Bậc 1; `n=3 < 5` accepted limit) | `12.5` (Bậc 2; `1` link/scn, `q_avg=64.67`) | Chờ screenshot A4 | Chờ A4 + V3 |

## External Artifact SHA-256 (outside Git)
- `/Users/apple/Artifacts/google-reviews-cli/blue-monkey-bar-saigon/blue-monkey-bar-saigon_31-12-2026_reviews.json`: `000b4c4c3af46e3e80d559f2fc9de1ab5514f398f85abd02713b096aa8d0d379`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_04_blue_monkey_bar_saigon_clean.json`: `bd145b6d52198b1d4d0f784c0c5dff849f788f7d8370d4f74fd06ad81976aeed`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_04_blue_monkey_bar_saigon_dedupe_pass2.json`: `659d9762b5cbda42cfb22b2e8b8e07c45c555ebd76e48fb210d7d22fe47c8da7`
- `/Users/apple/Artifacts/fnb-scenario-api/handoff4/h4_04_scenarios_v1.json`: `1fdaacc209acedc3dcd82a8f27420fb743510ab62f4c3e5007557ed544353ee1`
