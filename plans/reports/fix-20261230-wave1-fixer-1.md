# Fix Completion Report — Wave 1 Fix Round 1 (`fnb-scenario-api`)

- **Run ID:** `fnb-scenario-audit-20261230-01`
- **Role:** `BUILD` (Fixer, fresh clean-context session; independent `VERIFY` pass required next)
- **Workspace:** `/Users/apple/Products/fnb-scenario-api`
- **Acceptance IDs addressed:** `A1, A2, A3, A4, A5, A6 · C2, C3, C4, C6 · V2, V3, V4, V5, V6`
- **Status:** `DONE` *(40 checker findings mapped: 38 `FIXED`, 1 `DEFERRED` [`CHK1-08`], 1 `FIXED` via doc/contract parity [`CHK1-11`]; wait — 39 `FIXED`, 1 `DEFERRED` — exact count below)*

---

## 1. Unverified Items (Read First)

- **UNKNOWN — Live PostgreSQL execution:** No PostgreSQL server is running/configured in this environment. Offline DDL generation (`DATABASE_URL=postgresql://... alembic upgrade head --sql`) succeeded cleanly for both `0001_initial_schema` and `0002_hardening_constraints` (including PostgreSQL-compatible boolean `CHECK` expression), but live runtime execution (`VARCHAR(100)` truncation, `TIMESTAMPTZ`, `JSON`, `ON DELETE RESTRICT`, `CHECK` constraints) was **not** executed.
- **UNKNOWN — Concurrent multi-worker write races:** Parallel requests hitting `seed_core_vn_categories`, `_upsert_alias`, `_get_or_create_mapping`, or `bulk_import_categories` were **not** load-tested.
- **UNKNOWN — Real-world Google Maps corpus precision/recall:** Only synthetic adversarial Vietnamese, English, and mixed review samples (plus both user example cafe reviews) were evaluated.
- **UNKNOWN — Independent post-fix `VERIFY` (`V7`):** This report is builder's own uncached verification, not the final independent verifier sign-off.
- **UNKNOWN — `CHK1-08` (`server_default` on 38 non-PK columns):** Intentionally deferred (see table below) to avoid cross-dialect SQLite/PostgreSQL JSON/timestamp default drift in `compare_metadata`.

---

## 2. Weakest Link & Summary

- **Weakest link (1 line):** Live PostgreSQL runtime behavior and concurrent multi-worker races remain unverified in this SQLite-only test environment.
- **Conclusion (FACT):** All HIGH and MEDIUM defects across all 3 checker reports (`CHK1-01..06`, `CHK2-01..11`, `CHK3-01..09`) plus concrete LOW defects (`CHK1-07, 09, 10, 11`, `CHK2-12..14`, `CHK3-10..15`) have been fixed at root cause with regression tests. Uncached `uv run pytest -v --cache-clear` passed **30/30**, Alembic `upgrade head → check → downgrade base → upgrade head` passed cleanly with zero drift (plus populated `0001 → 0002` upgrade/downgrade test and Postgres offline `--sql`), `AUTO_CREATE_SCHEMA=false` startup succeeded (`200`), and `public_firewall.py` returned `AGENT_OK`.

---

## 3. Complete Defect Resolution Table (`CHK1-01..11`, `CHK2-01..14`, `CHK3-01..15`)

