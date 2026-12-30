# Đặc tả kỹ thuật — `fnb-scenario-api` (v0.1)

## 1. Mục tiêu & phạm vi

Tổng hợp đánh giá khách hàng trên Google Maps thành các **CX scenarios** chuẩn hóa tiếng Việt cho các loại hình F&B tại 3 thành phố lớn của Việt Nam:
- `HCM` (TP. Hồ Chí Minh)
- `HAN` (Hà Nội)
- `DAD` (Đà Nẵng)

## 2. Ranh giới dữ liệu, PII & ToS

- **Không thu thập PII người viết review (`HG-PII-01`):** Tất cả schema đầu vào kế thừa `StrictInputModel` (`extra="forbid"`, `str_strip_whitespace=True`) để chặn cứng các trường lạ và trường PII tác giả (`author_name`, `author_url`, `profile_url`, `avatar_url`, `reviewer_id`, `user_id`).
- **Chính sách che PII ở Lớp 1 vs địa chỉ công khai:**
  - Review bị `HG-REV-03` từ chối do chứa SĐT/email/URL/handle sẽ được **che mờ trước khi lưu** vào `raw_reviews.text_original` (`[REDACTED_URL]`, `[REDACTED_EMAIL]`, `[REDACTED_HANDLE]`, `[REDACTED_PHONE]`), đồng thời giữ `dedupe_key` tính từ văn bản gốc chuẩn hóa NFC để vẫn chống trùng lặp chính xác.
  - Địa chỉ công khai Google Maps (`address`) và đường dẫn trang quán (`business_url`, đã lọc tracking/sensitive params qua `HG-BIZ-02`) vẫn được phép lưu trên `raw_reviews`/`scenarios`.
  - Các trường `business_name`, `business_id`, `district`, `review_external_id` (khi ingest) và `scenario_title`, `scenario_description`, `district`, `highlights.likes`, `highlights.dislikes` (khi tạo/cập nhật scenario) đều được quét qua `pii_guards.py` và trả `422` nếu chứa URL, email, handle liên hệ hoặc SĐT.
- **Không vượt CAPTCHA / anti-bot:** chỉ xây hạ tầng nhận dữ liệu sạch qua `POST /v1/ingest/reviews` và adapter nội bộ.
- **File nặng / raw capture (`.har`, raw snapshots):** lưu ngoài Git tại `/Users/apple/Artifacts/fnb-scenario-api/` và niêm phong bằng `artifact_seal.py`.
- **Lưu ý ToS Google Maps Platform (mục 3.2.3):** Places API (New) giới hạn tối đa 5 review/địa điểm và ToS cấm scrape/cache/tái phân phối nội dung Google Maps ra ngoài dịch vụ. Repo hiện ở `visibility: public` (chỉ chứa code khung, schema, Hard Gates và test giả lập); tuyệt đối không commit dữ liệu Google Maps thô hay `.har` vào repo, và khi phát hành dữ liệu thật cần dùng nguồn được cấp phép hoặc chỉ xuất nội dung CX đã tổng hợp/viết lại.

## 3. Kiến trúc 2 lớp có liên kết & thời gian chuẩn UTC

```text
raw_reviews (Lớp 1 — review gốc đã bỏ PII, giữ language gốc)
     ↕  scenario_reviews (bảng nối N-M: 1-1 hoặc nhiều-1)
scenarios (Lớp 2 — CX scenario chuẩn hóa tiếng Việt trả qua API)
```

- Cho phép sửa lại bản dịch/tóm tắt tiếng Việt hoặc đổi ngưỡng lọc mà không phải thu thập lại dữ liệu.
- Hỗ trợ cả **1 review → 1 scenario** và **nhiều review → 1 scenario tổng hợp** (`is_synthesized=true`, `review_count_used > 1`). DB cưỡng chế ràng buộc nhất quán `(is_synthesized AND review_count_used > 1) OR (NOT is_synthesized AND review_count_used = 1)`.
- Toàn bộ 15 cột thời gian dùng `UTCDateTime`: quy đổi về UTC khi ghi và luôn trả `datetime` UTC có múi giờ (kể cả trên SQLite).
- Khóa chống trùng `dedupe_key`:
  - Có `review_external_id`: `(platform, pid:<place_id>, ext:<external_id>)` nếu có `place_id`, ngược lại `(platform, ext:<external_id>)`.
  - Không có `review_external_id`: `(platform, pid:<place_id> | biz:<business_name_nfc_lower>, txt:<text_nfc_lower>)`.
