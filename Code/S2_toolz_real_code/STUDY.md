# S2 · Mã thật của thư viện toolz

| Mục | Nội dung |
|---|---|
| Câu hỏi nghiên cứu | RQ3 (vị trí, độ dài), RQ4 (tỷ lệ giữ lại trên mã thật), RQ1 (V1, V3) |
| Thành phần đo | Sử dụng $u$ theo vị trí và độ dài; $a = 1$ |
| Dữ liệu | Ví dụ docstring của toolz 1.0.0 và chuỗi hợp thành hàm thật. Mỗi mục được kiểm tra thực thi, đột biến hằng số, lát cắt ngược tĩnh và vết gọi hàm động để xác định đoạn mã cần thiết. Hàm, lớp đổi tên thành `fn_NNN`, `Cls_NNN` (V3). 304 mục sạch; thực nghiệm dùng 80 mục (40 với k=1, 40 với k=3) |
| Điều kiện | Oracle; đoạn cần thiết ở đầu / giữa / cuối khối độn (k=3: liền nhau hoặc rải rác); độ dài 4K, 16K, 32K. Độn lấy từ đơn vị khác của toolz rồi thư viện chuẩn, giống hệt ở mọi vị trí (`filler_hash`, 0 vi phạm) |
| Mô hình | DeepSeek-V4-Flash, Qwen3.6-27B qua API tương thích OpenAI; nhiệt độ 0; tắt suy luận |
| Quy mô | 80 mục × 18 ô |
| Phân tích | Gộp các ô: post hoc |

## Cấu trúc

```
S2_toolz_real_code/
├── experiments/
│   ├── build_items.py, rename.py, nocontext_filter.py   dựng mục, đổi tên, lọc mục đoán được khi không có mã
│   ├── build_contexts.py, run_eval.py                    dựng ngữ cảnh, chạy đánh giá
│   ├── summarize.py, summarize_compare.py, compare_pilot.py
│   ├── data/                 các bộ mục; bộ dùng cho kết quả chính: toolz_final_clean_*
│   ├── results/              bản ghi JSONL; kết quả chính: main_ds_*.jsonl, main_qw_*.jsonl
│   └── README.md             pipeline chi tiết
├── scripts/                  run_main_v2.sh (lần chạy chính), run_reps23.sh (lặp lần 2–3)
├── reanalysis_offline/       phân tích lại không cần mô hình: gộp, bootstrap, TOST, độ mạnh thống kê
└── library/novelty-audit.md  thiết kế nghiên cứu (README của experiments/ dẫn tới tệp này)
```

## Chạy lại

```bash
pip install toolz==1.0.0                          # chỉ cần khi dựng lại dữ liệu
export LLM_BASE_URL=... LLM_API_KEY=...           # endpoint tương thích OpenAI
bash scripts/run_main_v2.sh                       # lần chạy chính (DeepSeek-V4-Flash, Qwen3.6-27B)
python experiments/summarize.py experiments/results/main_ds_16k.jsonl
python reanalysis_offline/offline/run_all.py --skip-build   # ~40 s, không cần mô hình
```

Lưu ý: các tập lệnh gốc gọi `.venv/bin/python`; thay bằng `python` nếu không dùng môi trường ảo.

## Kết quả chính

- Oracle: 93,8% (DeepSeek-V4-Flash) và 85,0% (Qwen3.6-27B).
- Không có mức giữa thấp kiểu chữ U đến 32K; ưu thế nhẹ ở vị trí cuối. Gộp 80 mục: $E = +6{,}0$ [1,3; 10,8], $D = 0{,}3$ [−3,0; 3,5] đ.p.t.
- Tỷ lệ giữ lại so với oracle 81–92% đến 32K.

Vị trí trong báo cáo tiểu luận: Bảng 5.14 (dòng S2), Hình 5.2, Hình 5.3.

## Nguồn gốc

Kho `ngocvinhvu/Principles-of-Program-Analysis` (commit `cf1f333`), chỉ lấy phần thực nghiệm. Không đưa vào: `.claude/` (cấu hình công cụ AI), `cards/`, `papers/`, `researchwrite/`, `reference-materials/` (tài liệu tham khảo, thuộc thư mục Reference của nhóm). `reanalysis_offline/` là thư mục `reference-materials/hieu` của cùng kho ở bản 12/11/2026; tập lệnh tự tìm gốc kho bằng cách đi ngược lên tới thư mục chứa `experiments/build_contexts.py`, nên chạy được ở vị trí mới. Chạy lại cho kết quả trùng bản gốc, chỉ khác thứ tự các mục bằng điểm nhau trong danh sách "top" của mục A6.
