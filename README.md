# fnb-scenario-api

> **Mục tiêu:** API tổng hợp các **CX scenarios** F&B tại **Hồ Chí Minh (`HCM`)**, **Hà Nội (`HAN`)** và **Đà Nẵng (`DAD`)** từ đánh giá Google Maps theo kiến trúc **2 lớp có liên kết** (`raw_reviews` → `scenario_reviews` → `scenarios`), chuẩn hóa đầu ra bằng **tiếng Việt** và quản lý danh mục **Google Business Profile (`gcid:*`) động**.

## Tech stack
- **Python 3.12+ + `uv`** (đồng bộ với `fnb-supplier-api`)
- **FastAPI + Pydantic v2** (validation nghiêm ngặt `extra="forbid"` & OpenAPI)
- **SQLAlchemy 2.0 + Alembic** (`SQLite` mặc định cho MVP với `UTCDateTime`, `JSON(none_as_null=True)`, `CHECK` constraints và `PRAGMA foreign_keys=ON`; lên `PostgreSQL` chỉ đổi `DATABASE_URL`)
- **`pytest`** kiểm thử unit + Hard Gates + migration + API workflow

## Chạy nhanh (local)

```bash
uv sync --python 3.12
uv run alembic upgrade head
uv run uvicorn fnb_scenario_api.main:app --reload
```

- Swagger UI: `http://127.0.0.1:8000/docs`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`
- Chạy test: `uv run pytest`
- Dịch review ngoại ngữ (`translation_status=pending`) sang tiếng Việt (`text_vi`):
  - Xuất mẫu miễn phí: `uv run python scripts/translate_reviews.py --mode export --file pending.json` *(kèm `text_en` nếu có; `--mode gemini`/`openai` ưu tiên dịch từ `text_en`)*
  - Nhập bản dịch & chấm lại CX: `uv run python scripts/translate_reviews.py --mode import --file pending.json` *(hỗ trợ `--dry-run`, `--filter-status`, `--language`, `--business-id`, `--rate-limit-seconds`; hoặc opt-in `--mode gemini` / `--mode openai` khi tự đặt `GEMINI_API_KEY` / `OPENAI_API_KEY`)*
- Gom ứng viên Lớp 2 (`scenarios`, chỉ đọc, miễn phí, xuất JSON + Markdown để duyệt tay):
  - `uv run python scripts/build_scenario_candidates.py --db-url sqlite:///path/to.db --output-json draft.json --output-md draft.md` *(hoặc `--api-base-url http://127.0.0.1:8000`; hỗ trợ `--business-id`, `--location`, `--category-code`, `--published-from`, `--published-to`, `--min-group-size`)*
- Cập nhật review mới (CLI): chạy qua `uv run python scripts/refresh_reviews.py ...` (hoặc `.venv/bin/python`, không gọi `python3` hệ thống):
  ```bash
  uv run python scripts/refresh_reviews.py \
    --source-dir /Users/apple/Artifacts/fnb-scenario-api \
    --dry-run
  ```
  - **Tìm snapshot (`--source-dir`):** ưu tiên `<business_id>.json` hoặc `<business_id>_reviews_raw.json`; nếu chưa thấy thì quét `*.json` trong thư mục (bỏ qua `*_ingest_report.json`, `rpc_index.json`, `manifest.json`) để khớp `place.business_id` hoặc `place.place_id`.
  - **Chế độ live probe (bỏ trống `--source-dir`):** chỉ thực hiện một GET thăm dò lịch sự và luôn dừng fail-closed (`SourceBlockedError`, exit `2`) khi gặp `401`/`403`/`429`/`451`/`503`, redirect `accounts.google.com`/`consent.google.com`, CAPTCHA, `limited view`, lỗi mạng, hoặc HTML shell không có dữ liệu review có cấu trúc (không vượt anti-bot).
  - **Các cờ CLI:**
    - `--api-base-url` (mặc định `http://127.0.0.1:8000`): base URL của `fnb-scenario-api`.
    - `--businesses-file`: file JSON/CSV danh sách quán (tự khử trùng `business_id`); bỏ trống thì đọc `GET /v1/raw-reviews` (kèm override `source.business_url` từ `GET /v1/scenarios`, chỉ đọc, không ghi đè/xóa `scenarios`).
    - `--source-dir`: thư mục chứa snapshot JSON đã bỏ PII; bỏ trống dùng live probe fail-closed.
    - `--max-reviews` (mặc định `20`, bắt buộc `>= 1`; khi vượt `500` sẽ tự chia nhiều batch gọi `POST /v1/ingest/reviews`).
    - `--batch-size` (mặc định `500`, giới hạn `1–500`): số review tối đa mỗi request `POST /v1/ingest/reviews`.
    - `--rate-limit-seconds` (mặc định `2.0`): thời gian nghỉ tối thiểu giữa 2 quán.
    - `--timeout-seconds` (mặc định `20.0`): HTTP timeout (giây).
    - `--min-score` (mặc định `60`): ngưỡng chất lượng CX tối thiểu (`0–100`).
    - `--max-age-days` (mặc định `730`; đặt `0` để tắt kiểm tra tuổi).
    - `--dry-run`: chỉ đọc và chuẩn hóa payload, không gọi `POST /v1/ingest/reviews`.
    - `--report-out`: đường dẫn xuất báo cáo JSON.
  - **Mã thoát (exit code):** `0` thành công, `1` có lỗi dữ liệu/API `4xx`/`5xx` ở ít nhất 1 quán (vẫn xử lý các quán còn lại), `2` dừng an toàn do block/CAPTCHA/`403`/`429`/lỗi mạng (hoặc sai tham số CLI).

