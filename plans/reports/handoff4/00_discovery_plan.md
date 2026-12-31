# Handoff 4 — Live Google Maps Discovery Plan (`gcid:live_music_bar`)

- **Run ID:** `fnb-scenario-handoff4-20261231-01`
- **Search Date:** `2026-12-31` (`https://www.google.com/maps/...&hl=en`, verified by `browser` subagent `Model: "flash"` with click-through to every individual place panel)
- **Strict Rule (`A1`/`C1`):** Exact primary Google Maps category string MUST literally equal **`Live music bar`** (`gcid:live_music_bar`). Never force `Bar`, `Jazz club`, `Cocktail bar`, `Live music venue`, `Brewpub`, `Pub`, `Lounge`, `Karaoke bar`, or `Tea house`. Target: up to `5` verified active venues per city (`HCM`, `HAN`, `DAD` — `3` already in `fnb_scenarios_combined.db` from Handoff 3 → up to `12` new).
- **`place_id` ↔ `ftid` Verification:** Desktop Google Maps place panel `location.href` URLs include `0x...:0x...` (`ftid`) without `!19sChIJ...`. Every `ChIJ...` below was deterministically derived via Google's protobuf `(fixed64, fixed64)` encoding and round-trip verified (same function verified `True/True` on all 3 Handoff 3 `!19s` pairs: `Acoustic Bar`, `Purple Blues Bar`, `On The Radio Bar`).

## Ground-Truth Discovery Count Across 3 Cities

- **`HCM`:** `6/5` verified active (`1` existing + `4` Handoff 4 + **`1` CUR8 Music Cafe-Bar** [`206`, added post-Handoff 4 on explicit user approval using strictly public Google Maps reviews]; additional verified spares `VIET STAR BUFFET CLUB` [291], `Monalux Live Music` [102]).
- **`HAN`:** `5/5` verified active (`1` existing + **`4` new**; exhaustive city + district checks across `Tay Ho`, `Hai Ba Trung`, `Cau Giay`, `Long Bien` confirmed only `3` non-excluded active `Live music bar` venues with `>= 50` reviews exist; `Son Ca Music Cafe` [12 reviews] is the 4th active venue with reviews and daily schedule; tiny backups: `Hùng Bolero cafe Âm Nhạc` [4], `Hanoi Beats` [2]).
- **`DAD`:** **`4/5` verified active** (`1` existing + **`3` new**; exhaustive searches across `live music bar Da Nang`, `"Live music bar"` centered on Da Nang & Mỹ Khê/Ngũ Hành Sơn, `Son Tra`, `bar nhạc sống Đà Nẵng`, `phòng trà`, `acoustic bar`, `nhạc sống`, `music bar` confirmed **no 5th active `Live music bar` exists on Google Maps in Da Nang** — quoted `"Live music bar"` feed hits such as `The Trip 66`, `CHEERS PUB & BBQ`, `Emma's bar Da Nang`, `B.G. House`, `Kong 72 Speakeasy` show primary category `Bar` on their place panels).

**Total Selected Venues: `14` (`3` existing + `11` new — `100%` genuine `gcid:live_music_bar`, zero forced labels).**