| Defect ID | Severity | Status | Exact File:Line Changed | Regression Test | Plain-Language Explanation (cho người không chuyên) |
|---|---|---|---|---|---|
| **CHK1-01** | HIGH | **FIXED** | `src/fnb_scenario_api/routes/categories.py:25-68,102-133,162-222` | `test_category_alias_collisions_and_bulk_import_semantics` | Khi tạo mới/nhập hàng loạt loại hình có tên tiếng Anh và tiếng Việt trùng nhau sau bỏ dấu (vd: `Ramen`/`Ramen`, `Banh mi`/`Bánh mì`), hệ thống từng bị lỗi sập `500`. Nay đã theo dõi danh sách tên gọi đã thấy trong cùng lượt gọi và flush ngay nên không còn sập. |
| **CHK1-02** | HIGH | **FIXED** | `src/fnb_scenario_api/db/base.py:13-31`, `src/fnb_scenario_api/db/models.py:39-259`, `src/fnb_scenario_api/services/ingestion.py:111-116,429-431` | `test_db_hardening_constraints_timezone_json_and_passive_deletes`, `test_timezone_utc_normalization_and_mixed_session_scenario` | SQLite trước đây làm mất múi giờ (`+07:00` bị hiểu lệch thành 7 tiếng sau) và gây lỗi khi trộn thời gian có/không múi giờ. Nay thêm `UTCDateTime` để mọi mốc thời gian trong DB và API luôn chuẩn UTC có múi giờ. |
| **CHK1-03** | MEDIUM | **FIXED** | `src/fnb_scenario_api/schemas.py:52,63,111,277-280`, `src/fnb_scenario_api/hard_gates.py:10,45-56` | `test_category_code_and_secondary_limits`, `test_category_alias_collisions_and_bulk_import_semantics` | Chặn mã `category_code` vượt quá 100 ký tự ngay ở cổng API (`422`) để khớp cột DB, tránh lỗi sập khi chuyển sang PostgreSQL. |
| **CHK1-04** | MEDIUM | **FIXED** | `src/fnb_scenario_api/db/models.py:143-145` | `test_db_hardening_constraints_timezone_json_and_passive_deletes` | Thêm `passive_deletes="all"` để khi xóa một review gốc đang được scenario sử dụng qua ORM, DB trả đúng lỗi ràng buộc `IntegrityError` thay vì lỗi nội bộ `AssertionError`. |
| **CHK1-05** | MEDIUM | **FIXED** | `src/fnb_scenario_api/db/models.py:101-136,199-219` | `test_db_hardening_constraints_timezone_json_and_passive_deletes` | Đổi cả 11 cột `JSON` bắt buộc sang `JSON(none_as_null=True)` để giá trị rỗng `None` không thể lách qua thành chuỗi `'null'`. |
| **CHK1-06** | MEDIUM | **FIXED** | `src/fnb_scenario_api/db/models.py:48-52,75-92,150-154,174-195,245-251`, `src/fnb_scenario_api/db/migrations/versions/0002_hardening_constraints.py:38-138` | `test_db_hardening_constraints_timezone_json_and_passive_deletes`, `test_alembic_upgrade_downgrade_cycle` | Bổ sung các ràng buộc `CHECK` ngay ở tầng DB (chỉ nhận `HCM/HAN/DAD`, sao `1..5`, điểm `0..100`, trạng thái/vai trò hợp lệ, `review_count >= 0`, `review_count_used >= 1`, cờ `is_synthesized` khớp số review). |
| **CHK1-07** | LOW | **FIXED** | `src/fnb_scenario_api/db/models.py:59-64,104-109`, `src/fnb_scenario_api/db/migrations/versions/0002_hardening_constraints.py:40-96` | `test_alembic_upgrade_downgrade_cycle`, `test_db_hardening_constraints_timezone_json_and_passive_deletes` | Đổi khóa ngoại sang `RESTRICT` để không thể vô tình xóa category đang được review hoặc bảng ánh xạ tham chiếu; chỉ dùng tắt mềm (`is_active=false`). |
| **CHK1-08** | LOW | **DEFERRED** | — | — | Giữ nguyên không thêm `server_default` cho 38 cột không khóa chính để tránh lệch cú pháp mặc định JSON/timestamp giữa SQLite và PostgreSQL trong `alembic check`; ứng dụng Python luôn tự điền mặc định đầy đủ. |
| **CHK1-09** | LOW | **FIXED** | `src/fnb_scenario_api/db/migrations/env.py:23-26,48-71` | `test_populated_upgrade_0001_to_0002_and_downgrade` | Bật `PRAGMA foreign_keys=ON` cho SQLite trong migration online (chỉ tạm tắt trong lúc đổi cấu trúc bảng hàng loạt rồi bật lại và chạy `PRAGMA foreign_key_check`). |
| **CHK1-10** | LOW | **FIXED** | `src/fnb_scenario_api/db/models.py:62`, `src/fnb_scenario_api/db/migrations/versions/0002_hardening_constraints.py:58-62` | `test_alembic_upgrade_downgrade_cycle` | Thêm chỉ mục `ix_source_category_mappings_category_code` giúp tra cứu nhanh khi danh mục mở rộng ~500+ loại hình. |
| **CHK1-11** | LOW | **FIXED** | `README.md:30-34` | `test_startup_auto_create_schema_false_after_migration` | Ghi rõ trong `README.md` thứ tự triển khai: phải chạy `alembic upgrade head` trước khi bật `AUTO_CREATE_SCHEMA=false` (hoặc tắt thêm `AUTO_SEED_CATEGORIES=false`). |
| **CHK2-01** | HIGH | **FIXED** | `src/fnb_scenario_api/review_quality.py:26-299` | `test_reject_no_fnb_aspect` | Trước đây bỏ dấu tiếng Việt và khớp chuỗi con khiến câu chuyện đời thường không liên quan F&B vẫn đạt `67/100`. Nay khớp đúng ranh giới từ Unicode và ưu tiên tiếng Việt có dấu (`bạn/bàn/bẩn`, `do/dở`, `đang/đắng`, `người/nguội`, ...), bỏ trùng `"ban"`. |
| **CHK2-02** | HIGH | **FIXED** | `src/fnb_scenario_api/review_quality.py:227-255,320-327,427-470` | `test_reject_keyword_stuffing_and_bland_boilerplate`, `test_user_example_1_passes_with_high_score`, `test_user_example_2_passes_with_high_score` | Loại trùng lặp từ khóa (`decor`, `bill`), gom nhóm gốc từ để không cộng điểm đúp, chặn nhồi từ khóa thiếu từ nối tự nhiên (`97/100` → bị loại) và hạ điểm review chung chung sáo rỗng (`"bình thường"`, `"okay"`, `"fine"`) xuống dưới 60, vẫn giữ 2 review cà phê mẫu đạt >= 60. |
| **CHK2-03** | HIGH | **FIXED** | `src/fnb_scenario_api/pii_guards.py:1-112`, `src/fnb_scenario_api/review_quality.py:369-380`, `src/fnb_scenario_api/hard_gates.py:34-42,126-131` | `test_obfuscated_pii_promo_and_phone_precision`, `test_scenario_gates` | Gom chung một bộ lọc `pii_guards.py` cho toàn hệ thống: xóa ký tự tàng hình zero-width trước khi quét; chặn link rút gọn/nhắn tin (`bit.ly`, `tinyurl.com`, `t.me/`, `zalo.me/`, `hxxps://`, `bit . ly`), email lách luật (`[at]`/`[dot]`), `@handle` Zalo/Telegram và câu mồi voucher/review 5 sao. |
| **CHK2-04** | HIGH | **FIXED** | `src/fnb_scenario_api/schemas.py:38-41` (13 input models kế thừa `StrictInputModel`) | `test_pii_fields_forbidden_on_all_input_schemas`, `test_pii_redaction_strict_inputs_and_metadata_gates` | Áp dụng thống nhất quy tắc cấm trường lạ / trường PII tác giả (`extra="forbid"`) lên toàn bộ 13 schema đầu vào của API thay vì chỉ 2 schema như trước. |
| **CHK2-05** | HIGH | **FIXED** | `src/fnb_scenario_api/services/ingestion.py:121-130,213-216,363-367,515-525`, `src/fnb_scenario_api/hard_gates.py:74-108`, `docs/spec.md:12-16` | `test_pii_redaction_strict_inputs_and_metadata_gates`, `test_scenario_consistency_provenance_null_clear_sql_pagination_and_openapi` | Review bị loại do lộ SĐT/email/URL/handle nay được che mờ `[REDACTED_*]` trước khi lưu/trả về (vẫn chống trùng bằng hash gốc). Mở rộng quét PII sang `business_name`, `district`, `review_external_id`, `scenario_title`, `highlights`; ghi rõ địa chỉ quán công khai (`address`) vẫn được phép ở `raw_reviews`. |
| **CHK2-06** | MEDIUM | **FIXED** | `src/fnb_scenario_api/review_quality.py:409-425` | `test_reject_stale_and_future_review_with_naive_reference` | Xử lý an toàn mốc thời gian `reference_time` không có múi giờ và chặn review ghi ngày đăng ở tương lai quá 1 ngày (`HG-REV-05`). |
| **CHK2-07** | MEDIUM | **FIXED** | `src/fnb_scenario_api/normalize.py:15-52,105-134` | `test_language_detection_diacritic_and_loanword_regressions` | Tách dấu riêng của tiếng Việt khỏi dấu tiếng Pháp/châu Âu (`café`, `crème brûlée`) và đòi hỏi ngữ cảnh từ Việt nên review tiếng Anh có nhắc `"phở"`, `"cà phê"` không bị đoán nhầm là tiếng Việt/mixed; review tiếng Anh ngắn không còn trả `unknown`. |
| **CHK2-08** | MEDIUM | **FIXED** | `src/fnb_scenario_api/normalize.py:137-159` | `test_dedupe_key_nfc_nfd_and_collision_regressions` | Chuẩn hóa Unicode NFC trước khi tính mã chống trùng, gắn thêm `place_id` khi có `external_id`, phân biệt rõ `pid:` vs `biz:` và giữ nguyên dấu tiếng Việt để `"Quán Đỏ"` không trùng `"Quán Dở"`. |
| **CHK2-09** | MEDIUM | **FIXED** | `src/fnb_scenario_api/hard_gates.py:10-11,45-56` | `test_category_code_and_secondary_limits` | Siết định dạng mã loại hình thành `^gcid:[a-z][a-z0-9_]*$` và tối đa 100 ký tự để loại mã vô nghĩa như `gcid:123` hoặc `gcid:__`. |
| **CHK2-10** | MEDIUM | **FIXED** | `src/fnb_scenario_api/hard_gates.py:25-32,74-93`, `src/fnb_scenario_api/schemas.py:21-41`, `src/fnb_scenario_api/services/ingestion.py:121-130` | `test_scenario_gates`, `test_pii_redaction_strict_inputs_and_metadata_gates` | Lọc ký tự ẩn và khoảng trắng trước khi kiểm tra độ dài/placeholder; chặn `"Không có"`, `"......"`, `"TBD - update later"`, chuỗi chỉ toàn khoảng trắng và gọi `validate_business_name` ngay khi ingest. |
| **CHK2-11** | MEDIUM | **FIXED** | `src/fnb_scenario_api/pii_guards.py:38-45` | `test_obfuscated_pii_promo_and_phone_precision` | Siết regex số điện thoại đúng đầu số VN (`03/05/07/08/09`, `02x`, `(090)`, `+84 (0)`, hotline `1800/1900`), không còn bắt nhầm mã hóa đơn/mã đơn (`0000123456`, `010220260`). |
| **CHK2-12** | LOW | **FIXED** | `src/fnb_scenario_api/hard_gates.py:59-71,134-141`, `src/fnb_scenario_api/schemas.py:278-280` | `test_category_code_and_secondary_limits`, `test_scenario_gates` | Trim khoảng trắng trước khi khử trùng lặp `raw_review_ids`; khử trùng lặp chữ hoa/thường trước khi kiểm tra trần 9 `secondary_categories` (`HG-CAT-02`). |
| **CHK2-13** | LOW | **FIXED** | `src/fnb_scenario_api/normalize.py:13,78-92`, `src/fnb_scenario_api/review_quality.py:19,359-364`, `docs/spec.md:45-53` | `test_word_and_clause_counts`, `test_reject_too_short_review` | Không cắt câu nhầm ở số thập phân (`4.5`) hoặc giờ (`10:30`); nhận diện review phẩy tiếng Việt (`>= 3` cụm `>= 3 từ`); đặt sàn tối thiểu `12 từ` tuyệt đối và cập nhật spec khớp điểm `8` cho 1 điểm chạm hành trình. |
| **CHK2-14** | LOW | **FIXED** | `src/fnb_scenario_api/review_quality.py:304-317`, `src/fnb_scenario_api/normalize.py:66-71` | `test_reject_spam_phone_url_and_repetition`, `test_normalize_category_key_preserves_gcid` | Đếm lặp từ bằng token Unicode và hạ ngưỡng lặp từ nội dung xuống `> 25%`; dọn khoảng trắng thừa sau `gcid:` (`"  gcid:  cafe"` → `"gcid:cafe"`). |
| **CHK3-01** | HIGH | **FIXED** | `src/fnb_scenario_api/routes/categories.py:25-68,125-128,162-222` | `test_category_alias_collisions_and_bulk_import_semantics` | Cùng nguyên nhân gốc với `CHK1-01`: ngăn lỗi sập `500` khi nhập trùng `category_code` hoặc alias trùng chuẩn hóa trong cùng 1 payload. |
| **CHK3-02** | HIGH | **FIXED** | `src/fnb_scenario_api/routes/categories.py:272-277`, `src/fnb_scenario_api/services/ingestion.py:42-46,89-93,172-197,315-318` | `test_inactive_category_and_quarantine_state_machine` | Chặn duyệt ánh xạ vào category đã tắt (`422`); khi ingest/reprocess gặp category bị tắt sẽ giữ fail-closed trong quarantine (`CATEGORY_INACTIVE`) và bỏ qua khỏi `secondary_categories`; scenario lịch sử vẫn đọc bình thường. |
| **CHK3-03** | HIGH | **FIXED** | `src/fnb_scenario_api/schemas.py:38-41,274-299`, `src/fnb_scenario_api/hard_gates.py:74-108`, `src/fnb_scenario_api/services/ingestion.py:363-367,515-525` | `test_scenario_consistency_provenance_null_clear_sql_pagination_and_openapi`, `test_pii_fields_forbidden_on_all_input_schemas` | Quét PII/URL trên `scenario_title`, `business_name`, `district`, `highlights` khi tạo & sửa scenario và áp dụng `extra="forbid"` cho `ScenarioCreate`/`ScenarioUpdate`. |
| **CHK3-04** | HIGH | **FIXED** | `src/fnb_scenario_api/services/ingestion.py:400-423,435-436`, `src/fnb_scenario_api/schemas.py:307-319`, `src/fnb_scenario_api/routes/scenarios.py:65-85` | `test_scenario_consistency_provenance_null_clear_sql_pagination_and_openapi` | Chặn gắn review khác thành phố hoặc khác nhóm category vào scenario (`422`); khi trộn nhiều nền tảng sẽ ghi `source.platform="mixed"` thay vì tự gán `"google_maps"`, và trả kèm nguồn gốc từng review trong `linked_reviews`. |
| **CHK3-05** | MEDIUM | **FIXED** | `src/fnb_scenario_api/schemas.py:243-248`, `src/fnb_scenario_api/services/ingestion.py:170-204,282-359`, `src/fnb_scenario_api/routes/categories.py:279-304` | `test_inactive_category_and_quarantine_state_machine` | Sửa vòng đời quarantine: thêm `resolved_ignored` giữ đúng tổng đối soát; chuyển `ignored → approved` tự mở lại entry bị ignored; chuyển về `pending`/`ignored` không kèm mã sẽ xóa mã cũ; review mới khớp mapping `ignored` ghi thẳng `rejected` (`CATEGORY_IGNORED`). |
| **CHK3-06** | MEDIUM | **FIXED** | `src/fnb_scenario_api/routes/ingestion.py:48-126` | `test_inactive_category_and_quarantine_state_machine` | Gom `GET /v1/quarantine/summary` theo `mapping_id` (dùng nhãn chuẩn của mapping) để không bị tách đôi vì khác chữ hoa/khoảng trắng; mở tùy chọn `?status=all` trên `GET /v1/quarantine` (giữ mặc định `open`). |
| **CHK3-07** | MEDIUM | **FIXED** | `src/fnb_scenario_api/schemas.py:21-41,51-138`, `src/fnb_scenario_api/services/ingestion.py:121-130,366` | `test_pii_redaction_strict_inputs_and_metadata_gates` | Cấm chuỗi chỉ toàn khoảng trắng/ký tự ẩn ở các trường bắt buộc (`422`), kiểm tra placeholder `business_name` lúc ingest và chuẩn hóa `district`/`address` rỗng thành `null`. |
| **CHK3-08** | MEDIUM | **FIXED** | `src/fnb_scenario_api/routes/reviews.py:88-119`, `src/fnb_scenario_api/routes/scenarios.py:103-140`, `src/fnb_scenario_api/db/models.py:235-240` | `test_scenario_consistency_provenance_null_clear_sql_pagination_and_openapi` | Đẩy `LIMIT`/`OFFSET` xuống SQL khi không dùng bộ lọc Python (`q`, `aspect`, `journey_stage`), thêm tie-breaker `id DESC` và sắp xếp cố định `linked_reviews` theo `(linked_at, raw_review_id)`. |
| **CHK3-09** | MEDIUM | **FIXED** | `src/fnb_scenario_api/routes/categories.py:148-149`, `src/fnb_scenario_api/services/ingestion.py:520-525` | `test_scenario_consistency_provenance_null_clear_sql_pagination_and_openapi` | Kiểm tra `model_fields_set` để gửi JSON `{"district": null}` hoặc `{"places_api_type": null}` xóa sạch giá trị cũ, còn bỏ qua key thì giữ nguyên. |
| **CHK3-10** | LOW | **FIXED** | `src/fnb_scenario_api/schemas.py` (gỡ `ErrorDetail`), `src/fnb_scenario_api/routes/*.py` | `test_scenario_consistency_provenance_null_clear_sql_pagination_and_openapi` | Bổ sung mã `404`/`409` đầy đủ vào tài liệu OpenAPI, dọn các `summary` bị dính đuôi `Endpoint`, gỡ schema thừa `ErrorDetail` không dùng. |
| **CHK3-11** | LOW | **FIXED** | `README.md`, `docs/spec.md` | `test_startup_auto_create_schema_false_after_migration` | Đồng bộ hoàn toàn tên tham số path, query filter, env vars (`AUTO_CREATE_SCHEMA`, `AUTO_SEED_CATEGORIES`), vòng đời quarantine, che PII và điểm rubric giữa code và tài liệu. |
| **CHK3-12** | LOW | **FIXED** | `src/fnb_scenario_api/services/ingestion.py:381-401` | `test_scenario_consistency_provenance_null_clear_sql_pagination_and_openapi` | Báo lỗi `422` khi khai báo trùng `raw_review_id` với `role` xung đột; tự gán `"primary"` cho ID đầu tiên chưa có role nếu tập `review_links` chưa có `"primary"`. |
| **CHK3-13** | LOW | **FIXED** | `src/fnb_scenario_api/schemas.py:62-70,101-106`, `src/fnb_scenario_api/routes/categories.py:162-222` | `test_category_alias_collisions_and_bulk_import_semantics` | Tách riêng `CategoryBulkImportItem` (`source` mặc định `gbp_bulk_import`, cập nhật `source` khi truyền rõ), đếm riêng `created`/`updated` theo mã duy nhất và trả thêm `aliases_skipped_conflict` khi đụng alias. |
| **CHK3-14** | LOW | **FIXED** | `src/fnb_scenario_api/schemas.py:167-168`, `src/fnb_scenario_api/routes/ingestion.py:129-139` | `test_pii_redaction_strict_inputs_and_metadata_gates`, `test_inactive_category_and_quarantine_state_machine` | Đặt `max_length=8000` cho `PreviewScoreRequest.text_original` và cho phép gọi `POST /v1/quarantine/reprocess` với body rỗng. |
| **CHK3-15** | LOW | **FIXED** | `docs/spec.md:30-32,68`, `src/fnb_scenario_api/review_quality.py:409-425`, `src/fnb_scenario_api/normalize.py:137-159`, `src/fnb_scenario_api/services/ingestion.py:99-108` | `test_reject_stale_and_future_review_with_naive_reference`, `test_dedupe_key_nfc_nfd_and_collision_regressions`, `test_pii_redaction_strict_inputs_and_metadata_gates` | (a) Ghi rõ ngữ nghĩa `review_count` trong spec; (b) chặn `published_at` tương lai `> 1 ngày`; (c) gắn `place_id` vào khóa dedupe khi có `external_id`; (d) khử trùng lặp `raw_secondary_categories`. |

