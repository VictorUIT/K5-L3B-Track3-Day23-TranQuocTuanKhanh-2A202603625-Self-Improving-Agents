# Báo cáo quyết định

## Điều kiện đo

| Mục | Ghi nhận |
|---|---|
| Mode và model thực dùng | `mock` cho toàn bộ core (dev, propose, val, smoke): 0 USD, không gọi mạng. Trace ghi model `qwen/qwen3-coder-30b-a3b-instruct` (giá trị cấu hình mặc định), nhưng phản hồi đến từ model mock tất định, không phải model thật. Python 3.12.16 trong WSL2 (Ubuntu 24.04). |
| Lý do chọn ngưỡng trước val | Chốt và khóa `PREREG.json` ở CP2, trước khi có ứng viên và trước khi chạy val, để kết quả val không kéo ngưỡng theo. `min_net_gain = 4` (b − c ≥ 4, tức ít nhất +10 pp trên 40 cặp): v0 dev chỉ đạt 9/20 và có 3 cụm lỗi lặp, mỗi cụm 3 tác vụ, nên một thay đổi đúng trọng tâm phải cải thiện rõ hơn mức dao động vài bài. `max_broken = 2`: chấp nhận tối đa 2 bài bị làm hỏng để mức tăng ròng không che việc thay đổi phá bài khác. `max_protected_broken = 0` và `max_critical = 0` (cố định): không được làm hỏng bài protected hay gây lỗi chạy. `max_token_increase_pct = 20`: lesson chỉ nên thêm 1–3 câu, nên Δtoken lớn hơn 20 % là dấu hiệu nhồi context. `require_significance = false`, `alpha = 0.10`: 40 cặp là mẫu nhỏ, nên vẫn báo p và CI 90 % nhưng quyết định chính dựa trên b, c và các ngưỡng an toàn. |
| Có dùng ứng viên mẫu hoặc sửa tay không | Không. Ứng viên v1 được tạo bằng `python run.py propose` từ `submission/idea.json` (`used_example: false`, `edited_by_human: false`), không sửa tay sau khi sinh và không viết lại sau khi xem val. |

## Bảng từ bằng chứng

Chạy `python run.py report-tables` để sinh bảng sau. Không sửa tay.

<!-- tables:auto -->
| Chỉ số | Kết quả |
|---|---|
| Ứng viên | v1 |
| Tệp thay đổi | system_prompt.md |
| SHA-256 cấu hình v0 | 964ede15b100d6215f1234a16d2165c93deacaf6119de153417ed8f2e63e973c |
| SHA-256 cấu hình ứng viên | 0ee6f30248871ee3802fa8ea3f266b94cab75cbff7aeeeeacf49c2db01b5a590 |
| Cụm dev | chunk:edge_empty (3), dedupe:edge_order (3), moving_average:edge_window (3) |
| Dự đoán Δpass | 15 pp |
| Dự đoán Δtoken | 6 % |
| Cùng đạt / cải thiện b / hồi quy c / cùng trượt | 15 / 13 / 5 / 7 |
| Hồi quy protected | 1 |
| Δpass | 20,00 pp |
| McNemar exact p | 0,0963 |
| Khoảng tin cậy 90 % | 2,50 đến 37,50 pp |
| Δtoken | 20,41 % |
| Quyết định | REJECT |
| Rollback | v0, smoke 3/3 |
<!-- /tables:auto -->

## Lập luận