- Khi `scenarios` liên kết review từ nhiều nền tảng khác nhau, `source.platform` trả `"mixed"` (không tự gán cứng `"google_maps"`). `source` và `linked_reviews` trả kèm định danh quán phục vụ cập nhật review sau này: `business_id` (tự fallback từ `place_id` khi ingest nếu bỏ trống, có index để lọc nhanh) và `business_url` (đã làm sạch tracking params). `linked_reviews` còn trả kèm provenance (`business_name`, `location`, `primary_category_code`, `platform`, `place_id`) và sắp xếp theo `(linked_at, raw_review_id)`.

## 4. Tiêu chí chọn review (Hard Filter + Chấm điểm 0–100)

### Hard Filters (`HG-REV-01..05`)
- `HG-REV-01`: có nội dung chữ thực chất ở **bất kỳ hệ chữ nào** (`isalpha()`: Latin, Việt, Trung, Nhật, Hàn, Thái, Nga, ...; loại rỗng, ký tự ẩn, chỉ chấm sao/emoji).
- `HG-REV-02`: độ dài thực dụng:
  - Nhóm ngôn ngữ chấm trực tiếp (`vi`, `en`, `mixed`): `>= 12 từ` tuyệt đối, **và** (`>= 25 từ` hoặc `>= 120 ký tự`), **và** `>= 2 câu/mệnh đề`.
  - Nhóm CJK/Hàn/Nhật/Thái chưa có bản dịch `text_vi`: tối thiểu `>= 10` ký tự chữ (`alpha_chars`) → vào hàng chờ `TRANSLATION_PENDING_VI` thay vì bị loại.
- `HG-REV-03`: chống rác/quảng cáo/PII (loại ký tự format ẩn `Cf` trước khi quét; chặn URL, `hxxps://`, short-link/messaging `bit.ly`, `tinyurl.com`, `t.me/`, `zalo.me/`, `goo.gl/`, `fb.com/`, `fb.me/`, `shorturl.at/`, email kể cả `[at]`/`[dot]`, Zalo/Telegram `@handle`, SĐT/hotline VN nhưng tránh bắt nhầm mã hóa đơn `0000123456`; chặn voucher/seeding VN/EN, nhồi từ khóa, lặp từ Unicode và ALL CAPS).
- `HG-REV-04`: đề cập **ít nhất 1 yếu tố F&B / điểm chạm CX cụ thể** (`food_quality`, `beverage`, `service`, `wait_time`, `ambience`, `music_acoustic`, `pricing_value`, `seating_flow`, `hygiene`, `reservation` — bao gồm lối vào/trên lầu/khó tìm, ánh sáng tự nhiên, yên tĩnh, phù hợp làm việc/học tập). Khớp theo ranh giới từ Unicode, ưu tiên tiếng Việt có dấu để tránh va chạm (`bạn`/`bàn`/`bẩn`, `do`/`dở`, `đang`/`đắng`, `người`/`nguội`, `giá`/`gia`, `chờ`/`cho`, `mặn`/`man`, `ồn`/`on`).
- `HG-REV-05`: không vượt tương lai quá `1 ngày` (chống sai lệch đồng hồ), và còn trong cửa sổ thời gian (mặc định `<= 730 ngày` / ~24 tháng khi `max_age_days` được đặt).

