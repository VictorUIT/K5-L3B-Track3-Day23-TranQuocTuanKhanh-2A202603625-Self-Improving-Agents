# Báo cáo quyết định

## Điều kiện đo

| Mục | Ghi nhận |
|---|---|
| Mode và model thực dùng | _(điền)_ |
| Lý do chọn ngưỡng trước val | Chốt và khóa `PREREG.json` ở CP2, trước khi có ứng viên và trước khi chạy val, để kết quả val không kéo ngưỡng theo. `min_net_gain = 4` (b − c ≥ 4, tức ít nhất +10 pp trên 40 cặp): v0 dev chỉ đạt 9/20 và có 3 cụm lỗi lặp, mỗi cụm 3 tác vụ, nên một thay đổi đúng trọng tâm phải cải thiện rõ hơn mức dao động vài bài. `max_broken = 2`: chấp nhận tối đa 2 bài bị làm hỏng để mức tăng ròng không che việc thay đổi phá bài khác. `max_protected_broken = 0` và `max_critical = 0` (cố định): không được làm hỏng bài protected hay gây lỗi chạy. `max_token_increase_pct = 20`: lesson chỉ nên thêm 1–3 câu, nên Δtoken lớn hơn 20 % là dấu hiệu nhồi context. `require_significance = false`, `alpha = 0.10`: 40 cặp là mẫu nhỏ, nên vẫn báo p và CI 90 % nhưng quyết định chính dựa trên b, c và các ngưỡng an toàn. |
| Có dùng ứng viên mẫu hoặc sửa tay không | _(điền)_ |

## Bảng từ bằng chứng

Chạy `python run.py report-tables` để sinh bảng sau. Không sửa tay.

<!-- tables:auto -->
| Chỉ số | Kết quả |
|---|---|
| Cấu hình khóa, ứng viên và cụm dev | _(điền)_ |
| Dự đoán, bảng ghép cặp và thống kê | _(điền)_ |
| Token, quyết định và rollback | _(điền)_ |
<!-- /tables:auto -->

## Lập luận

| Mục | Phân tích |
|---|---|
| Mỗi câu thêm vào dựa trên bằng chứng dev nào (task_id, bạn thấy gì) | _(điền)_ |
| Quyết định là gì, mỗi lý do ứng với ngưỡng nào | _(điền)_ |
| Δpass và Δtoken: dự đoán so với đo thật | _(điền)_ |
| Bài nào đổi đạt/trượt, thuộc nhóm lỗi nào. Nêu ít nhất một bài bị làm hỏng (c), nếu không có ghi c = 0 | _(điền)_ |
| Val còn hạn chế gì (ít mẫu, thiên lệch khi chọn ứng viên) | _(điền)_ |
| Held-out so với val, chưa có thì ghi CHƯA ĐO | _(điền)_ |
| Bước tiếp theo và cách kiểm chứng | _(điền)_ |