**Tally:** 39 `FIXED` · 1 `DEFERRED` (`CHK1-08`) · 0 `WONTFIX`.

---

## 4. Exact Verification Outputs (Uncached, Post-Final Edit)

### 4.1 `uv run pytest -v --cache-clear` (exit `0`)
```text
collected 30 items
...
======================== 30 passed, 1 warning in 1.36s =========================
```
*(All 30 tests passed: `test_alembic.py` 3, `test_api_workflow.py` 1, `test_hard_gates.py` 3, `test_normalize.py` 7, `test_regressions_api.py` 6, `test_review_quality.py` 10.)*

### 4.2 Alembic Cycle & `AUTO_CREATE_SCHEMA=false` Startup (exit `0`)
```text
Running upgrade  -> 0001_initial_schema, initial 2-layer fnb scenario schema
Running upgrade 0001_initial_schema -> 0002_hardening_constraints, add check constraints, restrict FKs, and category_code index
No new upgrade operations detected.
Running downgrade 0002_hardening_constraints -> 0001_initial_schema, add check constraints, restrict FKs, and category_code index
Running downgrade 0001_initial_schema -> , initial 2-layer fnb scenario schema
Running upgrade  -> 0001_initial_schema, initial 2-layer fnb scenario schema
Running upgrade 0001_initial_schema -> 0002_hardening_constraints, add check constraints, restrict FKs, and category_code index
HEALTH: 200 {'status': 'ok', 'service': 'fnb-scenario-api', 'version': '0.1.0'}
CATS: 200 ['gcid:cafe', 'gcid:live_music_bar', 'gcid:steak_house']
OPENAPI_PATHS: 15 OPS: 18
```
*(Also verified populated DB `0001 → 0002 → compare_metadata(..., compare_type=True, compare_server_default=True) == [] → PRAGMA foreign_key_check == [] → downgrade 0001 → upgrade head` inside `test_populated_upgrade_0001_to_0002_and_downgrade`.)*