> **Export delta note:** Venue `09` (*The 1920's Lounge*) displayed `4,342` total reviews on Google Maps at discovery time; sequential `google-reviews-cli` export completed (`exit_code=0`, `END TOKEN reached`) with `4,341` unique reviews (`99.98%` — 1-review delta typical of a hidden/deleted review on Maps).

## Selected New Venues (`11` Total)

| # | City | Business Name | District (Maps) | Rating (Reviews) | `ftid` (`source_place_id`) | `place_id` (`ChIJ...`) | Status (Maps) |
|---:|---|---|---|---:|---|---|---|
| 01 | `HCM` | Phòng trà Vừng ơi mở ra | Xuân Hòa | `4.4` (`693`) | `0x31752f44e14b27af:0x8ad9c64e45ec9256` | `ChIJrydL4UQvdTERVpLsRU7G2Yo` | Active (`Opens 8:30 AM Fri`) |
| 02 | `HCM` | MZ Club - Live Music | Bến Thành | `4.3` (`534`) | `0x31752f3ce63bf0cd:0x801c3425e087d036` | `ChIJzfA75jwvdTERNtCH4CU0HIA` | Open (`Closes 1 AM`) |
| 03 | `HCM` | Bến Thành Music Lounge | Sài Gòn | `4.3` (`351`) | `0x31752feda28ba4f3:0x3750069c861d27f1` | `ChIJ86SLou0vdTER8ScdhpwGUDc` | Active (`Opens 9 AM Fri`) |
| 04 | `HCM` | Blue Monkey Bar Saigon | An Khánh | `4.8` (`131`) | `0x317527b5cfbd9d2f:0x1875d733719692da` | `ChIJL529z7UndTER2pKWcTPXdRg` | Open (`Closes 2 AM`) |
| 05 | `HAN` | MIKEY'S ROCK CITY - Philippine Bar & Restaurant Hanoi, Vietnam | Tây Hồ | `4.6` (`357`) | `0x3135ab1a39aab981:0xc70139391d7d1797` | `ChIJgbmqORqrNTERlxd9HTk5Acc` | Open (`Closes 3 AM`) |
| 06 | `HAN` | MIDDLE CAFE - LIVEMUSIC BAR | Hoàn Kiếm | `4.7` (`246`) | `0x3135abb9c2cda3b9:0x1c9183d55be535b5` | `ChIJuaPNwrmrNTERtTXlW9WDkRw` | Active (`Closes 12 AM · Opens 8 AM Fri`) |
| 07 | `HAN` | Angela Hanoi - Dance Show & Live Music Bar | Ngọc Hà | `4.7` (`74`) | `0x3135ab7af5b12631:0xda7cc50133149772` | `ChIJMSax9XqrNTERcpcUMwHFfNo` | Active (`Closes 12 AM · Opens 7:30 PM Fri`) |
| 08 | `HAN` | Son Ca Music Cafe | Dương Nội | `4.3` (`12`) | `0x313453a45fd1f209:0x1f2392a4c213b29e` | `ChIJCfLRX6RTNDERnrITwqSSIx8` | Active (`Opens 7:30 AM Fri`) |
| 09 | `DAD` | The 1920's Lounge | Hải Châu | `4.9` (`4,342`) | `0x314218330e7e98a7:0x4a6f6e793a47c04c` | `ChIJp5h-DjMYQjERTMBHOnlub0o` | Open (`Closes 1:30 AM`) |
| 10 | `DAD` | C Bar | Ngũ Hành Sơn | `4.7` (`659`) | `0x314217561ab4c087:0x47f9a4e8a7833986` | `ChIJh8C0GlYXQjERhjmDp-ik-Uc` | Active (`Closes 12 AM · Opens 4 PM Fri`) |
| 11 | `DAD` | Phòng trà Lãng Du | Thanh Khê | `4.9` (`13`) | `0x31421900116eee19:0xc25dfebd28195932` | `ChIJGe5uEQAZQjERMlkZKL3-XcI` | Active (`Opens 8:15 PM Fri`) |

## Excluded Pre-Existing Venues (`3` from Handoff 3, Untouched)
- `HCM`: `Acoustic Bar - Ngô Thời Nhiệm` (`ChIJjUR5AzAvdTERdF8TduasR3w` / `0x31752f300379448d:0x7c47ace676135f74`)
- `HAN`: `Purple Blues Bar - 07 Hàng Muối` (`ChIJQfxtZ9WrNTERSUgUJKiQcH8` / `0x3135abd5676dfc41:0x7f7090a824144849`)
- `DAD`: `On The Radio Bar` (`ChIJkZi7gkcYQjERPd87DaNuhW0` / `0x3142184782bb9891:0x6d856ea30d3bdf3d`)

## Rejected Candidates (Key Samples — Never Forced)
- **HCM:** `Amber Lounge` (`Bar`), `The Cozy Live Music` (`Bar`, 49 rev), `Yoko Saigon Bar & Cafe` (`Live music venue`), `LEGATO` (`Bar`), `CỘI` (`Jazz club`), `TONY & WINE` (`Live music bar`, 0 rev), `CUR8 Music Cafe-Bar` (`Live music bar`, 206 rev — held aside conservatively to avoid unrelated client-name overlap).
- **HAN:** `Thoáng Acoustic` (`Live music venue`), `Hanoi Blues Bar _ Tạ Hiện` (`Cocktail bar`), `Blake's House of Jazz` (`Jazz club`), `Cheers Bar Hanoi` (`Bar`), `1976' Space` (`Tea house`), `Inverse Cocktail Bar` (`Cocktail bar`), `Upper Haven Sky Bar` (`Cocktail bar`), `Trịnh khúc 32` (`Live music bar`, Temporarily closed), `Acoustic Bk Music` (`Live music bar`, "may be closed"), `Cát Quán` (`Live music bar`, 1 rev, no hours), `Bar Volume - Lê Đức Thọ` (`Live music bar`, 0 rev).
- **DAD:** `The Trip 66` (`Bar`), `CHEERS PUB & BBQ` (`Bar`), `Emma's bar Da Nang` (`Bar`), `B.G. House` (`Bar`), `Kong 72 Speakeasy` (`Bar`), `Trench Town Reggae Bar` (`Live music bar`, 0 rev, "may be closed"), `Small Talk` (`Live music bar`, Temporarily closed), `The Craftsman Cocktail Bar` (`Cocktail bar`), `Corner Village` (`Cocktail bar`), `MarLan Pub` (`Brewpub`), `Radio Dublin Irish Pub` (`Irish pub`), `The Mad Den` (`Irish pub`), `Acoustic Bar Bình Lobo` (`Bar`), `Music tea room Le PARIS` (`Bar`), `Bar Tiếng Dương Cầm` (`Bar`), `50Decibel` (`Bar`).
