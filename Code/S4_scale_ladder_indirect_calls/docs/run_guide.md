# Hướng dẫn chạy trên MacBook (Pilot M4)

Thiết kế, giả thuyết và lịch chạy nằm trong [research_design.md](research_design.md). File này chỉ gồm các bước chạy.

Chỉ cần Python 3 có sẵn trên macOS (≥ 3.8) và Ollama. Không cần cài pip, không cần Internet trong lúc chạy.

```
llm4code-benmark/
├── docs/              research_design.md, run_guide.md, results_report.md
├── prereg.json        giả thuyết ghi trước (đóng băng)
├── plan.json          các pha chạy theo thứ tự ưu tiên
├── data/              items.jsonl, prompts.jsonl (400 prompt dựng sẵn), manifest.json (SHA-256)
├── build_dataset.py   bộ sinh + kiểm chứng (--verify)
├── run_pilot.py       check / run / resume
└── summarize.py       báo cáo + file zip để gửi lại
```

## Bước 0. Chuẩn bị trước giờ chạy (khoảng 20–30 phút, chủ yếu là tải model)

Clone hoặc chép repo sang Mac, mở Terminal và chạy:

```bash
cd ~/Downloads/llm4code-benmark
```

```bash
ollama pull qwen2.5-coder:7b
```

```bash
ollama pull qwen2.5-coder:14b
```

```bash
ollama pull qwen2.5-coder:3b
```

Tuỳ chọn, cho pha thưởng X2 (8,1 GB):

```bash
ollama pull gemma3:12b
```

Trong lúc chạy: **cắm sạc, tắt Low Power Mode**, đóng các ứng dụng nặng (trình duyệt nhiều tab, Docker…) để 14B có đủ bộ nhớ.

## Bước 1. Kiểm tra (khoảng 5 phút)

```bash
python3 run_pilot.py check
```

Lệnh này lần lượt:
1. Kiểm tra SHA của dữ liệu và chạy lại đáp án của 400 prompt.
2. Ghi cấu hình máy (không ghi số serial hay tên máy).
3. Kiểm tra Ollama và các model.
4. Gửi 2 truy vấn mỗi model để đo tốc độ.
5. In **lịch dự kiến** cho từng pha.

Kết thúc phải thấy dòng `SẴN SÀNG`. Nếu thiếu model, lệnh sẽ in sẵn câu `ollama pull …`.

Xem cột "cộng dồn" của lịch: các pha P1–P4 nên kết thúc trước khoảng 4 giờ. Nếu không kịp, cứ chạy, runner tự cắt bớt mục ở các pha sau (xem mục Xử lý sự cố).

## Bước 2. Chạy chính (4–4,5 giờ)

```bash
caffeinate -dims python3 run_pilot.py run --hours 4.5
```

- Mỗi dòng log cho biết pha, mục đã xong, giây/mục, thời gian đã dùng và độ chính xác tạm thời theo điều kiện.
- Kết quả ghi vào `outputs/full_YYYYMMDD_HHMM/results.jsonl` ngay sau mỗi truy vấn.
- Có thể để máy chạy một mình. Runner tự giữ máy không ngủ, nhưng **đừng gập nắp** nếu không cắm màn hình ngoài.

**Bị dừng giữa chừng** (Ctrl-C, mất điện, hết pin): chạy tiếp với số giờ còn lại. Runner bỏ qua các truy vấn đã xong.

```bash
caffeinate -dims python3 run_pilot.py run --resume outputs/full_YYYYMMDD_HHMM --hours 2
```

## Bước 3. Tổng hợp và gửi lại (1 phút)

```bash
python3 summarize.py outputs/full_YYYYMMDD_HHMM
```

Lệnh này tạo:
- `outputs/full_…/report.md`: báo cáo đọc được ngay (độ chính xác, CI, McNemar, tỷ lệ giữ lại, hồ sơ vị trí, thang quy mô, Exp B, phân tích lỗi, kiểm tra hiệu lực).
- **`bundle_full_YYYYMMDD_HHMM.zip`** trong thư mục gốc của repo: **gửi lại file này** (vài MB). Zip chứa results.jsonl với toàn bộ phản hồi gốc, report.md, summary.json, cells.csv, run.log, cấu hình máy, tốc độ và log của bước check.

## Xử lý sự cố

| Hiện tượng | Cách xử lý |
|---|---|
| `Không kết nối được Ollama` | Mở ứng dụng Ollama (biểu tượng trên thanh menu), hoặc chạy `ollama serve` trong một Terminal khác |
| `HTTP 500` khi chạy 14B | Thiếu bộ nhớ: đóng ứng dụng khác rồi `--resume`. Nếu vẫn lỗi, chạy tiếp mà bỏ 14B: `--only P1,P3,P4` |
| Chậm hơn nhiều so với lịch | Không cần làm gì: mỗi pha có trần và tự dừng ở ranh giới mục. Muốn ưu tiên khác thì chỉ định pha: `--only P1,P2` |
| Muốn thử nhanh toàn bộ quy trình trước (tuỳ chọn, khoảng 6 phút) | `python3 run_pilot.py run --max-items 1 --core-only --tag smoke` rồi `python3 summarize.py outputs/smoke_…` |
| Muốn tăng tốc (tuỳ chọn, không khuyến nghị cho lượt chính) | Đặt `launchctl setenv OLLAMA_NUM_PARALLEL 2`, khởi động lại Ollama, rồi chạy thêm `--workers 2`. Nếu dùng, nhớ ghi chú lại vì kết quả có thể lệch nhẹ do chạy theo lô |
| Python báo lỗi cú pháp | Kiểm tra `python3 --version` ≥ 3.8 (macOS kèm 3.9 qua Xcode Command Line Tools) |