### Đa ngôn ngữ & chuyển ngữ tiếng Việt (`0004_multilingual_and_text_vi`)
- `raw_reviews.language` hỗ trợ 12 mã: `vi`, `en`, `mixed`, `zh`, `ja`, `ko`, `de`, `fr`, `ru`, `th`, `other`, `unknown`.
- `raw_reviews.text_vi` & `translation_status` (`not_needed | pending | translated`):
  - Review `vi` tự gán `text_vi = text_original`, `translation_status = 'not_needed'`.
  - Review `zh`/`ja`/`ko`/`de`/`fr`/`ru`/`th`/`other` đủ độ dài mà chưa có `text_vi` sẽ được giữ ở `quarantined` (`TRANSLATION_PENDING_VI`, `translation_status = 'pending'`).
  - Gọi `PATCH /v1/raw-reviews/{review_id}/translation` (hoặc truyền sẵn `text_vi` khi ingest) để nạp bản dịch tiếng Việt; hệ thống **chấm điểm trực tiếp trên `text_vi`** và vẫn giữ nguyên `text_original` gốc.

### Rubric chấm điểm CX (ngưỡng nhận mặc định `>= 50/100` — chấp nhận review có `>= 1` điểm chạm hành trình CX)
Mỗi nhóm từ khóa chỉ tính tối đa 1 lần và không cộng trùng giữa `specificity` và `aspect_hit_count`; nhận diện cụm từ chung chung (`"bình thường"`, `"okay"`, `"fine"`) không có chi tiết cảm quan sẽ bị giới hạn điểm dưới 50.
1. Chỉ rõ thích/không thích hoặc mô tả không gian/tiện ích/đường đi cụ thể: **30 điểm**
2. Rõ điểm chạm hành trình CX: **15 điểm** (1 điểm chạm), **22 điểm** (2), **26 điểm** (3), **30 điểm** (4+ điểm chạm)
3. Ngữ cảnh & mục đích ghé (lý do ghé, độ đông, giá cả, làm việc/học tập/trung tâm): **15 điểm**
4. Cân bằng, khuyến nghị & độ phù hợp (`thích hợp`, `phù hợp`, `recommend`, `however`, ...): **15 điểm**
5. Độ sâu tự nhiên (độ dài hợp lý, đa dạng từ vựng): **10 điểm**

**Khuyến nghị lấy mẫu phân tầng (khi thu thập thực tế):** theo từng `category × location`, nhắm tỷ lệ `40%` (1–2★) · `25%` (3★) · `35%` (4–5★).

## 5. Danh mục động `gcid:*` theo 2 giai đoạn & vòng đời Quarantine

- **Vì sao dùng Google Business Profile (`gcid:*`) thay vì chỉ Places API Table A:** Places API (New) Table A chỉ có ~73 type `Food and Drink` (thiếu `live_music_bar`), trong khi GBP có ~500+ F&B category `gcid:*`.
- **Giai đoạn 1 (MVP hiện tại):** seed **3 loại hình VN cốt lõi** khớp ví dụ đầu vào:
  - `gcid:cafe` — *Quán cà phê* (`places_api_type: cafe`)
  - `gcid:steak_house` — *Nhà hàng bít tết* (`places_api_type: steak_house`)
  - `gcid:live_music_bar` — *Quán bar nhạc sống* (`places_api_type: live_music_venue`)
- **Trạng thái ánh xạ (`source_category_mappings.status`) & `review_count`:**
  - `pending`: review đạt chất lượng sẽ vào `ingestion_quarantine` (`CATEGORY_PENDING_REVIEW`).
  - `approved`: đòi hỏi category tồn tại và `is_active=true`. Nếu category đã bị tắt mềm (`is_active=false`), ingest/reprocess giữ fail-closed ở `quarantined` (`CATEGORY_INACTIVE`) và bỏ qua khỏi `secondary_categories`.
  - `ignored`: review mới khớp mapping `ignored` được đánh dấu `filter_status="rejected"` (`CATEGORY_IGNORED`), không tạo entry quarantine mở. Khi chuyển `ignored → approved`, các entry quarantine `ignored` cũ của mapping đó được tự mở lại (`open`) để `reprocess` xử lý. Chuyển `approved → pending/ignored` không truyền `category_code` sẽ xóa `category_code=null`.
  - `review_count` đếm tổng lượt review không trùng lặp đã đi qua mapping (bao gồm `accepted`, `rejected`, `quarantined`).
