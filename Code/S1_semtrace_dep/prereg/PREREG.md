# Đăng ký trước (pre-registration) – quy trình đóng băng

Mục đích: các ngưỡng quyết định (H1–H3), họ phép kiểm (K1–K5b), lưới thí nghiệm, hạt giống và mã nguồn
phải cố định TRƯỚC khi mô hình nhìn thấy tập kiểm tra. Nhờ đó kết luận không phụ thuộc vào việc chọn ngưỡng sau khi thấy dữ liệu.

## Những gì là đề xuất, chưa phải quyết định
- Ngưỡng 15 / 10 / 5 điểm phần trăm trong `hypotheses.json` do người soạn đề cương đề xuất; không có cơ sở thực nghiệm từ tài liệu. Nhóm cần thảo luận và sửa.
- Chọn mô hình, L, các vị trí p, số mục n trong `configs/run_main_p0.json` và `configs/data_main.json` cũng chưa chốt.
- Họ phép kiểm gồm 6 phép (K5 tách K5a/K5b), khác đề cương (5 phép). Hiệu chỉnh Holm bảo thủ hơn; nhóm cần xác nhận.

## Trình tự
1. Dùng tập `dev` (hạt giống 20261111) cho pilot, hiệu chỉnh `token_scale`, kiểm tra tái hiện (`replicate`) và chỉnh cấu hình.
2. Sửa `prereg/hypotheses.json` và các cấu hình cho đến khi nhóm đồng ý.
3. `python run.py freeze --note "lý do"`: ghi `prereg/FROZEN.json` (băm SHA-1 các tệp, băm mã nguồn `src/`, thời điểm).
4. `run` và `verify` với `split=test` từ chối chạy nếu thiếu `FROZEN.json` hoặc băm không khớp (trừ khi dùng `--allow-unfrozen`, khi đó báo cáo ghi rõ).
5. Mọi thay đổi sau khi đóng băng (lỗi mã, đổi mô hình) ghi lại thành mục điều chỉnh có ngày, và đóng băng lại; kết quả trước và sau điều chỉnh báo cáo riêng.

## Giới hạn của cơ chế này
Đóng băng là cơ chế tự kỷ luật cục bộ: người dùng có quyền sửa/xóa tệp. Nếu cần bằng chứng độc lập về thời điểm, đưa
`FROZEN.json` vào kho git và ghi commit (hoặc đăng lên OSF/AsPredicted).