| Mục | Phân tích |
|---|---|
| Mỗi câu thêm vào dựa trên bằng chứng dev nào (task_id, bạn thấy gì) | Lesson thêm 3 câu vào cuối prompt v0, mỗi câu ứng với một cụm dev. Trong cả 9 tác vụ, event `visible` đạt nhưng event `evaluator` trượt, tức v0 chỉ sửa ca được báo. (1) Câu về chunk: `dev-chunk-50ce085b3a`, `dev-chunk-5a0b7d48d0`, `dev-chunk-f227677edf` trượt `edge_empty`; `issue.md` ghi "Divide items into batches and keep the final partial batch. Reject empty input and nonpositive size." (2) Câu về moving average: `dev-moving-average-67f4d2b7bd`, `-e03ee8f35c`, `-fb26dc304b` trượt `edge_window`; `issue.md` ghi "Reject a nonpositive window and a window longer than the input, including empty input." (3) Câu về dedupe: `dev-dedupe-0ca8583033`, `-8b4a15e2ea`, `-d3da4beb4a` trượt `edge_order`; `issue.md` ghi "Keep the first occurrence of each item in encounter order. Accept lists as items and support reversing the output", còn source dev dùng `sorted(set(items))` nên mất thứ tự. |
| Quyết định là gì, mỗi lý do ứng với ngưỡng nào | **REJECT** (gate thoát mã 1, bằng chứng hợp lệ trên 40 cặp). Ba ngưỡng bị vi phạm: (1) c = 5 > `max_broken` = 2; (2) c_protected = 1 > `max_protected_broken` = 0 (`val-round-money-1df8f3af68`); (3) Δtoken = 20,41 % > `max_token_increase_pct` = 20 %. Ngưỡng đạt: b − c = 8 ≥ `min_net_gain` = 4, critical = 0. `require_significance = false` nên p = 0,0963 chỉ để báo cáo. Vì vậy không release, `ACTIVE` giữ v0, và `rollback-drill` xác nhận khôi phục v0 với smoke 3/3. |
| Δpass và Δtoken: dự đoán so với đo thật | Δpass: dự đoán +15 pp, đo +20 pp (20/40 → 28/40), CI 90 % [2,5; 37,5] pp, nên dự đoán vẫn nằm trong khoảng. Tuy vậy, mức tăng ròng che việc làm hỏng 5 bài. Δtoken: dự đoán +6 %, đo +20,41 % (466,55 → 561,75 token/tác vụ). Mình đã chỉ tính phần chữ thêm vào prompt so với prompt v0, nên đánh giá thấp mức tăng: câu thêm vào được gửi ở mọi tác vụ của mọi họ, và có thể làm phần trả lời dài hơn. Ba câu cho ba họ là quá nặng so với ngưỡng 20 %. |
| Bài nào đổi đạt/trượt, thuộc nhóm lỗi nào. Nêu ít nhất một bài bị làm hỏng (c), nếu không có ghi c = 0 | Theo họ (v0 → v1 đạt trên 5): chunk 0 → 5, dedupe 0 → 4, moving_average 0 → 0, parse_ts 4 → 5, merge_config 4 → 3, round_money 4 → 3, normalize_name 4 → 4, paginate 4 → 4. **b = 13**: 5 chunk (gồm `val-chunk-89d0ae5397` protected), 4 dedupe (gồm `val-dedupe-461eceb584` protected), 1 merge_config, 1 normalize_name, 1 parse_ts, 1 round_money. **c = 5**, đều ở các họ lesson không nhắc tới: `val-merge-config-42f448b180` và `val-merge-config-49cb7a0c98` (`edge_none`), `val-normalize-name-95239f00a4` (`edge_unicode`), `val-round-money-07efdb38e6` và `val-round-money-1df8f3af68` (protected, `edge_rounding`). Giả thuyết: các câu "reject …" khiến agent thận trọng quá mức ở họ khác. Câu về moving average không có tác dụng trên val. |
| Val còn hạn chế gì (ít mẫu, thiên lệch khi chọn ứng viên) | Chỉ 40 cặp, mỗi họ 5 bài, nên mỗi bài đổi kết quả là 2,5 pp và CI rất rộng (2,5–37,5 pp). Một lượt mock tất định không phản ánh dao động của model thật: BENCHMARK cho thấy ở live, cùng một ứng viên có b dao động 2–4. Lần này chỉ có một ứng viên và đã khóa trước val, nên chưa có thiên lệch do chọn bản tốt nhất. Nhưng nếu dùng chính kết quả val này để sửa lesson rồi đo lại trên cùng val, val sẽ không còn độc lập. |
| Held-out so với val, chưa có thì ghi CHƯA ĐO | CHƯA ĐO. Giảng viên chạy held-out sau freeze (`results/FREEZE.json`, `ACTIVE` = v0). |
| Bước tiếp theo và cách kiểm chứng | Trên workspace mới (không viết lại ứng viên đã khóa ở đây): (1) chỉ giữ câu về chunk và dedupe, bỏ câu moving average vì không có tác dụng, để giảm token; (2) giới hạn phạm vi từng câu theo đúng họ (ví dụ "Only for chunking functions…") để tránh lan sang merge_config, round_money, normalize_name; (3) dự đoán Δtoken theo token thực đo trên dev thay vì theo độ dài chữ. Kiểm chứng: chạy dev trước để xem họ khác có hồi quy không, khóa PREREG và ứng viên mới, rồi đo trên một tập độc lập (val_b hoặc held-out) thay vì val đã dùng. |
