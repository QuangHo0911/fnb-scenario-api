# fnb-failpoint-api

> **Mục tiêu:** Chứa các scenario (failpoint) của từng loại nhà hàng, ví dụ: fine dining, steak house, v.v.

## Vị trí trong hệ thống `~/opc`
- **Tầng:** `T1` *(Công cụ & API kịch bản dùng chung — tạm đặt `visibility: private`; đổi sang `T2` nếu chứa dữ liệu vận hành riêng của khách hàng)*
- **Đường dẫn:** `/Users/apple/Products/fnb-failpoint-api`
- **Kho dữ liệu nặng ngoài Git (nếu có):** `/Users/apple/Artifacts/fnb-failpoint-api/`

## Trạng thái
- Khởi tạo khung repo local (chưa chốt tech stack, schema scenario, hay đẩy lên GitHub remote).
- Mọi quyết định về cấu trúc scenario, danh sách loại hình nhà hàng (fine dining, steak house...), và public hay private cần xác nhận trước khi triển khai (`OPEN[blocking]`).
