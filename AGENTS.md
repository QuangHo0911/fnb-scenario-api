# AGENTS.md — fnb-failpoint-api

- Trước khi làm việc lớn hoặc lưu file nặng, đọc `/Users/apple/opc/ROUTER.md` và `/Users/apple/opc/PRINCIPLES.md`.
- **Ranh giới dữ liệu:** Không commit API key, `.env`, hay dữ liệu sự cố nội bộ của khách hàng khi chưa xác nhận phạm vi bảo mật (`public_firewall.py`).
- **Không tự bịa:** Thiếu spec về tech stack, schema scenario hoặc tiêu chí phân loại loại hình nhà hàng thì gắn `OPEN[blocking]` và hỏi lại.
- **File nặng** (dataset lớn, media minh họa, bản xuất báo cáo) lưu tại `/Users/apple/Artifacts/fnb-failpoint-api/` và niêm phong bằng `python3 /Users/apple/opc/spine/artifact_seal.py seal /Users/apple/Artifacts`.
