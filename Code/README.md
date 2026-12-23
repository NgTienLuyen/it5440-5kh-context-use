# IT5440 · Đề tài 5-KH · Mã nguồn thực nghiệm

Mã nguồn, dữ liệu, nhật ký thô và phân tích của tiểu luận
**"Đo lường việc sử dụng ngữ cảnh của mô hình ngôn ngữ lớn trên mã nguồn bằng một giao thức có kiểm soát và bằng chứng lặp lại"**
(*Measuring Context Use in Code LLMs with a Controlled Protocol and Replicated Evidence*).

Nhóm KHMT 2 · Học phần IT5440 – Nguyên lý và kỹ thuật phân tích chương trình · Học kỳ 2026.1 · Đại học Bách khoa Hà Nội.

## Bài toán trong một đoạn

Khi một mô hình ngôn ngữ lớn trả lời sai câu hỏi về mã nguồn, lỗi có thể do mã cần thiết không có trong ngữ cảnh (**khả dụng** $a$) hoặc do mã đã có mà mô hình không dùng được (**sử dụng** $u$): $\mathrm{Acc} = a\,u + (1-a)\,g$. Năm nghiên cứu và một lần chạy lặp, do các thành viên thực hiện độc lập trên các máy khác nhau, đo hai thành phần này bằng đáp án lấy từ thực thi mã, thiết kế ghép cặp theo mục và tám kiểm soát hiệu lực đo (V1–V8).

## Cấu trúc

```
Code/
├── README.md                          tệp này
├── S1_semtrace_dep/                   S1  chuỗi hàm tổng hợp, Qwen2.5-Coder-7B, LM Studio
├── P_replication_ollama/              P   lần chạy lặp độc lập của S1, Ollama
├── S2_toolz_real_code/                S2  mã thật của thư viện toolz, DeepSeek-V4-Flash, Qwen3.6-27B
├── S3_repo_context_strategies/        S3  repository 26K token, 13 chiến lược dựng ngữ cảnh, Claude Haiku/Sonnet
├── S4_scale_ladder_indirect_calls/    S4  thang quy mô Qwen2.5-Coder 3B/7B/14B và lời gọi gián tiếp
├── S5_fixed_filler_local/             S5  độn cố định, Qwen2.5-Coder-7B và qwen3.5-9B, 4K và 16K
└── analysis/                          phân tích tổng hợp: từ nhật ký thô tới bảng và hình của bài báo
```

Mỗi thư mục nghiên cứu có cùng một cách tổ chức tài liệu:

- **`STUDY.md`**: thẻ nghiên cứu theo một mẫu chung, gồm câu hỏi nghiên cứu, thiết kế, mô hình và máy, quy mô, cấu trúc thư mục, lệnh chạy lại, kết quả chính, vị trí trong báo cáo, nguồn gốc. **Đọc tệp này trước.**
- **`README.md`**: tài liệu gốc của kho, giữ nguyên.
- Mã, dữ liệu và kết quả giữ đúng bố cục của kho gốc, để các tập lệnh chạy được mà không phải sửa đường dẫn.

## Bản đồ nghiên cứu

| | Câu hỏi | Thành phần | Dữ liệu | Mô hình | Quy mô | Phân tích |
|---|---|---|---|---|---|---|
| [S1](S1_semtrace_dep/STUDY.md) | RQ3, RQ4 | $u$, $a=1$ | SemTrace-Dep tổng hợp | Qwen2.5-Coder-7B | 60 mục × 4 điều kiện | Ghi trước |
| [P](P_replication_ollama/STUDY.md) | RQ3, RQ4 | $u$ (C2, C3) | SemTrace-Dep tổng hợp | Qwen2.5-Coder-7B | 50 × 6 | Thăm dò |
| [S2](S2_toolz_real_code/STUDY.md) | RQ3, RQ4 | $u$ theo độ dài | toolz 1.0.0 | DeepSeek-V4-Flash, Qwen3.6-27B | 80 × 18 ô | Post hoc |
| [S3](S3_repo_context_strategies/STUDY.md) | RQ2, RQ4 | $a$, $u$, $g$ | repository `frostline` | Claude Haiku 5.5, Sonnet 5.5 | 64 × 33 × 2 | Ghi trước |
| [S4](S4_scale_ladder_indirect_calls/STUDY.md) | RQ3, RQ4, RQ5 | $u$ theo quy mô; $a$, $g$ | SemTrace-Dep + gọi gián tiếp | Qwen2.5-Coder 3B/7B/14B | 880 truy vấn | Ghi trước |
| [S5](S5_fixed_filler_local/STUDY.md) | RQ3, RQ4 | $u$ theo họ mô hình | SemTrace-Dep v5 | Qwen2.5-Coder-7B, qwen3.5-9B | 50 × 6 × 2 × 2 | Thăm dò |

