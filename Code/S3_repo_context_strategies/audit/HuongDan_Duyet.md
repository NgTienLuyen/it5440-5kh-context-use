# Hướng dẫn duyệt 40 bản ghi của bộ chấm S3

**Mục đích:** kiểm tra bộ chấm tự động của S3 có chấm đúng hay không. Thầy yêu cầu bước này phải do người thật làm, độc lập, nên mỗi bạn duyệt **một mình**, không xem file của người kia và không trao đổi kết quả trước khi nộp.

**File:** Thịnh mở `S3_audit_Thịnh.xlsx`, Lâm mở `S3_audit_Lâm.xlsx`. Hai file có cùng 40 dòng, cùng thứ tự. Bộ chấm tự động đã chấm các bản ghi này, nhưng kết luận của nó **được ẩn đi** để không ảnh hưởng đến người duyệt.

**Cách làm với mỗi dòng (khoảng 1 phút một dòng):**
1. Đọc **Câu hỏi** và **Đáp án đúng**. Đáp án đúng lấy bằng cách chạy mã thật, nên coi là chuẩn.
2. Đọc **Toàn văn câu trả lời của mô hình**. Cột **Đáp án mô hình trích ra** chỉ để tham khảo, có thể sai.
3. Ở cột vàng **ĐÁNH GIÁ**, chọn trong danh sách:
   - **Đúng:** câu trả lời của mô hình có cùng giá trị với đáp án đúng, theo **Quy tắc chấm** của câu đó.
   - **Sai:** giá trị khác, thiếu, thừa, hoặc mô hình nói không đủ thông tin.
4. Nếu phân vân, vẫn chọn một kết luận và ghi lý do vào cột **Ghi chú**.

**Quy ước:**
- **Số (`number`):** đúng khi bằng nhau về giá trị; bỏ qua định dạng như `260` với `260.0`.
- **Tập (`set`):** đúng khi có đủ các phần tử và không thừa phần tử nào; thứ tự không quan trọng.
- **Danh sách (`list`):** cần đúng phần tử, và đúng thứ tự nếu quy tắc chấm yêu cầu.
- **Chuỗi (`string`):** đúng khi cùng nội dung; bỏ qua khác biệt về dấu ngoặc kép, chữ hoa, chữ thường hoặc khoảng trắng nếu quy tắc chấm không nói khác.
- Mô hình trả lời "không đủ thông tin" hoặc `null` thì chọn **Sai**.
- Nếu câu trả lời có nhiều giá trị mâu thuẫn nhau, lấy giá trị cuối cùng mô hình khẳng định là đáp án.

**Nộp:** gửi lại file đã điền cho nhóm trưởng. Khi đủ cả hai file, chạy `python tinh_dong_thuan.py` để có tỷ lệ đồng thuận giữa hai người, giữa mỗi người với bộ chấm, và hệ số κ.

## Kết quả (12/12/2026)

Phiếu gốc của hai người duyệt lưu ngoài kho; nhóm trưởng nhập lại kết quả vào `ket_qua_nhap_lai.csv` và vào cột ĐÁNH GIÁ của hai file `S3_audit_*.xlsx` (sheet `NguonDuLieu` trong mỗi file ghi rõ nguồn). Chạy `python tinh_dong_thuan.py` ra `audit_result.json` và `manual_audit_sample_human.csv`: hai người đồng ý với nhau và với bộ chấm ở 40/40 bản ghi, κ = 1,0; không có bản ghi nào bộ chấm sai.
