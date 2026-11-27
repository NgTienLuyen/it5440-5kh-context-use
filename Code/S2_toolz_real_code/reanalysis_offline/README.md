# reference-materials/hieu: đánh giá tổng hợp và đánh giá bổ sung không cần LLM

Thư mục này chứa toàn bộ phần việc mới của Hiếu. Nó **không sửa file nào** ở chỗ khác trong repo: chỉ **đọc** code, dữ liệu và kết quả trong `experiments/`, và ghi mọi output vào chính thư mục này.

| Đường dẫn | Nội dung |
|---|---|
| `danh-gia-tong-hop-12-11-2026.md` | Đánh giá tổng hợp kết quả pilot: kết quả hiện có → lý do chỉ số chưa tốt → hướng đi |
| `offline/` | Script Python (chỉ dùng stdlib): `common`, `reanalyze`, `power_sim`, `bundle`, `run_bundle`, `run_all` |
| `results/` | `reanalysis.json`, `power.json` |
| `bundles/` | Bundle prompt đóng băng: `ablation_k1_16k`, `semtrace_16k32k`. Thư mục con `mock/` tạo lại được và đã gitignore |

Script tự tìm thư mục gốc của repo bằng cách đi ngược lên cho tới thư mục chứa `experiments/build_contexts.py`, nên có thể chạy từ bất kỳ đâu.

Mọi script ở đây chỉ dùng thư viện chuẩn của Python (≥ 3.10). Không cần GPU, không cần model, không cần API key.
- Windows: `py -3 …`
- Mac/Linux: `python3 …` hoặc `.venv/bin/python …`

Chỉ có **một bước cần model**: `run_bundle.py` khi chạy **không có** `--dry-run`. Bước này giao cho máy nào có `LLM_BASE_URL`/`LLM_API_KEY`.

## Chạy toàn bộ phần offline

```bash
py -3 reference-materials/hieu/offline/run_all.py
```

Lệnh này mất khoảng 1–2 phút. Thêm `--skip-build` để giữ bundle đã dựng.

| Bước | Script | Đầu ra |
|---|---|---|
| 1 | `reanalyze.py`: tái phân tích kết quả đã có (gộp dữ liệu, bootstrap theo item, TOST, taxonomy lỗi, so sánh harness cũ/mới) | `reference-materials/hieu/results/reanalysis.json` |
| 2 | `power_sim.py`: power/MDE cho thiết kế hiện tại và các thiết kế mới | `reference-materials/hieu/results/power.json` |
| 3 | `bundle.py build`: dựng sẵn mọi prompt (đóng băng) và tự kiểm tra | `reference-materials/hieu/bundles/<tên>/{jobs.jsonl, units_snapshot.json, manifest.json}` |
| 4 | `run_bundle.py --dry-run`: dựng lại từng prompt và đối chiếu sha1, không gọi mạng | thông báo trên màn hình |
| 5 | `bundle.py mock` + `analyze`: chạy mock model có hiệu ứng biết trước để kiểm tra pipeline | `reference-materials/hieu/bundles/<tên>/mock/` |

## Hai bundle đã dựng

| Bundle | Nội dung | Số lời gọi | Token đầu vào (ước tính) |
|---|---|---|---|
| `ablation_k1_16k` | 176 item k1 × start/middle/end × 5 điều kiện filler, 16k | 2.559 | ~40,8M |
| `semtrace_16k32k` | 60 item SemTrace (2 và 4 chữ số) × {mixed, libblock} × 16k/32k, cộng oracle | 780 | ~17,3M |

Để so sánh: một lượt `main16k` cũ có 1.552 lời gọi và chạy khoảng 16 phút với 4 worker.

Các điều kiện của bundle ablation:
- `mixed`: harness hiện tại. Bản dựng tự kiểm tra rằng prompt **trùng từng byte** với `ContextBuilder`.
- `libblock`: giống harness cũ. Toàn bộ 104 hàm toolz xếp thành một khối ở đầu, sau đó là stdlib.
- `nosib`: như `mixed`, nhưng loại bỏ "hàm anh em" của needle.
- `sib_before`: như `nosib`, nhưng đặt khối anh em ngay **trước** needle.
- `sib_after`: như `nosib`, nhưng đặt khối anh em ngay **sau** needle.

Ba điều kiện `nosib`, `sib_before`, `sib_after` dùng **cùng một filler** (cặp tối thiểu, minimal pairs).

"Hàm anh em" được chọn bằng phân tích tĩnh: độ tương tự chuỗi token đã chuẩn hóa, ưu tiên cùng chữ ký hàm, ngưỡng ≥ 0,5, lấy 3 hàm đứng đầu. Ví dụ: `tail → nth, take, drop`.

## Bước cần máy có API

Đưa bundle sang máy có API bằng `git pull` hoặc file zip của `reference-materials/hieu/bundles/<tên>`. Sau đó chạy:

