# Handoff 4 Summary — Scaling `gcid:live_music_bar` (15 Venues Target)

- **Run ID:** `fnb-scenario-handoff4-20261231-01`
- **Base commit:** `a5401d3a5abd09491711589545801ec7526e40fe`
- **Live API:** `http://127.0.0.1:8765` (PID `82676`, `fnb_scenarios_combined.db`)
- **Pre-run DB SHA-256:** `51c6240e76c303a14b7f24bea13cc1c56aebbb3b34939405db032ac98e88126b` (`51` scenarios = `13` Workshop + `38` across 3 `gcid:live_music_bar`, `6,490` raw_reviews)
- **Pre-run backup DB:** `/Users/apple/Artifacts/fnb-scenario-api/fnb_scenarios_combined_backup_pre_handoff4.db` (`chmod 600`, SHA-256 `c37db29699127f50cac7a521b991869959914139ad99317bbcd0289a44ebfd18`)

## Completed New Venues

| # | City | Business Name | `place_id` (`ChIJ...`) | Export Exit | Raw / L1 / Acc | Quar Translated | Dedupe P2 | Scenarios | `q_avg` | Aspects / Stages | Report |
|---:|---|---|---|---:|---|---:|---|---:|---:|---|---|
| 01 | `HCM` | Phòng trà Vừng ơi mở ra | `ChIJrydL4UQvdTERVpLsRU7G2Yo` | `0` (`completed`) | `693 / 377 / 44` | `3/3` | `0/377` | `13` (`5/4/4`) | `60.38` | `10/10 · 9/10` | [01_phong_tra_vung_oi_mo_ra.md](01_phong_tra_vung_oi_mo_ra.md) |
| 02 | `HCM` | MZ Club - Live Music | `ChIJzfA75jwvdTERNtCH4CU0HIA` | `0` (`completed`) | `534 / 298 / 32` | `40/40` | `0/298` | `12` (`2/4/6`) | `59.08` | `9/10 · 10/10` | [02_mz_club_live_music.md](02_mz_club_live_music.md) |
| 03 | `HCM` | Bến Thành Music Lounge | `ChIJ86SLou0vdTER8ScdhpwGUDc` | `0` (`completed`) | `351 / 200 / 46` | `2/2` | `0/200` | `14` (`5/4/5`) | `63.29` | `10/10 · 10/10` | [03_ben_thanh_music_lounge.md](03_ben_thanh_music_lounge.md) |
| 04 | `HCM` | Blue Monkey Bar Saigon | `ChIJL529z7UndTER2pKWcTPXdRg` | `0` (`completed`) | `131 / 57 / 3` | `2/2` | `0/57` | `3` (`1/1/1`) | `64.67` | `7/10 · 7/10` | [04_blue_monkey_bar_saigon.md](04_blue_monkey_bar_saigon.md) |
| 05 | `HAN` | MIKEY'S ROCK CITY - Philippine Bar & Restaurant Hanoi, Vietnam | `ChIJgbmqORqrNTERlxd9HTk5Acc` | `0` (`completed`) | `357 / 196 / 16` | `5/5` | `0/196` | `9` (`3/2/4`) | `58.00` | `10/10 · 7/10` | [05_mikeys_rock_city.md](05_mikeys_rock_city.md) |
| 06 | `HAN` | MIDDLE CAFE - LIVEMUSIC BAR | `ChIJuaPNwrmrNTERtTXlW9WDkRw` | `0` (`completed`) | `246 / 195 / 21` | `17/17` | `0/195` | `9` (`3/1/5`) | `61.89` | `9/10 · 10/10` | [06_middle_cafe.md](06_middle_cafe.md) |
| 07 | `HAN` | Angela Hanoi - Dance Show & Live Music Bar | `ChIJMSax9XqrNTERcpcUMwHFfNo` | `0` (`completed`) | `74 / 55 / 2` | `28/28` | `0/55` | `2` (`1/0/1`) | `55.50` | `6/10 · 4/10` | [07_angela_hanoi.md](07_angela_hanoi.md) |
| 08 | `HAN` | Son Ca Music Cafe | `ChIJCfLRX6RTNDERnrITwqSSIx8` | `0` (`completed`) | `12 / 1 / 0` | `0` | `0/1` | `0` (0 acc) | `—` | `0/10 · 0/10` | [08_son_ca_music_cafe.md](08_son_ca_music_cafe.md) |
| 09 | `DAD` | The 1920's Lounge | `ChIJp5h-DjMYQjERTMBHOnlub0o` | `0` (`completed`) | `4,341 / 3,156 / 224` | `626/626` | `0/3,156` | `14` (`5/4/5`) | `67.86` | `10/10 · 10/10` | [09_the_1920s_lounge.md](09_the_1920s_lounge.md) |
| 10 | `DAD` | C Bar | `ChIJh8C0GlYXQjERhjmDp-ik-Uc` | `0` (`completed`) | `659 / 446 / 42` | `121/121` | `0/446` | `13` (`4/4/5`) | `64.85` | `10/10 · 10/10` | [10_c_bar.md](10_c_bar.md) |
| 11 | `DAD` | Phòng trà Lãng Du | `ChIJGe5uEQAZQjERMlkZKL3-XcI` | `0` (`completed`) | `13 / 7 / 0` | `0` | `0/7` | `0` (0 acc) | `—` | `0/10 · 0/10` | [11_phong_tra_lang_du.md](11_phong_tra_lang_du.md) |

*ALL `11/11` newly discovered verified `gcid:live_music_bar` venues processed & committed locally (`4 HCM + 4 HAN + 3 DAD`, `14` total w/ Handoff 3). Next: A4 retina Swagger UI screenshots, Artifact seal, and 3-checker parallel verification.*
