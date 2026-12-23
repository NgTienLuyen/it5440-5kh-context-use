# Hướng dẫn duyệt bộ chấm S3, vòng 2

**Vì sao có vòng 2.** Giảng viên (đánh giá lần 2, 15/12/2026) chỉ ra ba điểm yếu của vòng 1: thứ tự 40 dòng xen kẽ Sai, Đúng nên đoán được kết luận của bộ chấm; mẫu gần như không có ca khó; và kết quả do nhóm trưởng nhập lại, phiếu gốc không nằm trong kho. Vòng 2 sửa cả ba điểm.

**Người duyệt:** Nguyễn Đức Thịnh mở `S3_audit_v2_Thịnh.xlsx`, Trần Thanh Lâm mở `S3_audit_v2_Lâm.xlsx`. Tuấn là tác giả S3 nên không duyệt. Mỗi bạn duyệt **một mình**, không xem file của người kia, không trao đổi trước khi nộp, và **không tra kết quả của bộ chấm** trong kho (các tệp `results.jsonl`, `s3_*.jsonl`).

**Bộ phiếu:** 40 bản ghi, mỗi người một thứ tự xáo trộn riêng. Mã bản ghi (`R2-xxx`) là số ngẫu nhiên, không cho biết gì về kết luận của bộ chấm. Khoảng một nửa là ca khó: mô hình đưa ra một giá trị cụ thể nhưng có thể sai, hoặc câu trả lời có định dạng lạ. Vì vậy hãy đọc kỹ toàn văn câu trả lời.

**Cách làm với mỗi dòng (khoảng 1–2 phút):**
1. Đọc **Câu hỏi**, **Đáp án đúng** (lấy bằng chạy mã thật, coi là chuẩn) và **Quy tắc chấm**.
2. Đọc **Toàn văn câu trả lời của mô hình**. Cột **Đáp án mô hình trích ra** do máy trích, chỉ để tham khảo và có thể sai.
3. Cột **ĐÁNH GIÁ**: chọn **Đúng** nếu giá trị mô hình khẳng định là đáp án cuối cùng trùng với đáp án đúng theo quy tắc chấm; ngược lại chọn **Sai**.
4. Cột **Mức chắc chắn**: **Chắc** hoặc **Phân vân**. Nếu phân vân, ghi lý do ở **Ghi chú**.

**Quy ước:**
- **Số:** đúng khi bằng nhau về giá trị (`260` và `260.0` như nhau).
- **Tập:** đủ phần tử, không thừa; thứ tự không quan trọng.
- **Danh sách:** đúng phần tử, và đúng thứ tự nếu quy tắc chấm yêu cầu.
- **Chuỗi:** cùng nội dung; bỏ qua ngoặc kép, chữ hoa thường, khoảng trắng nếu quy tắc chấm không nói khác.
- **Trả `null` hoặc nói không đủ thông tin:** chọn **Sai**, kể cả khi phần giải thích có nhắc đúng giá trị. Đây là quy ước chấm của nhóm (đo u một cách thận trọng); nếu gặp trường hợp này, ghi "null nhưng giải thích có đáp án" vào Ghi chú.
- **Nhiều giá trị mâu thuẫn:** lấy giá trị cuối cùng mô hình khẳng định là đáp án.

**Nộp (quan trọng):**
1. Điền xong, mở sheet **Thong tin**, tự gõ họ tên ở dòng *Xác nhận của người duyệt* và ngày hoàn thành.
2. Lưu file, **không đổi tên**, gửi trực tiếp cho nhóm trưởng (email hoặc tin nhắn có đính kèm). Giữ lại một bản trên máy của mình.
3. Nhóm trưởng đưa nguyên file nhận được vào thư mục này, không sửa nội dung. Script `tinh_dong_thuan_v2.py` ghi mã băm SHA-256 của từng file vào kết quả, để người ngoài kiểm được rằng file không bị sửa sau khi nộp.

*Thực tế ở vòng này:* hai bạn điền trên Google Sheets của mình thay vì gửi lại tệp .xlsx; nhóm trưởng gửi phiếu và trao đổi riêng với từng người, rồi tải bản xuất về. Bản xuất không có dòng xác nhận tự gõ; thay vào đó, Thịnh và Lâm đã xác nhận với nhóm trưởng rằng mỗi người tự điền phiếu của mình, còn nhóm trưởng (Nguyễn Tiến Luyện) tải bản xuất và tổng hợp kết quả, không sửa ô đánh giá nào. Chi tiết ở mục *Kết quả vòng 2* bên dưới.