```bash
.venv/bin/python reference-materials/hieu/offline/run_bundle.py --bundle reference-materials/hieu/bundles/ablation_k1_16k --model DeepSeek-V4-Flash --workers 4
```

```bash
.venv/bin/python reference-materials/hieu/offline/run_bundle.py --bundle reference-materials/hieu/bundles/semtrace_16k32k --model DeepSeek-V4-Flash --workers 4
```

- Chạy lại đúng lệnh đó sẽ bỏ qua job đã xong và chỉ chạy lại job lỗi.
- Có thể chia việc cho nhiều người hoặc nhiều key bằng `--shard 1/3`, `--shard 2/3`, `--shard 3/3`.
- Prompt được dựng lại từ snapshot và kiểm tra sha1 trước khi gọi. Vì vậy stdlib của máy kia **không** ảnh hưởng tới prompt.
- Gửi lại file `reference-materials/hieu/bundles/<tên>/results_<model>*.jsonl`.

### Thêm filler seed (nên làm nếu muốn kết luận "không có hiệu ứng")

Theo `power.json` (S2, S4), với 176 item:

| Cấu hình | P(TOST ±5pp đạt) khi không có hiệu ứng | Power khi β = 0,5 logit |
|---|---|---|
| 1 seed | 0,08 | 0,30 |
| 3 filler seed | 0,81 | 0,66 |
| 3 lần chạy lại cùng prompt | không cải thiện | 0,26 |

Vì vậy, muốn tăng độ tin cậy thì dựng thêm seed, đừng chạy lại cùng prompt:

```bash
py -3 reference-materials/hieu/offline/bundle.py build --plan ablation --filler-seed 1 --out reference-materials/hieu/bundles/ablation_k1_16k_s1
```

```bash
py -3 reference-materials/hieu/offline/bundle.py build --plan ablation --filler-seed 2 --out reference-materials/hieu/bundles/ablation_k1_16k_s2
```

Chạy mỗi bundle bằng `run_bundle.py` như trên. Sau đó phân tích gộp: điểm của từng item được lấy trung bình qua các seed.

```bash
py -3 reference-materials/hieu/offline/bundle.py analyze --bundle reference-materials/hieu/bundles/ablation_k1_16k reference-materials/hieu/bundles/ablation_k1_16k_s1 reference-materials/hieu/bundles/ablation_k1_16k_s2 --results reference-materials/hieu/bundles/ablation_k1_16k/results_DeepSeek-V4-Flash.jsonl reference-materials/hieu/bundles/ablation_k1_16k_s1/results_DeepSeek-V4-Flash.jsonl reference-materials/hieu/bundles/ablation_k1_16k_s2/results_DeepSeek-V4-Flash.jsonl
```

## Phân tích kết quả thật (trên máy này)

```bash
py -3 reference-materials/hieu/offline/bundle.py analyze --bundle reference-materials/hieu/bundles/ablation_k1_16k --results reference-materials/hieu/bundles/ablation_k1_16k/results_DeepSeek-V4-Flash.jsonl
```

**Phép so sánh chính, nên khai báo trước:**
1. `D(libblock) − D(mixed)` trên nhóm slice family (take/drop/tail).
2. `sib_before − nosib` trên nhóm slice family.
3. `sib_before − sib_after`.

Các phép so sánh khác chỉ mang tính thăm dò. Script in ra nhiều phép so sánh, nên kết quả p < 0,05 lẻ tẻ có thể là dương tính giả.

| Kết quả | Cách đọc |
|---|---|
| `libblock` có D > 0, `sib_before` < `nosib`, `sib_after` ≈ `nosib` | Con −12pp cũ do **hàm anh em đứng trước needle** gây nhiễu, không phải do lỗi RNG. Bài báo kể câu chuyện "interference" |
| `libblock` có D ≈ 0, `sib_*` ≈ `nosib` (TOST đạt) | Thành phần filler không giải thích được con −12pp. Giả thuyết artefact còn đứng, nhưng cơ chế chưa rõ |
| D > 0 ở mọi điều kiện, kể cả `mixed` | Có hiệu ứng vị trí thật trên bộ item này. Cần xem lại vì sao lượt chính 12/11 không thấy |

## Lưu ý

- Bundle được dựng bằng stdlib của **máy này** (Python 3.15.2, ghi trong `manifest.json`). Filler vì thế khác `main_*.jsonl`.
  - Chỉ so sánh **trong cùng bundle**. Điều kiện `mixed` chính là bản tái lập harness hiện tại ngay trong bundle.
- Có tên `main` trùng giữa `calendar.py` và `tarfile.py` trong stdlib. Việc này vô hại: item không gọi hàm đó, và harness hiện tại cũng gặp. Self-test chỉ báo lỗi khi tên trùng là code thư viện hoặc needle.
- Kết quả mock là **mô phỏng**, dùng để kiểm tra pipeline. Không phải bằng chứng về model thật.
- Muốn mở rộng SemTrace (n = 30 mỗi loại cho CI rộng khoảng ±20pp), dựng lại với `--n-semtrace 60`.
