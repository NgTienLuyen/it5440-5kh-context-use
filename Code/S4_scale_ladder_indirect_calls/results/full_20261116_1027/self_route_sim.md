# Mô phỏng định tuyến kiểu Self-Route trên nhật ký S4-B (post hoc, thăm dò)

| Mô hình | n | Luôn C3call | Luôn C3ref | Định tuyến | Số câu chuyển sang C3ref | Token TB/câu (định tuyến; luôn C3ref) | McNemar định tuyến vs C3ref |
|---|---|---|---|---|---|---|---|
| qwen2.5-coder:14b | 40 | 0 | 23 | 15 | 24 | 557.6; 415.9 | b=0, c=8, p=0.0078 |
| qwen2.5-coder:7b | 40 | 0 | 10 | 1 | 5 | 363.3; 415.9 | b=0, c=9, p=0.0039 |

Định tuyến: trả lời với C3call (thiếu bằng chứng theo cấu tạo); chỉ khi mô hình trả UNKNOWN mới lấy câu trả lời với C3ref. Câu trả lời cả hai bước lấy từ cùng lần chạy ở nhiệt độ 0, không gọi mô hình mới; vì vậy đây là mô phỏng, không phải một hệ định tuyến đã chạy thật.