### Biến môi trường & thứ tự triển khai
- `DATABASE_URL` (mặc định `sqlite:///./fnb_scenarios.db`)
- `AUTO_CREATE_SCHEMA` (mặc định `true`): tự gọi `Base.metadata.create_all` khi khởi động local.
- `AUTO_SEED_CATEGORIES` (mặc định `true`): seed idempotent 3 loại hình VN cốt lõi khi khởi động.
- **Lưu ý production / Alembic:** Khi đặt `AUTO_CREATE_SCHEMA=false`, **bắt buộc chạy `uv run alembic upgrade head` trước** khi khởi chạy app (nếu DB trống chưa migrate mà `AUTO_SEED_CATEGORIES=true`, startup sẽ báo lỗi thiếu bảng `categories`). Muốn boot không seed, đặt thêm `AUTO_SEED_CATEGORIES=false`.

## Thiết kế dữ liệu 2 lớp

1. **`raw_reviews` (Lớp 1):** lưu review gốc (đã loại bỏ PII tác giả; riêng review bị `HG-REV-03` chặn do lộ SĐT/email/URL/handle sẽ được che `[REDACTED_*]` trước khi lưu), kèm `place_id`, `business_id` (tự fallback từ `place_id` nếu bỏ trống, có index để lọc), `business_url` (đã làm sạch tracking params qua `HG-BIZ-02`), `language`, `rating`, `quality_score`, `score_breakdown`, `detected_aspects`, `detected_journey_stages`, `filter_status` (`accepted | rejected | quarantined`) và `reject_reasons`. Mọi timestamp đều lưu và trả về UTC có múi giờ (`UTCDateTime`).
2. **`scenario_reviews` (Bảng nối N-M):** liên kết `1` scenario với `1` hoặc nhiều `raw_reviews` (`primary | supporting | contrast`), sắp xếp ổn định theo `(linked_at, raw_review_id)`.
3. **`scenarios` (Lớp 2):** lưu CX scenario chuẩn hóa tiếng Việt gồm `scenario_title`, `business_name`, `category` (`primary` + tối đa 9 `secondary`), `location` (`HCM | HAN | DAD`), `scenario_description`, `sentiment`, `aspects`, `journey_stages`, `highlights` và provenance (`source_platform`, `place_id`, `business_id`, `business_url`, `review_count_used`, `is_synthesized`). `linked_reviews` trả kèm `business_name`, `business_id`, `business_url`, `location`, `primary_category_code`, `platform`, `place_id`.
4. **`categories` + `source_category_mappings` + `ingestion_quarantine`:**
   - Giai đoạn 1 seed 3 loại hình cốt lõi: `gcid:cafe`, `gcid:steak_house`, `gcid:live_music_bar`.
   - Category lạ hoặc đang tắt mềm (`is_active=false`) đi vào `ingestion_quarantine` (fail-closed); category `ignored` ghi `raw_reviews.filter_status="rejected"` (`CATEGORY_IGNORED`). Duyệt mapping (`ignored → approved` sẽ tự mở lại entry `ignored`) rồi gọi `POST /v1/quarantine/reprocess`.
   - Giai đoạn 2 (đã có sẵn bộ **533 loại hình `gcid:*` GBP**): `uv run python scripts/import_gbp_categories.py --api-base-url http://127.0.0.1:8000` *(hoặc `--db-url sqlite:///./fnb_scenarios.db`; nguồn `lobstrio/google-business-categories`, CC BY 4.0 — https://www.lobstr.io/blog/google-business-categories)*. Gọi `POST /v1/categories/bulk-import` (trả `created`, `updated`, `aliases_created`, `aliases_skipped_conflict`, `total_received`).

## Endpoints chính

| Nhóm | Endpoint | Ghi chú |
|---|---|---|
| Health | `GET /health` | Trạng thái service |
| Danh mục | `GET / POST /v1/categories`, `PATCH /v1/categories/{category_code}`, `POST /v1/categories/bulk-import` | Quản lý động (`409` khi trùng, `404` khi thiếu, `null` xóa `places_api_type`) & nhập hàng loạt `gcid:*` GBP |
| Ánh xạ | `GET /v1/category-mappings`, `PATCH /v1/category-mappings/{mapping_id}` | Duyệt (`approved` đòi hỏi category đang `is_active=true`), tạm chờ (`pending`) hoặc bỏ qua (`ignored`) |
| Raw reviews | `GET /v1/raw-reviews`, `GET /v1/raw-reviews/{review_id}`, `PATCH /v1/raw-reviews/{review_id}/translation`, `POST /v1/raw-reviews/preview-score` | Tra cứu Lớp 1 (lọc thêm `business_id`, `language`, `translation_status`, `published_from`/`published_to`, `has_sub_ratings`, `has_attributes`, `has_owner_response`, `has_text_en`, `is_local_guide`, `min_likes`, `min_images`), gắn bản dịch tiếng Việt (`text_vi`) & chấm thử review (mặc định `min_score=50`) |
| Tổng quan quán | `GET /v1/businesses/{business_id}/summary` | Thống kê phân bố sao, `sub_ratings` trung bình, xu hướng theo năm, thuộc tính CX (`meal_type`, `price_per_person`, `wait_time`, `noise_level`…), món gợi ý, số ảnh/like/phản hồi chủ quán (lọc được theo `published_from`, `published_to`, `filter_status`) |
| Ingest | `POST /v1/ingest/reviews` | Nạp batch review: lọc, chấm điểm, che PII khi lưu rejected, chuẩn hóa `business_id`/`business_url`, dedupe, quarantine |
| Quarantine | `GET /v1/quarantine`, `GET /v1/quarantine/summary`, `POST /v1/quarantine/reprocess` | `?status=open\|resolved\|ignored\|all` (mặc định `open`), summary gom theo `mapping_id`, `reprocess` cho phép body rỗng và trả kèm `resolved_ignored` |
| Scenarios | `GET / POST /v1/scenarios`, `GET / PATCH /v1/scenarios/{scenario_id}` | Lọc `location`, `category_code`, `business_id`, `sentiment`, `aspect`, `journey_stage`, `is_synthesized`, `min_quality_score`, `q`, `limit`, `offset`; `null` xóa `district`, `business_id`, `business_url` |

## Lưu ý ToS & PII
- `HG-PII-01` chặn cứng mọi trường thừa/PII tác giả (`extra="forbid"`) trên toàn bộ input schemas (`author_name`, `author_url`, `profile_url`, `avatar_url`, `reviewer_id`, `user_id`, ...).
- Quét URL/short-link/email/`@handle`/SĐT (kể cả ký tự ẩn zero-width & obfuscation `[at]`/`[dot]`/`hxxps://`) qua module dùng chung `pii_guards.py` trên nội dung review và metadata kịch bản/ingest (riêng `address` công khai từ Google Maps được phép lưu ở `raw_reviews`).
- Không tích hợp vượt CAPTCHA/anti-bot.
- Giữ `.har` / raw capture, review Google Maps thô và dữ liệu riêng của khách ngoài Git tại `/Users/apple/Artifacts/fnb-scenario-api/` (repo `visibility: public` — chỉ đẩy code khung, schema, test giả lập hoặc dữ liệu được cấp phép/tổng hợp).

## Trạng thái
- Đã hoàn thiện FastAPI + Pydantic v2 + SQLAlchemy 2.0 (`UTCDateTime`, `JSON(none_as_null=True)`, `CHECK` constraints, `RESTRICT` FKs) + Alembic (`0001_initial_schema` → `0002_hardening_constraints` → `0003_add_business_id_url` → `0004_multilingual_and_text_vi` → `0005_review_enrichment_v2`) + Review Quality Engine (hỗ trợ đa ngôn ngữ + `text_vi` + rubric `>= 1` điểm chạm CX, `min_score=50`) + `pii_guards.py` + Hard Gates (`HG-BIZ-01..02`) + `GoogleMapsReviewAdapter` (v1 & schema v2) + CLI `scripts/convert_google_reviews_cli.py`, `scripts/refresh_reviews.py` (chia batch `≤ 500`), `scripts/translate_reviews.py`, `scripts/import_gbp_categories.py` + endpoint `GET /v1/businesses/{business_id}/summary` + test suite.
- Chế độ cập nhật live HTTP trực tiếp chỉ thăm dò fail-closed (không vượt CAPTCHA/anti-bot/`limited view`); thu thập review thực tế qua snapshot đã bỏ PII (`--source-dir`) hoặc nguồn API được cấp phép.
- Đang ở Giai đoạn 1 với 3 loại hình VN cốt lõi; sẵn sàng mở rộng ~500+ `gcid:*` qua `POST /v1/categories/bulk-import` sau khi duyệt.