RQ1: hiệu lực đo (tám kiểm soát V1–V8, dùng dữ liệu của mọi nghiên cứu) · RQ2: chiến lược chọn ngữ cảnh và khả dụng · RQ3: hồ sơ vị trí · RQ4: nhiễu, độ dài, quy mô; thu gọn và sắp xếp lại · RQ5: từ chối hay đoán sai khi thiếu bằng chứng.

## Bắt đầu nhanh

Mọi bộ chạy chỉ cần Python ≥ 3.9 và thư viện chuẩn. numpy, scipy, matplotlib chỉ cần cho một số bước phân tích và vẽ hình. Trên Windows nên đặt `PYTHONUTF8=1`.

```bash
# 1. Tái lập toàn bộ số liệu, bảng và hình của bài báo từ nhật ký thô (không gọi mô hình)
python analysis/run_all.py

# 2. Kiểm thử các bộ chạy (91 bài)
cd S1_semtrace_dep && python -m unittest discover -s tests -t . && cd ..                  # 50
cd S3_repo_context_strategies && python -m unittest discover -s tests && cd ..            # 26
cd S4_scale_ladder_indirect_calls && python -m unittest discover -s tests && cd ..        # 15
```

Chạy lại thực nghiệm có gọi mô hình: xem mục "Chạy lại" trong `STUDY.md` của từng nghiên cứu. Mô hình cục bộ chạy qua Ollama hoặc LM Studio. Mô hình qua API đọc khóa từ biến môi trường (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `LLM_BASE_URL`/`LLM_API_KEY`) hoặc tệp `.env`. **Kho không chứa khóa API nào.**

## Kiểm tra đã thực hiện (28/11/2026)

- `analysis/run_all.py` chạy đủ 16 bước (từ 23/12/2026 là 18 bước, xem `REPRODUCE.md`). 11 tệp kết quả JSON trùng hoàn toàn với số liệu đã dùng trong bài báo; các bảng LaTeX trùng nội dung.
- Kiểm thử: S1 50/50, S3 26/26, S4 15/15 bài qua.
- Phân tích lại ngoại tuyến của S2 (`reanalysis_offline/offline/run_all.py`), `analysis/analyze.py` của S5 và `summarize.py` của S4 chạy được tại vị trí mới; kết quả trùng bản gốc, chỉ khác chữ số thập phân cuối và dấu thời gian.
- Quét khóa API, token, khóa riêng: không có.

## Nguồn gốc và những gì không đưa vào

| Thư mục | Kho gốc | Đã loại bỏ |
|---|---|---|
| S1 | Project_IT5440 (kho của nhóm) | bài báo, `data/test/` 83 MB (sinh lại tất định), thư mục tạm của kiểm thử |
| P | pilot_bundle_20261111 | `REPORT.docx` (trùng `REPORT.md`, `REPORT.pdf`) |
| S2 | `ngocvinhvu/Principles-of-Program-Analysis` (commit `cf1f333`) | `.claude/`, `cards/`, `papers/`, `researchwrite/`, `reference-materials/` (tài liệu tham khảo, thuộc thư mục Reference của nhóm) |
| S3 | `tuannt2906/code-context-benchmark` (commit `cc3e4e6`, MIT) | `results/*.log`, `results/combined_*/results.jsonl` (theo `.gitignore` gốc), `.github/` |
| S4 | `hieunv183534/llm4code-benmark` | `.git` |
| S5 | `infinityrbx/it5440-5kh-local-runs` | `.git`, `queue*/` |

Các thay đổi so với kho gốc: thêm `STUDY.md`; S2 chuyển `run_main_v2.sh`, `run_reps23.sh` vào `scripts/` và thay đường dẫn tuyệt đối trên máy cá nhân bằng đường dẫn tương đối; các tập lệnh trong `analysis/` được nối lại với cấu trúc này (trước đây trỏ tới đường dẫn của môi trường dựng).

Bài báo, báo cáo tiểu luận và slide nằm ở các thư mục `Paper_publish/`, `Report/` và `Slide/` của kho.
