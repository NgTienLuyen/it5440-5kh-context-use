# P · Lần chạy lặp độc lập của S1 (Ollama)

| Mục | Nội dung |
|---|---|
| Câu hỏi nghiên cứu | RQ3 (vị trí), RQ4 (thu gọn C3, sắp xếp lại C2), RQ1 (V1) |
| Thành phần đo | Sử dụng $u$ (nhiễu, vị trí, sắp xếp lại, thu gọn); $a = 1$ |
| Dữ liệu | Cùng nguyên tắc với S1: hàm đích gọi chuỗi 2 hàm và 1 hàm trực tiếp, trả về danh sách 2 giá trị; mỗi hàm có hai phép cộng/trừ hằng số và một nhánh ngưỡng |
| Điều kiện | C0; C1 ở ba vị trí (≈3,7K token); C2: khối cần thiết dồn ra cuối; C3: bao đóng đồ thị gọi tĩnh tính từ ngữ cảnh C1 |
| Mô hình, máy | Qwen2.5-Coder-7B (Q4_K_M), Ollama, MacBook Pro M2 Pro 16 GB; nhiệt độ 0; suy luận từng bước; tối đa 2 048 token ra |
| Quy mô | 50 mục × 6 điều kiện = 300 truy vấn (10–11/11/2026) |
| Phân tích | Thăm dò. Bể nhiễu được sinh lại theo vị trí nên P **vi phạm V1**; thành phần bể nhiễu theo vị trí được đo lại ở `../analysis/03_cross_study/pilot/regen.py` |

## Cấu trúc

```
P_replication_ollama/
├── pilot.py                 bộ sinh, bộ dựng ngữ cảnh C0–C3, bộ chạy, bộ chấm (bản dùng cho kết quả chính)
├── pilot_v1.py, pilot_v2.py các phiên bản trước, giữ để đối chiếu
├── calib_*.log, run_*.log   nhật ký hiệu chỉnh và các lần chạy
├── results/                 bản ghi JSONL; kết quả chính: qwen2.5-coder_7b_20261111_071717.jsonl
└── README.md, REPORT.md, REPORT.pdf   hướng dẫn và báo cáo gốc
```

## Chạy lại

```bash
ollama pull qwen2.5-coder:7b
python pilot.py --dry-run --n 5
python pilot.py --n 50 --tokens 2000 --cot --max-out 2048 --seed 2 --k 3 --m 2 --depth 2
```

## Kết quả chính

- C0 68,0% (34/50); C1 đầu / giữa / cuối: 30% / 32% / 12%.
- C3 (bao đóng) 74,0%, ngang C0: thu gọn ngữ cảnh khôi phục độ chính xác. C2 (dồn khối ra cuối) chỉ 26%.
- Hiệu chỉnh cho thấy trả lời trực tiếp đạt 0/20, 0/10, 0/10 ở C0, nên dùng suy luận từng bước.

Vị trí trong báo cáo tiểu luận: Bảng 5.11, Bảng 5.14, Hình 5.2, Hình 5.3.

## Nguồn gốc

Gói `pilot_bundle_20261111/pilot`. Đã bỏ `REPORT.docx` (trùng nội dung với `REPORT.md` và `REPORT.pdf`).
