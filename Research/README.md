# Định hướng nghiên cứu tiếp theo

Tệp này phát triển mục 6.4 của báo cáo. Các câu hỏi, ngưỡng và thứ tự dưới đây là **đề xuất**; ngưỡng phải được nhóm chốt và ghi trước khi chạy. Chưa thí nghiệm nào trong tệp này được thực hiện. Vị trí của đề tài so với các công trình gần nhất: [`MaTran_TinhMoi.md`](MaTran_TinhMoi.md).

## 1. Kết quả dùng lại được

- **Giao thức và tám kiểm soát V1–V8**, kèm mã đo hồ sơ vị trí cho mô hình bất kỳ (`Code/analysis/position_profile.py`).
- **Bộ sinh SemTrace-Dep** điều khiển a theo cấu tạo (C3call, C3ref).
- **`ccbench` và repository `frostline`**: 64 câu hỏi có đáp án bằng thực thi, 13 chiến lược dựng ngữ cảnh.
- **Nhật ký thô** của mọi lần chạy, đủ để tính lại mà không gọi mô hình.
- **Hai kết quả vững nhất**: E < 0 ở Qwen2.5-Coder qua năm lần chạy; chọn lọc có xếp hạng hơn cắt 33–50 điểm ở S3.

## 2. Hạn chế

- Gold viết tay của S3 chưa đủ ở câu L4; a ở mức này bị ước lượng quá cao.
- Mỗi ô chạy một lần; 17–30% mục có thể đổi kết quả khi chạy lại hoặc đổi thứ tự.
- Mô hình mở đều thuộc dòng Qwen; đối chứng qwen3.5-9B gần trần.
- Hai nút thắt được đo trên hai nhóm mô hình khác nhau.
- Một repository, mã Python, tối đa 32K token.

## 3. Vấn đề, câu hỏi và điều kiện bác bỏ

| | Câu hỏi | Dự đoán | Bị bác bỏ nếu |
|---|---|---|---|
| **NC1** | Với gold L4 đã dựng lại thành tập đủ để trả lời, u ở L4 có cao như L1–L3 không? | Có: 33% hiện nay là thiếu bằng chứng | Gold mới đủ khi đứng một mình (đúng ít nhất 11/12) nhưng u của BM25 hoặc DGC ở L4 vẫn dưới 80% |
| **NC2** | Ưu thế vị trí đầu là đặc tính của họ Qwen2.5-Coder hay của mô hình nhỏ nói chung? | Chưa có dự đoán có căn cứ | "Đặc tính của họ" bị bác bỏ nếu một mô hình ngoài họ, C0 ở 60–70%, cũng có E < 0 với khoảng tin cậy 95% không chứa 0 |
| **NC3** | Các kết quả then chốt có giữ khi lặp ba lần mỗi ô không? | Dấu của E và chênh lệch 14B–7B giữ nguyên | Dấu của E đổi ở ít nhất một trong ba lần, hoặc khoảng tin cậy có tính cả biến thiên giữa các lần chạy chứa 0 |
| **NC4** | Cùng một mô hình có gặp cả hai nút thắt không? | Có: thiếu bằng chứng ở ngân sách nhỏ, dùng kém khi nhiều nhiễu | Qwen2.5-Coder-14B trên S3 có u thấp ngay cả khi đủ gold và ít nhiễu; khi đó khác biệt là do mô hình, không do cách dựng ngữ cảnh |
| **NC5** | LongCodeZip, hiệu chỉnh chú ý theo vị trí và Self-Route chạy thật có cải thiện đúng thành phần đã dự đoán không? | Nén giúp mô hình nhỏ; hiệu chỉnh chú ý chỉ giúp mô hình có D > 0 | Mức cải thiện không khác giữa mô hình có D > 0 và mô hình có E < 0 |

## 4. Phương pháp dự kiến

