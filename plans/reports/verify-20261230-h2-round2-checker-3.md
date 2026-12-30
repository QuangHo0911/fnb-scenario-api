# Verify Report — Handoff 2 · Round 2 Independent Re-Verification (Checker 3)

- **Run ID:** `fnb-scenario-handoff2-20261230-01`
- **Role:** `VERIFY` · Checker 3 (non-flash judgment tier, Round 2)
- **Workspace:** `/Users/apple/Products/fnb-scenario-api`
- **Acceptance IDs:** `A1`, `A2`, `C2`, `C3` · `V3`
- **Pin Checked:** `plans/pin/handoff2-wave2.sha256` (49 files)
- **Fixer Report Treated as Claims Only:** `plans/reports/fix-20261230-h2-fixer-1.md`
- **Scope:** Read-only on repo & `/Users/apple/Artifacts/`. Only this NEW report file was written (Round 1 report `verify-20261230-h2-compliance-pii-checker-3.md` untouched). All temp files placed in `/tmp/fnb_h2_r2_*` and deleted (`leftovers=[]`).

## Verdict

**`PASS (bounded)`** — All **6/6** Round 1 findings (`H2C3-01..06`) are independently verified resolved on disk and via live probes; `uv run pytest -v --cache-clear` passes **50/50** (0 skips); `public_firewall.py` returns **`AGENT_OK`**; `handoff2-wave2.sha256` passes **49/49**; all **23/23** `fnb-scenario-api/` entries (and **69/69** total sealed entries) in `/Users/apple/Artifacts/manifest.json` match SHA-256 with zero unsealed files under `fnb-scenario-api/`. Bounded caveats are listed under Unverified / Residual Notes below (including 6 unrelated unsealed `fnb-supplier-api/topvietfood/*` files causing global `artifact_seal.py verify` to exit `1`).

## Unverified Items (First)

1. **`V1` / `C1` verbatim text parity vs `rpc_00.txt`:** Outside Checker 3 scope (owned by Checker 1).
2. **Live Google Maps HTTP requests:** Not executed (offline read-only audit; zero outbound calls to Google Maps).
3. **4 `lh3.googleusercontent.com` URLs in sealed `rpc_responses/rpc_00.txt`:** Still not fetched/decoded (outside Git, sealed, zero `/a/` or `/a-/` prefixes; carried forward from Round 1).
4. **Global `/Users/apple/Artifacts` seal (`fnb-supplier-api/`):** Did NOT inspect contents or seal the 6 unrelated unsealed files under `fnb-supplier-api/topvietfood/` (outside this repo/task; Artifacts remained read-only).
5. **CLI `--max-reviews > 500`, `--rate-limit-seconds < 0`, `--timeout-seconds <= 0`:** Not blocked client-side; `max_reviews > 500` relies on API `422` (documented in `README.md:33`).

## Evidence Ledger

- **FACT:** `shasum -a 256 -c plans/pin/handoff2-wave2.sha256` exited `0` (`49/49 OK`).
- **FACT:** `uv run pytest -v --cache-clear` exited `0`: `50 passed, 1 warning in 1.98s` (0 skips; 1 pre-existing `StarletteDeprecationWarning` from `fastapi/testclient.py:1`).
- **FACT:** `python3 /Users/apple/opc/spine/public_firewall.py /Users/apple/Products/fnb-scenario-api` exited `0`: `AGENT_OK: Sạch — không thấy lộ mật khẩu/từ khóa cấm trong fnb-scenario-api`.
- **FACT:** Direct read-only SHA-256 check against `/Users/apple/Artifacts/manifest.json`: **69/69** sealed entries OK (`bad=[]`), **23/23** `fnb-scenario-api/` entries OK (`bad=[]`), **0** unsealed files under `fnb-scenario-api/`.
- **FACT:** `python3 /Users/apple/opc/spine/artifact_seal.py verify /Users/apple/Artifacts` exited `1` (`AGENT_FAIL: Phát hiện 6 sai lệch trong Artifacts`), strictly due to 6 unrelated new unsealed files under `fnb-supplier-api/topvietfood/`:
  - `topvietfood_canonical_offers.json`
  - `topvietfood_latest_raw.json`
  - `topvietfood_preview.db`
  - `topvietfood_products_table.md`
  - `topvietfood_quarantine.json`
  - `topvietfood_raw.json`
  *(Note: fixer report noted only 1 unsealed file `topvietfood_raw.json` at its run time; 5 more appeared from the concurrent `fnb-supplier-api` workflow afterward.)*
- **FACT:** `git log -n 3 --oneline` shows `HEAD` unchanged at `f0448b5` (no commit/push); `git status --short` shows 0 deleted project files; `find . -maxdepth 4 -name '*.db' -o -name '*.sqlite*' -o -name '*.har'` returned empty.
- **FACT:** Re-read `google_maps.py`, `google_maps_client.py`, `refresh.py`, and `scripts/refresh_reviews.py` in full: zero stealth plugins, zero UA spoofing, zero proxy rotation, zero fingerprint masking, zero CAPTCHA/limited-view bypass, zero retry loops.
- **FACT:** Cleanup check confirmed `list(Path('/tmp').glob('fnb_h2_r2_*')) == []`.
- **INFERENCE:** The 6 unsealed `fnb-supplier-api/topvietfood/*` files belong to a separate active workflow for `fnb-supplier-api`.
- **ASSUMPTION:** Out-of-scope follow-ups (`tenacity` in `pyproject.toml:12`, `docs/spec.md:17`, `plans/acceptance-handoff2.md:6`, and public venue metadata in tests) are accepted as deferred.

