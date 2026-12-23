# S5 · Lặp cục bộ với độn cố định và họ mô hình mới

| Mục | Nội dung |
|---|---|
| Câu hỏi nghiên cứu | RQ3 (vị trí theo họ mô hình và độ dài), RQ4 (độ dài; thu gọn C3, sắp xếp lại C2) |
| Thành phần đo | Sử dụng $u$ theo vị trí, độ dài, họ mô hình; $a = 1$ |
| Dữ liệu | Bộ sinh SemTrace-Dep phiên bản 5 (k=5, độ sâu 2, đáp án danh sách 4 giá trị). Bể độn dựng một lần cho mỗi mục và dùng lại ở mọi vị trí (`filler_hash` giống nhau ở 50/50 mục) |
| Điều kiện | C0, C1 ở ba vị trí, C2, C3; độ dài 4K (lời nhắc thật 4,0–4,6K token) và 16K (15,7–17,4K); cửa sổ đặt theo độ dài nên không lời nhắc nào bị cắt |
| Mô hình, máy | Qwen2.5-Coder-7B và qwen3.5-9B (Q4, tắt chế độ suy nghĩ qua API gốc), Ollama, MacBook Pro M2 Pro 16 GB; nhiệt độ 0; suy luận từng bước; tối đa 2 048 token ra |
| Quy mô | 50 mục (hạt giống 2: 20 mục, hạt giống 3: 30 mục) × 6 điều kiện × 2 độ dài × 2 mô hình |
| Phân tích | Thăm dò. Các lần chạy phụ trên D1 SemTrace và toolz 4K gần mức sàn, chỉ dùng mô tả |

## Cấu trúc

```
S5_fixed_filler_local/
├── pilot/pilot.py, pilot/results/   bộ chạy D2 và kết quả: q25c_* (Qwen2.5-Coder-7B), q35_* (qwen3.5-9B), {4k,16k}_seed{2,3}
├── d1/experiments/                  chạy D1 SemTrace (bản sao bộ chạy của kho gốc, README.upstream.md)
├── toolz/experiments/               chạy toolz 4K (bản sao bộ chạy của S2)
├── run_queue*.sh                    các hàng đợi chạy qua đêm, đúng như đã chạy
├── logs/                            nhật ký thời gian của hàng đợi
├── analysis/                        analyze.py (tính lại mọi bảng), figures.py, summary.json, SUMMARY.md
└── README.md, REPORT.md, REPORT.pdf hướng dẫn và báo cáo gốc
```

## Chạy lại

```bash
python analysis/analyze.py              # tính lại mọi bảng từ pilot/results
cd pilot && python pilot.py --model qwen3.5:9b --k 5 --depth 2 --tokens 16000 --n 20 --cot --max-out 2048 --seed 2
bash run_queue3.sh                      # một hàng đợi đầy đủ, cần Ollama (chạy từ thư mục S5)
```

## Kết quả chính

- qwen3.5-9B: 4K đạt 96/92/92% (đầu/giữa/cuối, không có hiệu ứng vị trí); 16K đạt 98/78/98%, dạng chữ U ($D = +20$ đ.p.t., 10:0 với mỗi đầu, $p = 0{,}002$). Dồn khối cần thiết ra cuối (C2) khôi phục từ 78% lên 98% ở 16K.
- Qwen2.5-Coder-7B: 4K đạt 28/6/6%, $E = -22$ đ.p.t.; 16K gần mức sàn.
- Hồ sơ vị trí khác nhau giữa hai mô hình trong cùng giao thức; qwen3.5-9B gần trần (C0 100%), nên chưa kết luận được đây là đặc tính của họ mô hình.

Vị trí trong báo cáo tiểu luận: Bảng 5.13, Bảng 5.14, Hình 5.2.

## Nguồn gốc

Kho `infinityrbx/it5440-5kh-local-runs`. Không đưa vào: `.git`, thư mục trạng thái hàng đợi `queue*/` (theo `.gitignore` của kho gốc).