**Dựng lại gold L4 (NC1), làm trước mọi việc khác:**
1. Bắt đầu từ tập đơn vị được thực thi, vì với tập này hai mô hình đúng 12/12.
2. Bỏ từng đơn vị; giữ lại đơn vị nào mà khi thiếu thì mô hình trả lời sai.
3. Dùng ít nhất một mô hình **khác** các mô hình được đánh giá, lặp nhiều lần mỗi phép bỏ vì kết quả có thể dao động.
4. Một người không tham gia viết `frostline` kiểm lại từng tập.
5. Ghi trước ngưỡng, rồi tính lại a, u, g bằng `s3_sufficiency.py`.

Phương pháp này gần với cách tìm ngữ cảnh đủ tối thiểu của Jia và cộng sự ([27]), nhưng áp dụng cho câu hỏi hiểu mã thay cho sửa lỗi.

**Các câu hỏi còn lại:** ghép cặp theo mục, đáp án bằng thực thi, McNemar chính xác, Holm trong mỗi họ so sánh, gộp hiệu ứng ngẫu nhiên khi có từ ba lần chạy; ghi trước giả thuyết như ở S1, S3, S4.

## 5. Thí nghiệm bổ sung

| Việc | Cho | Khối lượng ước tính | Cần |
|---|---|---|---|
| Dựng lại gold 12 câu L4 | NC1 | trung bình khoảng 75 đơn vị được thực thi mỗi câu, tức khoảng 900 phép bỏ cho một lượt | một mô hình ngoài nhóm được đánh giá; một người kiểm |
| Hiệu chỉnh độ khó để qwen3.5-9B đạt 60–70% ở C0, chạy lại S5 | NC2 | 50 mục × 6 điều kiện × 2 độ dài | máy của Lattana hoặc tương đương |
| Thêm ít nhất một họ ngoài Qwen | NC2 | như trên cho mỗi mô hình | máy có từ 16 GB |
| Lặp thêm hai lần các ô then chốt của S4 | NC3 | thí nghiệm A của 7B và 14B | máy của Hiếu hoặc tương đương (lần đầy đủ 880 truy vấn mất 2 giờ 52 phút) |
| Chạy Qwen2.5-Coder-14B trên các chiến lược của S3 | NC4 | 64 câu × số chiến lược × 4 ngân sách | 48 GB bộ nhớ như máy M4 Pro |
| LongCodeZip, hiệu chỉnh chú ý, Self-Route thật | NC5 | trên SemTrace-Dep và `frostline` | mã của các tác giả |

## 6. Nơi công bố

| Bản | Nơi phù hợp | Điều kiện trước khi nộp |
|---|---|---|
| Bản hội nghị (10 + 2 trang, đã có bản ẩn danh) | ESEM hoặc ICPC | NC1; kho ẩn danh; kiểm tra hạn nộp và thể lệ trên trang của hội nghị |
| Bản ngắn, nếu cần nhanh | LLM4Code hoặc FORGE | NC1 |
| Bản dài | Empirical Software Engineering (EMSE) | NC1, NC2, NC3 |

Chưa nộp bản nào. Trước khi nộp, kể cả arXiv, nhóm cần thống nhất với giảng viên về nội dung, danh sách tác giả và nơi nộp.

## 7. Kế hoạch và người tiếp tục

| Giai đoạn (đề xuất) | Việc | Kết quả |
|---|---|---|
| 1. Tháng 1/2027 | NC1: dựng lại gold L4, tính lại a, u, g | Bản sửa của S3; quyết định có nộp bản hội nghị không |
| 2. Tháng 2–3/2027 | NC3, NC2: lặp ô then chốt; hiệu chỉnh độ khó; thêm họ mô hình | Phân tích gộp mới |
| 3. Tháng 4–5/2027 | NC4, NC5 | Bản dài |

**Người tiếp tục: chưa chốt.** Mỗi thành viên tự ghi nếu muốn tham gia sau học phần:

| Thành viên | Tham gia tiếp (có/không) | Phần muốn làm |
|---|---|---|
| Nguyễn Tiến Luyện | chưa trả lời | |
| Nguyễn Đức Thịnh | chưa trả lời | |
| Nguyễn Ngọc Tuấn | chưa trả lời | |
| Vũ Ngọc Vinh | chưa trả lời | |
| Lattana Aphixay | chưa trả lời | |
| Trần Thanh Lâm | chưa trả lời | |
| Nguyễn Văn Hiếu | chưa trả lời | |
