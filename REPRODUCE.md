# Tái lập

Ba mức, từ nhanh đến đầy đủ. Cài đặt trước theo [`INSTALL.md`](INSTALL.md). Mọi lệnh chạy từ thư mục gốc của kho; nếu máy không có lệnh `python`, dùng `python3`.

## 1. Ví dụ nhỏ (dưới một phút)

```bash
python Evidence/check_evidence.py                      # so các con số chính với tệp kết quả có sẵn
python Code/analysis/position_profile.py "Code/P_replication_ollama/results/qwen2.5-coder_7b_20261111_071717.jsonl"
```

Lệnh thứ hai in độ chính xác ở ba vị trí và E, D của lần chạy P (E = −18,0; D = −11,0).

**Tính lại một con số bằng cách đếm thẳng từ bản ghi.** Ví dụ, C0 của S4 với Qwen2.5-Coder-14B là 28/40 (Bảng XV bản IEEE):

```bash
python Evidence/tinh_mot_so.py s4
```

Các lựa chọn khác: `s1`, `p`, `s2`, `s3`, `s5`, `duyet`. `s1` và `s3` cần chạy `run_all.py` một lần trước, vì đọc nhật ký đã chấm lại.

## 2. Tính lại mọi số liệu, bảng và hình từ nhật ký thô (không gọi mô hình)

```bash
python Code/analysis/run_all.py        # 18 bước, khoảng một phút
python Evidence/check_evidence.py      # 33 phép so
```

Kết quả ghi đè lên các tệp JSON, bảng `.tex` và hình trong `Code/analysis/`. Khi thử ngày 23/12/2026, các bảng `.tex` không đổi trên cả Ubuntu và Windows; trên Ubuntu, sáu tệp JSON lệch tối đa 3·10⁻¹⁴ do sai số dấu phẩy động; các hình PDF luôn báo đổi vì được vẽ lại. Trên Windows, `git status` có thể báo tệp đổi chỉ vì kiểu xuống dòng; dùng `git diff` để xem nội dung.

Riêng bốn bảng về mức đủ của gold viết tay ở S3 (Bảng X–XIII bản IEEE, Bảng 5.7–5.10 báo cáo) do bước `03_cross_study/s3_sufficiency.py` sinh ra.

**Kiểm thử (91 bài):**

```bash
cd Code/S1_semtrace_dep && python -m unittest discover -s tests -t . && cd ../..                    # 50
cd Code/S3_repo_context_strategies && python -m unittest discover -s tests && cd ../..              # 26
cd Code/S4_scale_ladder_indirect_calls && python -m unittest discover -s tests && cd ../..          # 15
```

**Đồng thuận của hai người duyệt bộ chấm S3 (cần `openpyxl`):**

```bash
cd Code/S3_repo_context_strategies/audit/round2 && python tinh_dong_thuan_v2.py
```

Script kiểm mã băm của khóa đáp án trước khi tính. Mã băm khác nhau giữa tệp có xuống dòng CRLF (Windows) và LF (Linux), nên script nhận cả hai và ghi lý do trong [`HuongDan_Duyet_vong2.md`](Code/S3_repo_context_strategies/audit/round2/HuongDan_Duyet_vong2.md).

**Lưu nhật ký chạy lại:** thêm `| tee Evidence/logs/<tên tệp>.txt` (Linux, macOS) hoặc `| Tee-Object Evidence\logs\<tên tệp>.txt` (PowerShell), rồi ghi ngày, máy và người chạy ở đầu tệp. Các lần đã chạy: [`Evidence/logs/`](Evidence/logs).

## 3. Chạy lại toàn bộ thực nghiệm (có gọi mô hình)

Theo mục "Chạy lại" trong `STUDY.md` của từng nghiên cứu:

| Nghiên cứu | Quy mô | Ghi chú |
|---|---|---|
| [S1](Code/S1_semtrace_dep/STUDY.md) | 240 truy vấn (giai đoạn xác nhận) | khoảng 5 giờ rưỡi cho 558 truy vấn của cả bốn đợt trên RTX A2000 4 GB |
| [P](Code/P_replication_ollama/STUDY.md) | 300 truy vấn | khoảng 3 giờ 11 phút trên M2 Pro |
| [S2](Code/S2_toolz_real_code/STUDY.md) | 80 mục × 18 ô | cần API |
| [S3](Code/S3_repo_context_strategies/STUDY.md) | 2.112 lời gọi mỗi mô hình | cần Claude Code CLI; không đặt được nhiệt độ và hạt giống |
| [S4](Code/S4_scale_ladder_indirect_calls/STUDY.md) | 880 truy vấn | 2 giờ 52 phút trên M4 Pro |
| [S5](Code/S5_fixed_filler_local/STUDY.md) | 50 mục × 6 điều kiện × 2 độ dài × 2 mô hình | chạy qua nhiều đêm trên M2 Pro |

Chạy lại sẽ không trùng từng câu trả lời: 17–30% mục có thể đổi kết quả khi lời nhắc giống hệt hoặc chỉ đổi thứ tự (V8). So kết luận bằng khoảng tin cậy, không so từng mục.
