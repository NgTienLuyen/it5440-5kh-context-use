# Ma trận tính mới

Bảng này đặt đề tài cạnh các công trình gần nhất, theo Bảng II của bản IEEE và Bảng 2.3 của báo cáo. Các ô được điền từ toàn văn, trừ ContextBench (ghi rõ bên dưới). "Theo cấu tạo" nghĩa là thí nghiệm đặt trước mã cần thiết có mặt hay không, thay vì đo lại sau khi chạy.

| Công trình | Đơn vị bằng chứng | Điều khiển a | Tách từ chối và đoán sai | Lặp lại | Ngôn ngữ | Độ dài tối đa |
|---|---|---|---|---|---|---|
| Lost in the Middle [5] | Tài liệu; cặp khóa–giá trị | Theo cấu tạo (luôn có) | Không | Không | Ngôn ngữ tự nhiên | ≈16K |
| Same Task, More Tokens [10] | Hai đoạn then chốt | Theo cấu tạo (luôn có) | Một phần | Không | Ngôn ngữ tự nhiên | ≈3K |
| Sufficient Context [12] | Ngữ cảnh truy xuất | LLM phân loại sau khi chạy | Có | Không | Ngôn ngữ tự nhiên | 6K |
| RAGChecker [35] | Mệnh đề | Đo sau | Không | Không | Tiếng Anh | Không nêu |
| Štorek và cộng sự [6] | Hàm | Theo cấu tạo (luôn có) | Không | Không | Python, JavaScript, PHP | ≈16K |
| LongCodeU [9] | Hàm | Theo cấu tạo; có điều kiện không ngữ cảnh | Không | Không | Python | 128K |
| CodeRAG-Bench [32] | Tài liệu | Chỉ ở điều kiện gold | Không | Không | Python | Không nêu |
| RepoGraph [25] | Dòng mã, đồ thị k bước | Không | Không | Không | Python | ≈10,5K |
| Code Comprehensor [20] | Phương thức kèm tài liệu | Đo độ bao phủ so với gold | Không | Không | C/C++ | Không nêu |
| LongCodeZip [26] | Khối hàm, rồi dòng | Không | Không | Một phần | Python; 6 ngôn ngữ | ≈11,5K |
| **Đề tài này** | Hàm hoặc đơn vị mã, tập cần thiết từ vết thực thi | **Theo cấu tạo cả hai phía** (a = 1 và a = 0, S4-B); S3 đo theo hai loại gold | **Có** (S4-B) | **Năm lần chạy độc lập, có gộp** (Qwen2.5-Coder) | Python | 32K |

**ContextBench [53]** cung cấp ngữ cảnh gold do người gán cho 1.136 tác vụ giải quyết vấn đề, và kiểm tra gold có đủ hay không bằng cách cho LLM viết bản vá chỉ từ ngữ cảnh đó rồi chạy kiểm thử. Bài được thêm ngày 23/12/2026 theo gợi ý của giảng viên. Thông tin lấy bằng Claude Code từ trang arXiv và bản HTML; chưa thành viên nào đọc toàn văn, nên bài chưa có dòng trong bảng.

## Điểm mới và điểm không mới

| Nội dung | Mới hay không |
|---|---|
| Công thức Acc = a·u + (1 − a)·g | **Không mới**: là đẳng thức xác suất, cùng logic với Joren và cộng sự [12] |
| Đặt a bằng 0 hoặc 1 trên mã bằng bao đóng phân tích tĩnh, kiểm bằng vết thực thi | Mới so với các công trình trong bảng |
| Tám kiểm soát hiệu lực đo, kèm số đo mức tác động của từng nguồn sai lệch | Mới ở việc định lượng cùng lúc trên một bộ nghiên cứu; từng nguồn sai lệch đã được biết |
| Hồ sơ vị trí E, D lặp lại qua năm lần chạy và phân tích gộp | Mới ở thiết kế lặp lại; hiệu ứng vị trí đã được biết |
| So gold viết tay với gold theo vết, chỉ ra gold viết tay chưa đủ ở câu luồng dữ liệu nhiều tầng | Mới trong phạm vi `frostline`; là phân tích post hoc trên 12 câu |
| Các chiến lược BM25, DGC | **Không mới**: DGC là đại diện đơn giản, không học, của họ phương pháp dùng đồ thị gọi |

"Mới" ở đây chỉ so với các công trình đã đọc. Tổng quan chưa phải tổng quan có hệ thống: 103 bài qua vòng sàng lọc trên OpenAlex chưa được đọc toàn văn.
