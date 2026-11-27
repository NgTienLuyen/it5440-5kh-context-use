# llm4code-benmark: Pilot M4, thang quy mô có kiểm soát và gọi gián tiếp

![python](https://img.shields.io/badge/python-3.8%2B-blue) ![deps](https://img.shields.io/badge/dependencies-stdlib%20only-brightgreen) ![runtime](https://img.shields.io/badge/runtime-Ollama-black)

> **English summary.** A controlled pilot on how much code an LLM can still *use* when the evidence it needs is buried in distractor code. Synthetic SemTrace-Dep items (answers obtained by executing the code) are put to **Qwen2.5-Coder 3B / 7B / 14B** under identical data, prompts, filler and hardware, so that only parameter count changes (Exp A: scale × position). Exp B adds **indirect calls** (dispatch tables, callbacks): a call-edge-only static closure drops evidence on 40/40 items, a reference-aware closure keeps it, separating evidence availability *a* from utilisation *u* in Acc = a·u + (1 − a)·g. Real run on a MacBook Pro M4 Pro (48 GB) with Ollama, 880 queries, included in `results/`.
>
> Key findings (n = 40, one synthetic dataset): going from 7B to 14B raises accuracy under noise by **+42.5 pp [30.8, 54.2]** (pre-registered H2); the needed code at the **start** beats the middle for both 7B and 14B, and the end never beats the start, so the position direction does not flip with scale; switching only the static-analysis closure moves 14B from 0% to 57.5% (H4); with evidence missing, 14B abstains on 60% of items, 7B on 12.5%. 3B fails the task outright (0%), a calibration failure rather than scale evidence.

Nghiên cứu thứ năm của nhóm tiểu luận 5, Chương 13 (*LLM cho hiểu mã nguồn và phân tích chương trình*), chạy song song với S1, P, S2 và S3 của các thành viên khác; phần so sánh với các nghiên cứu đó nằm ở mục 5 của [docs/results_report.md](docs/results_report.md). Chỉ dùng **thư viện chuẩn Python** và **Ollama**: không pip, không API key, không GPU NVIDIA.

Tài liệu: [`docs/research_design.md`](docs/research_design.md) (thiết kế, giả thuyết, lịch chạy) · [`docs/run_guide.md`](docs/run_guide.md) (chạy trên Mac) · [`docs/results_report.md`](docs/results_report.md) (kết quả và đánh giá) · [`docs/Bao_cao_Pilot_M4.docx`](docs/Bao_cao_Pilot_M4.docx) (báo cáo bản Word, có biểu đồ).

## Kết quả chính (`results/full_20261116_1027`)

| Model | C0 (không nhiễu) | Mã ở đầu | Mã ở giữa | Mã ở cuối | TB có nhiễu |
|---|---|---|---|---|---|
| qwen2.5-coder:3b | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 |
| qwen2.5-coder:7b | 35,0 | 22,5 | 0,0 | 7,5 | 10,0 |
| qwen2.5-coder:14b | 70,0 | 70,0 | 45,0 | 42,5 | 52,5 |

Độ chính xác (%), Exp A, 40 mục chung, ~3.700 token nhiễu.

| Giả thuyết (ghi trước) | Kết quả | Kết luận |
|---|---|---|
| H1 nhiễu làm giảm độ chính xác | 7B −26,7 đ.p.t.; 14B −17,5 đ.p.t. | Ủng hộ |
| H2 giữ lại tăng theo quy mô (14B − 7B) | +42,5 đ.p.t. [30,8; 54,2] | Ủng hộ mạnh |
| H3 vị trí (Holm) | Đầu > giữa ở 7B (p < 0,001) và 14B (p Holm 0,043); cuối ≈ giữa | Ủng hộ phần đầu > giữa |
| H4 bao đóng theo tham chiếu > theo cạnh gọi | 7B 10/0 mục; 14B 23/0 mục (0% → 57,5%) | Ủng hộ |

Chi tiết, đối chiếu với S1/P/S2/S3 và hạn chế: [`docs/results_report.md`](docs/results_report.md). Báo cáo tự động: [`results/full_20261116_1027/report.md`](results/full_20261116_1027/report.md); phân tích thăm dò: [`exploratory.md`](results/full_20261116_1027/exploratory.md).

## Cấu trúc

```
llm4code-benmark/
├── build_dataset.py     sinh dữ liệu A/B, bao đóng tĩnh (ast), kiểm chứng (--verify)
├── run_pilot.py         check / run / resume với Ollama (theo mục, trần thời gian, resume)
├── summarize.py         report.md, summary.json, cells.csv + zip để gửi
├── plan.json            các pha chạy theo thứ tự ưu tiên
├── prereg.json          giả thuyết H1–H4 ghi trước
├── data/                items.jsonl, prompts.jsonl (400 prompt dựng sẵn), manifest.json (SHA-256)
├── analysis/            exploratory.py (phân tích sau khi xem dữ liệu)
├── results/             mỗi lần chạy một thư mục: phản hồi gốc, log, cấu hình máy, báo cáo
├── tests/               unit + end-to-end với Ollama giả lập
└── docs/                thiết kế, hướng dẫn chạy, báo cáo kết quả (kèm so sánh với S1/P/S2/S3)
```

## Kiểm tra nhanh (không cần model)

```bash
python3 -m unittest discover -s tests -v       # 15 test, có chạy end-to-end với Ollama giả lập
python3 build_dataset.py --verify              # SHA-256 + chạy lại đáp án của 400 prompt
python3 summarize.py results/full_20261116_1027
python3 analysis/exploratory.py results/full_20261116_1027
```

## Chạy lại với Ollama

```bash
ollama pull qwen2.5-coder:7b && ollama pull qwen2.5-coder:14b && ollama pull qwen2.5-coder:3b
python3 run_pilot.py check                                   # máy, model, dữ liệu, tốc độ, lịch dự kiến
caffeinate -dims python3 run_pilot.py run --hours 4.5        # kết quả vào outputs/<run>/
python3 summarize.py outputs/<run>
```

Mỗi truy vấn được ghi ngay vào `results.jsonl`; dừng giữa chừng thì chạy tiếp bằng `run --resume outputs/<run>`. Thêm model: thêm một pha vào `plan.json` (với model có thinking, đặt `"think": false`). Chi tiết: [`docs/run_guide.md`](docs/run_guide.md).

## Dữ liệu kết quả được công bố

`results/full_20261116_1027/` chứa toàn bộ phản hồi gốc của 880 truy vấn, log chạy, cấu hình máy (không có số serial, tên máy hay tên người dùng) và báo cáo. Mọi con số trong báo cáo được chấm lại từ phản hồi gốc bằng bộ chấm `s1-strict-ANSWER-line`. Thư mục `outputs/` (lần chạy cục bộ) và file zip không đưa vào git.