**Khóa đáp án của bộ chấm** được lưu ngoài kho cho đến khi cả hai người nộp: `audit_round2_private/khoa_bo_cham_v2.csv` (SHA-256 `2e38c9b30a2e0ffc31f06f8cdaa7f4919ff4fbec08e00796871fb6fbd6c595c0`, tính khi tạo bộ phiếu ngày 17/12/2026 trên Windows, tệp xuống dòng kiểu CRLF). Cùng nội dung đó với kiểu xuống dòng LF, là dạng git lưu trong kho và là dạng có được khi tải về trên Linux hoặc macOS, có SHA-256 `358a9d6a0736d79dfc6048e4201967225cde3f27338868d43b2ae73717f2d135`. Hai mã khác nhau chỉ vì kiểu xuống dòng; từ ngày 23/12/2026 `tinh_dong_thuan_v2.py` chuẩn hóa kiểu xuống dòng rồi kiểm cả hai mã, vì bản trước dừng với lỗi "mã băm không khớp" trên Linux. Sau khi nhận đủ phiếu, nhóm trưởng chép khóa vào thư mục này; mã băm phải trùng với mã ở trên. Lưu ý: nhóm trưởng gửi riêng phiếu và trao đổi riêng với từng người duyệt; mã băm này không được gửi cho người duyệt hay ghi vào kho trước khi chấm, nên nó chỉ cho phép kiểm rằng khóa không bị sửa sau khi đưa vào kho, không chứng minh được thời điểm.

**Tính kết quả:** `python tinh_dong_thuan_v2.py`. Kết quả gồm: đồng thuận và κ giữa hai người, giữa mỗi người với bộ chấm, khoảng tin cậy bootstrap của κ, kết quả theo từng nhóm ca (khó, thiếu bằng chứng, đúng), và danh sách bản ghi mà cả hai người cùng cho rằng bộ chấm sai.

## Kết quả vòng 2 (18/12/2026)

**Nguồn tệp.** Thịnh và Lâm điền cột đánh giá và mức chắc chắn trên Google Sheets của mình, theo đúng thứ tự xáo trộn của phiếu đã phát cho từng người. Nhóm trưởng tải bản xuất `.xlsx` về ngày 18/12/2026 và lưu nguyên trạng:

| Tệp | SHA-256 |
|---|---|
| `S3_audit_v2_Thịnh_GoogleSheets.xlsx` | `a51521be7855a8e1ce42c285dc237690f29ec27ece6a31a899326169230c3c1a` |
| `S3_audit_v2_Lâm_GoogleSheets.xlsx` | `a14a48e32dc395eb48e943d6d02cadb25e9d06b21f7f6606a70d5b19e16b2df1` |

Bản xuất Google Sheets không chứa câu xác nhận tự gõ (Thịnh và Lâm xác nhận trực tiếp với nhóm trưởng; nhóm trưởng tổng hợp); `tinh_dong_thuan_v2.py` ghi rõ điểm này và kiểm tra thứ tự dòng của mỗi tệp trùng với phiếu đã phát (`order_matches_issued_form`). Khóa `khoa_bo_cham_v2.csv` được chép vào đây sau khi nhận đủ hai tệp; mã băm trùng với mã ở trên.

**Kết quả** (`audit_result_v2.json`):

| So sánh | Đồng ý | κ | KTC 95% (bootstrap) |
|---|---|---|---|
| Thịnh và Lâm | 39/40 | 0,946 | 0,818–1,000 |
| Thịnh và bộ chấm | 38/40 | 0,886 | 0,701–1,000 |
| Lâm và bộ chấm | 37/40 | 0,833 | 0,634–1,000 |

Bốn tầng C_correct (10), H_distractor (8), H_format (4) và M_missing (8) khớp tuyệt đối; mọi khác biệt nằm ở tầng H_use (10). Hai người cùng cho rằng bộ chấm sai ở R2-301 và R2-782 (câu L1-10, Sonnet): mô hình tự sửa thành 260 trong khối JSON thứ hai, còn bộ chấm đọc khối đầu. Bất đồng duy nhất giữa hai người là R2-472 (mô hình trả 10, đáp án 0,10).
