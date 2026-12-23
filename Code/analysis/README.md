# analysis · Phân tích tổng hợp giữa các nghiên cứu

Chuỗi phân tích đi từ nhật ký thô trong các thư mục `S1_…` đến `S5_…` tới bảng và hình của bài báo. Chỉ đọc dữ liệu bên trong `Code/`.

```bash
python analysis/run_all.py                    # 18 bước, khoảng 1 phút
python analysis/run_all.py --skip-optional    # bỏ các bước cần numpy, scipy, matplotlib
```

`run_all.py` chạy từng bước trong thư mục của bước đó, đặt `PYTHONUTF8=1` và thêm `S3_repo_context_strategies` vào `PYTHONPATH` (phần S3 dùng lại hàm thống kê của `ccbench`).

| Thư mục | Tập lệnh | Đầu vào | Đầu ra |
|---|---|---|---|
| `01_reproduce_S1_numbers/` | `tai_lap_so_lieu.py` | nhật ký S1, P | `ket_qua_tai_lap.json`: số liệu chính của S1 và P |
| `02_S1_statistics/` | `rescore_all.py` | `S1_semtrace_dep/logs/dev/*` | `rescored/*.jsonl`: chấm lại bằng bộ phân tích đã sửa (V2) |
| | `stats_rescored.py` | `rescored/` | `stats_rescored.json`: độ chính xác, McNemar, Holm, tỷ lệ giữ lại |
| | `analysis2.py`, `mech.py`, `figures2.py` | `rescored/`, `S1_semtrace_dep/data/dev` | `analysis2.json` (Cochran Q, MDE, đo lại), `mech_steps.json` (bước suy luận hỏng đầu tiên), `figures/` |
| `03_cross_study/` | `s3_rescore.py`, `s3_analysis.py`, `extra.py` | `S3_repo_context_strategies/results` | `s3.json`, `s3_dec.json` (phân rã $a$, $u$, $g$), `extra.json` |
| | `s3_dec_v2.py` (bổ sung 07/12/2026) | `s3_*.jsonl`, `S3_repo_context_strategies/data/items.v1.jsonl` | `s3_dec_v2.json`, `tab_s3d_v2.tex`, `tab_s3u_level.tex`: $u$, $g$ theo mức L1–L5, trên tập câu chung đủ bằng chứng ở cả BM25 và DGC, và $a$ theo gold từ vết thực thi |
| | `s3_sufficiency.py` (bổ sung 23/12/2026) | `s3_*.jsonl`, `S3_repo_context_strategies/data/items.v1.jsonl` | `s3_sufficiency.json`, `tab_s3_l4.tex`, `tab_s3_cross.tex`, `tab_s3_dacc.tex`, `tab_s3_cover.tex` (và bản `_vi`): gold viết tay có đủ không (12 câu L4 ở bốn điều kiện, bảng chéo với gold theo vết), tách hiệu số độ chính xác thành phần do $a$, $u$, $g$, độ chính xác theo tỷ lệ gold có mặt |
| | `cross_analysis.py` | S1, S2, S3 | `cross.json`: tỷ lệ giữ lại và chỉ số vị trí $E$, $D$ |
| | `pilot/regen.py`, `pilot_analysis.py` | `P_replication_ollama/results` | `pilot/regen.json` (kiểm tra V1), `pilot.json` |
| | `gen_tables.py`, `figs.py` | các tệp JSON trên | `tab_*.tex`, `figures/` (bản tiếng Việt) |
| `04_meta_analysis_S4_S5/` | `synth_v2.py` | S1, P, S4, S5, `03_cross_study/s3.json` | `v2.json`: phân tích gộp DerSimonian–Laird năm lần chạy (kể cả phân tích độ nhạy của $D$: bỏ P, bỏ từng lần chạy), S4, S5; `output/tab_s4*.tex`, `tab_s5.tex`, `tab_meta.tex`, `output/figures/f_meta.pdf` |
| `05_figures_en/` | `make_figs_en.py` | JSON của 02–04 | `output/`: năm hình tiếng Anh của bài báo cuối |

## Kiểm tra tái lập

Ngày 28/11/2026, chạy `run_all.py` trong cấu trúc này cho 11 tệp JSON **trùng hoàn toàn** với số liệu đã dùng trong bài báo (`ket_qua_tai_lap`, `stats_rescored`, `analysis2`, `mech_steps`, `AD_rescored`, `cross`, `extra`, `pilot`, `s3`, `s3_dec`, `v2`), và các bảng `tab_s4`, `tab_s4b`, `tab_s5`, `tab_meta`, `tab_s3d`, `tab_p`, `tab_pc`, `tab_rep` trùng nội dung với bảng trong bài.

`02_S1_statistics/AD_rescored.json` là kết quả lưu sẵn, không có tập lệnh sinh trong bộ này.

Các tệp trung gian lớn (`02_S1_statistics/rescored/`, `03_cross_study/s3_*.jsonl`) sinh lại bằng `run_all.py` nên không đưa lên kho.

Bổ sung 07/12/2026 (sau nhận xét của giảng viên): thêm `s3_dec_v2.py` và phân tích độ nhạy của $D$ trong `synth_v2.py`. Các tệp kết quả cũ không đổi; `v2.json` có thêm hai khóa `D_without_P` và `D_leave_one_out`.
