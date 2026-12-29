# Connectors (`reverse-api-engineer` / nguồn nội bộ)

- Lưu toàn bộ file capture `.har` và raw snapshots **ngoài Git** tại `/Users/apple/Artifacts/fnb-scenario-api/`.
- Không thêm logic vượt CAPTCHA hay anti-bot.
- Loại bỏ hoàn toàn thông tin định danh người viết review (`author_name`, `author_url`, `profile_url`, `avatar_url`, `reviewer_id`, `user_id`) **trước** khi gửi vào `POST /v1/ingest/reviews`.
- Viết adapter kế thừa `BaseReviewAdapter` tại `src/fnb_scenario_api/adapters/`.