## Finding-by-Finding Re-Verification (`H2C3-01..06`)

| ID | Round 1 Sev | Status | Direct Re-Probe Evidence |
|---|---|---|---|
| `H2C3-01` | MEDIUM | **RESOLVED** | `uv run python scripts/refresh_reviews.py --source-dir /Users/apple/Artifacts/fnb-scenario-api --businesses-file /tmp/fnb_h2_r2_biz.json --dry-run` exited `0`, discovered `workshop_coffee_reviews_raw.json`, printed `ChIJdyfroEYvdTER2m7eTz44Bns  dry_run  20  0  0  0  0  dry-run: skipped POST /v1/ingest/reviews`. `scripts/refresh_reviews.py:45-50` and `README.md:27` accurately document `<business_id>.json`, `<business_id>_reviews_raw.json`, and metadata fallback. |
| `H2C3-02` | MEDIUM | **RESOLVED** | `fetch_businesses_from_api` rejected `page_size` in `(0, 201, -1, True)` with `ValueError`; raised `RuntimeError: Pagination exceeded max_pages=2 on /v1/raw-reviews` on infinite mock; issued ONLY `GET` requests (`[('GET', '/v1/raw-reviews'), ('GET', '/v1/scenarios')]`); merged newest `source.business_url` override (stripping `utm_source=x`), ignored uningested `b_unknown`, and kept timestamped override over later untimestamped entry (`SecondWithTs`). |
| `H2C3-03` | MEDIUM | **RESOLVED** | `strip_author_pii_fields` stripped `authorName`, `profileUrl`, `data-review-id`, `contrib.id`, `Profile Photo URL`, nested `author_name`, nested `owner_response.author`, list item `userId`, tuple dict `avatar`, and nested `reviewerId` under `None` key, while keeping scalar `123` and `None.safe`. `orig == snapshot_before` confirmed zero input mutation. |
| `H2C3-04` | LOW | **RESOLVED (bounded)** | `detect_block_signal` caught `401`, `451`, `accounts.google.com`, `consent.google.com`, `login.accounts.google.com`, and HTML-escaped `You&#39;re seeing a limited view of Google Maps` at 50 KB offset, stripping all query strings/fragments (`TOK1`..`TOK5`, `#frag`) from output. `fetch_public_place_page` on `403` stripped `token=SEC99#f` from both `SourceBlockedError.reason` and `.url`. *Bounded note:* `_MAX_BODY_SCAN_CHARS = 200_000` (probe at 210 KB returned `None`, mitigated in CLI by unconditional `SourceBlockedError` in `make_live_probe_fetcher`). |
| `H2C3-05` | LOW | **RESOLVED (bounded)** | `import sys` absent from `scripts/refresh_reviews.py`. JSON & CSV duplicate `business_id` deduped (`len=2` of `3` JSON; `len=1` of `2` CSV). String `raw_secondary_categories` rejected (`ValueError`) in JSON loader and adapter. `load_snapshot_reviews` rejected `max_reviews` `0`/`-1`. CLI `--max-reviews 0` and `-1` exited `2`. CLI with `b_bad` (`location="SGN"`) + `b_ok` exited `1`, logged `b_bad` as `error` and continued to `b_ok` (`dry_run`). API `422`/`500` → `halted=False`, `['error', 'ok', 'ok']`; API `403`/`429` → `halted=True`, `['blocked']`. *Bounded note:* `--rate-limit-seconds -1` is not rejected by `argparse` (treated as no sleep because `rate_limit_seconds > 0` check skips sleep). |
| `H2C3-06` | LOW | **RESOLVED (deferred out-of-scope noted)** | All **10/10** CLI flags from `build_parser()` appear in `README.md` (`missing_in_readme == []`), along with exit codes `0`/`1`/`2`, `uv run python` requirement, snapshot rules, and fail-closed live probe. `connectors/README.md` matches recursive `strip_author_pii_fields`, `401`/`451`/`accounts`/`consent`/query stripping. Naive ISO `"2026-12-20"` and `"2026-12-20T10:15:00"` both received `tzinfo=UTC`; `"a week ago"`, `"2 months ago"`, and `""` returned `None`. Deferred follow-ups (explicitly outside wave-2 fix scope): unused `tenacity` in `pyproject.toml:12`, `docs/spec.md:17` wording, `plans/acceptance-handoff2.md:6` base commit note, and public venue names in tests. |

## Weakest Link (1 line)

Global `artifact_seal.py verify /Users/apple/Artifacts` currently exits `1` due to 6 unrelated unsealed files under `fnb-supplier-api/topvietfood/` (zero impact on `fnb-scenario-api/`'s 23/23 intact sealed artifacts).

## Unresolved Questions

1. Should `fnb-supplier-api`'s owning workflow seal the 6 new `topvietfood/*` files so global `artifact_seal.py verify /Users/apple/Artifacts` returns `AGENT_OK` again?
2. Should a future cleanup task remove unused `tenacity` from `pyproject.toml:12`, sync `docs/spec.md:17`, and optionally add `argparse` lower-bound validation for `--rate-limit-seconds >= 0`, `--timeout-seconds > 0`, and `--max-reviews <= 500`?

Status: PASS_BOUNDED
