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

*Discovery for `DAD` and Hanoi bonus district check still in progress; `HCM` #3 (`Bến Thành Music Lounge`) exported (`exit=0`, `351` reviews) and translating; `HCM` #4 (`Blue Monkey Bar Saigon`) exporting.*