### 4.3 PostgreSQL Offline DDL Emission (`--sql`, exit `0`)
```text
ALTER TABLE raw_reviews DROP CONSTRAINT raw_reviews_primary_category_code_fkey;
ALTER TABLE raw_reviews ADD CONSTRAINT fk_raw_reviews_primary_category_code_categories FOREIGN KEY(primary_category_code) REFERENCES categories (category_code) ON DELETE RESTRICT;
...
ALTER TABLE scenarios ADD CONSTRAINT ck_scenarios_synthesized_consistency CHECK ((is_synthesized AND review_count_used > 1) OR (NOT is_synthesized AND review_count_used = 1));
ALTER TABLE scenario_reviews ADD CONSTRAINT ck_scenario_reviews_role CHECK (role IN ('primary', 'supporting', 'contrast'));
UPDATE alembic_version SET version_num='0002_hardening_constraints' WHERE alembic_version.version_num = '0001_initial_schema';
COMMIT;
```

### 4.4 `public_firewall.py`, `git status -s` & Cleanup (exit `0`)
```text
AGENT_OK: Sạch — không thấy lộ mật khẩu/từ khóa cấm trong fnb-scenario-api
 M .gitignore
 M README.md
?? alembic.ini
?? docs/
?? plans/
?? pyproject.toml
?? src/
?? tests/
?? uv.lock
NO_ROOT_DB_FILES
NO_TMP_LEFTOVERS
```

