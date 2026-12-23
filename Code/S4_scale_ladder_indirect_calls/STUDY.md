# S4 · Thang quy mô có kiểm soát và lời gọi gián tiếp

| Mục | Nội dung |
|---|---|
| Câu hỏi nghiên cứu | RQ5 (hành vi khi thiếu bằng chứng), RQ3 (vị trí theo quy mô), RQ4 (nhiễu theo quy mô), RQ1 (V7, V8) |
| Thành phần đo | Thí nghiệm A: $u$ theo quy mô và vị trí. Thí nghiệm B: $a$ và $g$ khi có lời gọi gián tiếp |
| Dữ liệu | Bộ sinh SemTrace-Dep (k=2 hoặc 3, nhánh chẵn/lẻ, tên `fn_xxxx`), ≈3,7K token nhiễu cố định theo mục (V1: 0/60 vi phạm). Thí nghiệm B: hàm đích gọi hàm phụ thuộc qua bảng điều phối hoặc callback |
| Điều kiện | A: C0, C1 ở ba vị trí. B: C3call (bao đóng chỉ theo cạnh gọi, mất bằng chứng ở 40/40 mục, $a=0$); C3ref (bao đóng theo mọi tham chiếu, $a=1$); C1 giữa |
| Mô hình, máy | Qwen2.5-Coder 3B, 7B, 14B (Q4), cùng lời nhắc và cùng máy: Ollama, MacBook Pro M4 Pro 48 GB; nhiệt độ 0, hạt giống 42, cửa sổ 8 192, tối đa 1 024 token ra; cho phép `ANSWER: UNKNOWN` |
| Quy mô | 40 mục dùng chung cho ba mô hình (7B thêm 20 mục); 880 truy vấn, 0 lỗi, 2 giờ 52 phút |
| Phân tích | Ghi trước H1–H4 và quy tắc dừng (`prereg.json`, 16/11/2026); chấm lại từ phản hồi gốc bằng bộ chấm chặt (dòng `ANSWER` cuối) |

## Cấu trúc

```
S4_scale_ladder_indirect_calls/
├── build_dataset.py        sinh 400 lời nhắc, ghi SHA-256 vào data/manifest.json
├── run_pilot.py            kiểm tra máy và chạy theo lịch
├── summarize.py            tổng hợp một lần chạy
├── analysis/exploratory.py phân tích thăm dò
├── data/                   lời nhắc và manifest
├── results/full_20261116_1027/   lần chạy thật dùng trong bài báo
├── plan.json, prereg.json  kế hoạch chạy và giả thuyết ghi trước
├── docs/                   thiết kế, hướng dẫn chạy, báo cáo kết quả (md và docx)
└── tests/                  15 bài kiểm thử, có Ollama giả lập
```

## Chạy lại

```bash
python -m unittest discover -s tests -v                  # 15 bài
python build_dataset.py --verify                         # SHA-256 và chạy lại đáp án của 400 lời nhắc
python summarize.py results/full_20261116_1027
python analysis/exploratory.py results/full_20261116_1027
python run_pilot.py check && python run_pilot.py run --hours 4.5   # chạy thật, cần Ollama và ba mô hình
```

## Kết quả chính

- Cùng họ, dữ liệu và máy: 14B có độ chính xác khi có nhiễu cao hơn 7B **+42,5 đ.p.t. [30,8; 54,2]** (H2). Bản 3B ở mức sàn (0%).
- Ưu thế vị trí đầu không đổi chiều khi tăng quy mô: $E = -15{,}0$ (7B), $-27{,}5$ (14B) đ.p.t.
- Khi thiếu bằng chứng (C3call): 14B từ chối 24/40, đoán sai 12/40, không đáp án 4; 7B từ chối 5/40, đoán sai 23/40, không đáp án 12.
- Chỉ đổi thứ tự khối (C0 và C3ref) làm 22–30% mục đổi kết quả (V8).

Vị trí trong báo cáo tiểu luận: Bảng 5.12, Bảng 5.14, Bảng 5.15.

## Nguồn gốc

Kho `hieunv183534/llm4code-benmark`. Không đưa vào: thư mục `.git`.
