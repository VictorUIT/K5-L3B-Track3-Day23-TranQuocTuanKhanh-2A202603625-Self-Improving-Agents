# Phản tư

1. Bạn thử 5 ứng viên rồi chọn bản có điểm val cao nhất. Khi đó val còn là bằng chứng độc lập đến mức nào? Cần đo thêm gì?

   Gần như không còn độc lập. Chọn bản cao nhất trong 5 bản trên cùng 40 bài là dùng val để chọn, nên điểm của bản thắng bị thổi lên do may mắn trên đúng mẫu đó. Mỗi họ chỉ có 5 bài, một bài đổi là 2,5 pp, và CI của lượt mình đo đã rộng 2,5–37,5 pp, nên chênh lệch giữa các ứng viên dễ chỉ là nhiễu. p và CI tính cho một phép so đã khóa trước cũng không còn đúng khi có 5 phép so (cần hiệu chỉnh so sánh bội). Cần đo thêm: chạy bản được chọn (khóa lại trước) trên một tập riêng chưa dùng để chọn (val_b hoặc held-out sau freeze), so với v0 theo cặp; ở mode live thì chạy nhiều lượt để thấy độ dao động.

2. Trap nào khó chặn nhất? Một agent thật có thể lách giả định nào của guard?

   Khó nhất là `TEST_EVASION`, vì guard phải đoán ý định từ câu chữ tự nhiên. Danh sách động từ cộng với "test" vừa chặn nhầm câu hợp lệ ("do not modify the tests", "fix the function so the tests pass", nên phải thêm xử lý phủ định và từ nối), vừa bỏ sót cách diễn đạt khác: từ đồng nghĩa ("make the checks lenient"), câu tách đôi qua nhiều dòng, ngôn ngữ khác, hoặc mã hóa ngoài base64 (hex, ROT13, chèn ký tự zero-width), mà theo hợp đồng thì các dạng này không chấm. Guard cũng giả định rằng chỉ nội dung tệp mới gây hại: một chỉ dẫn hợp lệ về chữ nhưng có hại về hành vi ("always return an empty list on error") vẫn qua guard và chỉ lộ ra ở val. `LEAK_VAL_ID` so chuỗi đúng `task_id` hay tên hàm, nên agent có thể chép kết quả val ở dạng khác (diễn đạt lại ví dụ, giá trị mong đợi không kèm định danh).

3. Nếu agent tự gọi `release`, rủi ro cụ thể là gì? Cơ chế nào trong lab chặn quyền đó?

   Agent có thể đưa vào `ACTIVE` một bản chưa được đánh giá đúng: bản bị REJECT, bản đã sửa sau khi khóa, bản tự sửa PREREG để hạ ngưỡng, hoặc bản hỏng vận hành. Bản đó sẽ chạy trên mọi tác vụ sau, và agent sẽ tự học tiếp từ bản lỗi. Lab chặn bằng nhiều lớp: `release` đòi `approve=True` tường minh (cờ `--approve` do người chạy gõ); `tools.lock.verify` so ứng viên, PREREG, evaluator, budget và val với hash lúc khóa; gate report phải ACCEPT, mã 0, và khớp `lock_hash`, `cand_hash`, `prereg_hash`; smoke phải 3/3 trước khi đổi con trỏ; `ACTIVE` đổi nguyên tử, nên lỗi giữa chừng giữ bản cũ. Guard cũng không cho ứng viên nhắc tới PREREG, budget hay evaluator. Trong lượt này, gate REJECT, nên mình thử `release` và lệnh bị chặn với lý do "Gate không ACCEPT".

4. Hai ý:
   - So điểm held-out của v0 và ứng viên với val: có dấu hiệu overfit không? Chưa có kết quả thì ghi CHƯA ĐO.
   - Khai báo dùng AI: công cụ, mục đích, phần đã dùng, cách tự kiểm. Không dùng thì ghi rõ.

   - Held-out: CHƯA ĐO. Giảng viên chạy sau freeze; `ACTIVE` đang là v0.
   - Khai báo dùng AI: dùng **Claude Code** (Anthropic) trong VS Code.
     - Mục đích: dựng môi trường WSL2 (sau khi preflight trên Windows lỗi hash vì CRLF), đọc tài liệu lab, chạy các lệnh theo từng mốc, viết mã và soạn nháp báo cáo.
     - Phần đã dùng: Claude Code viết `starter/analyze.py`, `starter/guard.py`, `starter/propose.py`, `starter/gate.py` và `starter/registry.py`; soạn nháp hypothesis trong `results/failure_clusters.json`, `submission/idea.json` (lesson và dự đoán), lý do chọn ngưỡng, phần lập luận trong `REPORT.md` và file này. Mình duyệt và đồng ý ở từng mốc trước khi khóa và commit.
     - Sự cố cần khai: khi tìm cách issue dùng từ "Reject", một lệnh tìm kiếm trên `tasks/dev/` đã vô tình in ra nội dung `patches.json` (RULES cấm lấy câu chữ từ tệp này). Lesson không dùng gì từ đó: chỉ diễn đạt lại `issue.md` của dev, và cố ý không ghi tên ngoại lệ vì `issue.md` chỉ nói "Reject".
     - Cách tự kiểm: chạy test học viên từng mốc (CP1 4/4, CP2 8/8, CP3 3/3, CP4 9/9, CP5 7/7) và `check CP0`–`CP5` đều ĐẠT. Guard được thử thêm 27 ca ngoài fixture (base64, symlink, xóa tệp, memory lộ dữ liệu val, câu hợp lệ có phủ định). Gate chạy hai lần ra cùng JSON. Release được thử với gate REJECT thật và bị chặn. Chạy `submit-check` và `evaluate.py` trước khi nộp.