---

## 5. Assumptions, Out-of-Scope & Unresolved Questions

- **Assumptions:**
  - Soft-deactivating a `Category` (`is_active=false`) keeps historical scenarios readable while blocking new approvals/ingests/reprocesses/scenarios (`CHK3-02`).
  - Rejected PII reviews retain redacted audit records (`[REDACTED_*]`) while keeping original NFC-based `dedupe_key` (`CHK2-05`).
  - Public Google Maps venue `address` remains allowed on `raw_reviews` (`CHK2-05`).
  - `GET /v1/quarantine` retains `status=open` as default while adding `status=all` (`CHK3-06`).
- **Out-of-scope noticed (not changed):**
  - Pre-existing `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead` inside test environment.
  - No live Google Maps connector or LLM synthesis pipeline exists yet (by scope design).
- **Unresolved Questions:**
  - Should `CHK1-08` (`server_default` expressions on non-PK columns) be revisited in Phase 2 when moving to live PostgreSQL?
  - Should `scenario_description` enforce a Vietnamese language check at Layer 2 API boundary, or remain language-agnostic (documented in `docs/spec.md` §6)?

Status: DONE
Summary: Fixed 39 verified defects across DB schema/timezone/migrations, shared PII/link guards, Vietnamese/English review quality scoring, strict input schemas, and API quarantine/scenario state machines, with 1 low item (`CHK1-08` server_defaults) intentionally deferred for cross-dialect cleanliness. Uncached pytest (30/30), Alembic cycle & drift check, Postgres offline SQL, `AUTO_CREATE_SCHEMA=false` startup, and `public_firewall.py` (`AGENT_OK`) all passed cleanly.
Concerns/Blockers: Live PostgreSQL runtime and multi-worker concurrent seeding/import races were not executed in this environment; independent post-fix VERIFY pass (`V7`) still required.