- **Tắt mềm (`is_active=false`):** dữ liệu `scenarios` lịch sử vẫn đọc được qua `GET`, nhưng chặn duyệt mapping mới, chặn ingest/reprocess nhận review mới và chặn tạo `scenario` mới với category đó.
- **Quarantine API:** `GET /v1/quarantine` hỗ trợ `status=open|resolved|ignored|all` (mặc định `open`). `GET /v1/quarantine/summary` gom theo `mapping_id`. `POST /v1/quarantine/reprocess` nhận body tùy chọn và trả `checked == resolved_accepted + resolved_rejected + resolved_ignored + still_open`.
- **Giai đoạn 2 (đã sẵn sàng bộ dữ liệu 533 loại hình `gcid:*`):**
  - Dataset: `src/fnb_scenario_api/db/data/gbp_fnb_categories.json` (`530` từ nhóm `Food & Drink` của `lobstrio/google-business-categories`, bản cập nhật `2026-11-12`, giấy phép **`CC BY 4.0`** — nguồn https://www.lobstr.io/blog/google-business-categories + `3` nhãn bổ sung liên quan trực tiếp đến F&B/nightlife VN: `gcid:night_club`, `gcid:live_music_venue`, `gcid:bubble_tea_store`).
  - `46` loại hình phổ biến đã có tên tiếng Việt chuẩn hóa (`name_vi`); các mục còn lại tạm giữ `name_vi = name_en` để dịch dần mà không tự bịa. `69` loại hình khớp trực tiếp `places_api_type` của Google Places API (New) Table A.
  - Nạp hàng loạt idempotent qua `scripts/import_gbp_categories.py` → `POST /v1/categories/bulk-import` (`source` mặc định `"gbp_bulk_import"`, trả `aliases_skipped_conflict` nếu alias đụng mapping đã có, chống đụng độ alias `name_en`/`name_vi` trùng sau chuẩn hóa trong cùng batch).

## 6. Hard Gates chính

- **`HG-PII-01`**: chặn mọi trường thừa/PII tác giả (`extra="forbid"`) và loại khoảng trắng/ký tự ẩn ở toàn bộ input schemas.
- **`HG-REV-01..05`**: kiểm soát chất lượng review đầu vào ở Lớp 1.
- **`HG-CAT-01..03`**: mã `category_code` hợp lệ (`^gcid:[a-z][a-z0-9_]*$`, tối đa `100` ký tự), tối đa 9 `secondary_categories` (sau khi dedupe case/khoảng trắng), fail-closed category chưa duyệt hoặc đang tắt mềm (`is_active=false`).
- **`HG-BIZ-01..02`**:
  - `HG-BIZ-01` (`business_id`): không placeholder/khoảng trắng/URL/email/handle/SĐT, tối đa `160` ký tự; tự động fallback từ `place_id` khi ingest nếu không truyền riêng.
  - `HG-BIZ-02` (`business_url`): chỉ chấp nhận `http://` hoặc `https://` hợp lệ (không `user:pass@`), xóa fragment và tracking params (`utm_*`, `fbclid`, `gclid`, `igsh`, `ref`, `mc_cid`, `mc_eid`, `si`), chặn tham số nhạy cảm (`token`, `access_token`, `api_key`, `apikey`, `key`, `signature`, `sig`, `cookie`, `auth`, `password`, `secret`), tối đa `500` ký tự sau chuẩn hóa.
- **`HG-SCN-01..04`**: `scenario_title` (6–160 ký tự, không placeholder, không PII/URL), `business_name` khác rỗng/không placeholder/không PII (áp dụng cả khi ingest), `scenario_description` đủ nội dung & không lộ SĐT/email/URL/handle, quét PII trên `district` và `highlights`, `location` ∈ `HCM | HAN | DAD`, chỉ liên kết tới `raw_reviews` ở trạng thái `accepted` có cùng `location` và `primary_category_code ∈ {primary, *secondary}`, từ chối `review_links` trùng ID khác role. *(Lưu ý: `scenario_description` hiện chưa áp cổng ngôn ngữ bắt buộc tiếng Việt ở tầng API.)*
