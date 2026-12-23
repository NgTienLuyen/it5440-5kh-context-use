# S3 · Repository 26K token và chiến lược dựng ngữ cảnh

| Mục | Nội dung |
|---|---|
| Câu hỏi nghiên cứu | RQ2 (chiến lược chọn ngữ cảnh, khả dụng), RQ4 (độ dài: cả repository), RQ1 (V4, V5) |
| Thành phần đo | Khả dụng $a$ và sử dụng $u$ theo chiến lược và ngân sách token |
| Dữ liệu | Repository `fixture_repo/frostline` viết tay: 74 tệp, 278 đơn vị, ≈26,3K token (registry, plugin ghi đè, event bus, kế thừa ba tầng, hàm gây nhầm). 64 câu hỏi, 5 mức (L1 một tệp → L5 phân tích tác động). Đáp án tính bằng thực thi, vết gọi động (`sys.setprofile`) và đột biến trong bộ nhớ |
| Điều kiện | 13 chiến lược và ablation ở 2K–16K: E1 không ngữ cảnh; E0 oracle gold; E0′ oracle theo vết; E2 cả repository (cắt / không cắt); E3 tệp cố định; E4 BM25; E4b BM25 + đồ thị tên; E5 DGC (dựng theo đồ thị phụ thuộc); A1–A5 bỏ từng thành phần của DGC |
| Mô hình | Claude Haiku 5.5, Claude Sonnet 5.5 qua Claude Code CLI, tắt công cụ |
| Quy mô | 64 câu × 33 ô × 2 mô hình; 2 112 lời gọi chính mỗi mô hình, cộng oracle theo vết và một lần lặp |
| Phân tích | Ghi trước sáu giả thuyết H1a–H3b (`configs/prereg.json`, 13/11/2026); họ so sánh chọn lọc–cắt hiệu chỉnh Holm |

## Cấu trúc

```
S3_repo_context_strategies/
├── ccbench/            mã nguồn: repo/ (chỉ mục AST, đồ thị), context/ (BM25, đóng gói, chiến lược E0–E5, A1–A5),
│                       dataset/ (64 câu hỏi), oracle/ (thực thi, vết, đột biến), providers/, eval/, analysis/, report/
├── fixture_repo/frostline/   repository được hỏi
├── configs/            cấu hình từng lần chạy và giả thuyết ghi trước
├── data/               items.v1.jsonl, manifest, thống kê ngữ cảnh
├── results/            main_haiku-*, main_sonnet-*, oracle_trace_*, repeat_haiku-*, combined_v1-* (chỉ báo cáo)
├── docs/               thiết kế, đặc tả benchmark, danh mục dữ liệu, báo cáo kết quả
└── tests/              26 bài kiểm thử
```

## Chạy lại

```bash
python -m unittest discover -s tests            # 26 bài
python -m ccbench build-dataset --check         # dựng lại đáp án bằng thực thi, so SHA
python -m ccbench context-stats                 # độ bao phủ bằng chứng theo chiến lược × ngân sách (không gọi mô hình)
python -m ccbench run configs/demo_mock.json    # chạy thử đầu-cuối bằng mô hình giả lập
python -m ccbench run configs/main_haiku.json   # lần chạy thật, cần Claude Code CLI
python -m ccbench combine results/combined_v1-20261113 results/main_haiku-20261113-184053 results/main_sonnet-20261113-184443
                                                # tạo lại results.jsonl gộp (đã bỏ vì trùng)
```

Khóa API (nếu dùng nhà cung cấp khác) đặt trong `.env` theo mẫu `.env.example`; `.env` không được đưa lên kho.

## Kết quả chính

- Ở cùng ngân sách, chọn lọc có xếp hạng vượt cắt đầu ngữ cảnh 33–50 đ.p.t. (ghi trước, Holm $p<10^{-4}$).
- DGC tăng độ bao phủ bằng chứng so với BM25 nhưng không tăng độ chính xác; ablation cho thấy xếp hạng là thành phần quyết định.
- Trên tập câu mà cả BM25 và DGC đều đủ gold ở cùng ngân sách, $u$ = 94–100% (Haiku) và 92–100% (Sonnet). DGC có $a$ cao hơn, BM25 có $g$ cao hơn: từ BM25 sang DGC, $a$ đóng góp +9,5 / +7,6 điểm, $g$ đóng góp −8,3 / −10,9 điểm (Haiku / Sonnet).
- Gold viết tay chưa đủ ở câu L4 (luồng dữ liệu nhiều tầng): chỉ nhận gold viết tay, hai mô hình đúng 4/12 và 5/12; thêm mã được thực thi thì đúng 12/12. Vì vậy $a$ ở L4 bị ước lượng quá cao và $u$ = 33% của DGC ở đó phản ánh thiếu bằng chứng (`../analysis/03_cross_study/s3_sufficiency.py`). `docs/pilot_experiment_report.md` mục 4.2 đã ghi nhận gold viết tay cần nhưng chưa đủ ở L4.
- Tương quan bao phủ–độ chính xác $r = 0{,}98$ / $0{,}96$ trên 16 ô mỗi mô hình.

Vị trí trong báo cáo tiểu luận: Bảng 5.4 đến Bảng 5.10, Hình 5.1, Hình 5.3.

## Nguồn gốc

Kho `tuannt2906/code-context-benchmark` (commit `cc3e4e6`), giấy phép MIT (`LICENSE`). Theo `.gitignore` của kho gốc, không đưa vào: `results/*.log` (chứa đường dẫn máy cục bộ), `results/combined_*/results.jsonl` (trùng bản ghi từng lần chạy), thư mục CI `.github/`.