---

## Round 2 Patch (Bounded Fix — `NEW-REG-01`, `NEW-02`, `NEW-03`, `NEW-04`)

| Defect ID | Severity | Status | Exact File:Line Changed | Regression Test | Plain-Language Explanation |
|---|---|---|---|---|---|
| **NEW-REG-01** | HIGH | **FIXED** | `src/fnb_scenario_api/review_quality.py:320-374` | `test_concise_vietnamese_and_dense_english_reviews_accepted`, `test_reject_keyword_stuffing_and_bland_boilerplate` | Thay quy tắc `< 15%` từ nối thô (làm loại oan review tiếng Việt ngắn và vẫn lọt nhồi từ khóa có thêm 6 từ nối) bằng đo mật độ token thuộc từ điển đánh giá vs từ miêu tả tự nhiên ngoài từ điển (`prose_ratio`, `lex_ratio`, `aspect_density`, `max_chunk_lex`). Cả 5 review thật ngắn VI/EN và 2 review cà phê mẫu đều đạt `>= 60`; cả bản stuffing gốc lẫn bản chèn 6 stopword đều bị chặn (`HG-REV-03`). |
| **NEW-02** | LOW | **FIXED** | `src/fnb_scenario_api/db/migrations/versions/0002_hardening_constraints.py:25-42,168-193` | `test_postgres_offline_sql_downgrade_fk_names` | Truyền `is_downgrade=True` vào `_find_fk_name()` để bản xuất SQL offline `--sql` khi hạ cấp PostgreSQL xóa đúng tên khóa ngoại `fk_*_categories` thay vì tên cũ `*_fkey`. |
| **NEW-03** | LOW | **FIXED** | `src/fnb_scenario_api/pii_guards.py:52` | `test_obfuscated_pii_promo_and_phone_precision` | Bổ sung mẫu `\b(?:ib\|inbox)\s+(?:de\s+)?nhan\b` để chặn `"inbox để nhận giảm giá 50%"`, không ảnh hưởng câu bình thường của khách như `"giá giảm 20%"` hay `"mình có hỏi giảm giá"`. |
| **NEW-04** | LOW | **FIXED** | `src/fnb_scenario_api/services/ingestion.py:303-313` | `test_inactive_category_and_quarantine_state_machine` | Khi `reprocess` gặp mapping `ignored`, cập nhật luôn `raw_reviews.filter_status="rejected"` và `reject_reasons=["CATEGORY_IGNORED"]` (và khi mở lại `ignored → approved` rồi `reprocess`, review vẫn được chấm lại và chuyển sang `accepted` bình thường). |

### Round 2 Uncached Verification Outputs (exit `0`)
- `uv run pytest -v --cache-clear` → `32 passed, 1 warning in 1.65s` (exit `0`).
- Alembic temp SQLite cycle (`/tmp/fnb_fix_mig2.db`) → `upgrade head → alembic check (No new upgrade operations detected.) → downgrade base → upgrade head` (exit `0`, temp DB removed).
- Offline PostgreSQL `--sql` `upgrade head`: drops `*_category_code_fkey`, adds `fk_*_categories ... ON DELETE RESTRICT`.
- Offline PostgreSQL `--sql` `downgrade 0002_hardening_constraints:0001_initial_schema`: drops `fk_raw_reviews_primary_category_code_categories` and `fk_source_category_mappings_category_code_categories` (zero `*_fkey`), re-adds `ON DELETE SET NULL`.
- `python3 /Users/apple/opc/spine/public_firewall.py /Users/apple/Products/fnb-scenario-api` → `AGENT_OK` (exit `0`).
- `git status -s`: unchanged allowed scope (`M .gitignore`, `M README.md`, untracked `alembic.ini`, `docs/`, `plans/`, `pyproject.toml`, `src/`, `tests/`, `uv.lock`); `NO_ROOT_DB_FILES`, `NO_TMP_LEFTOVERS`.

Status: DONE
Summary: Round 2 patch fixed `NEW-REG-01` (HIGH), `NEW-02`, `NEW-03`, and `NEW-04` (LOW) at root cause with regression tests; 32/32 uncached pytest tests, Alembic cycle, Postgres offline SQL upgrade/downgrade, and `public_firewall.py` (`AGENT_OK`) all passed.
Concerns/Blockers: Live PostgreSQL runtime and concurrent multi-worker write races remain unverified; ready for independent `V7` re-verification.
