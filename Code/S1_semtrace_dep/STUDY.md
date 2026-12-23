# S1 · SemTrace-Dep: chuỗi hàm phụ thuộc tổng hợp

| Mục | Nội dung |
|---|---|
| Câu hỏi nghiên cứu | RQ3 (vị trí), RQ4 (khối lượng nhiễu), RQ1 (hiệu lực đo: V1, V2) |
| Thành phần đo | Sử dụng $u$; khả dụng $a = 1$ theo cấu tạo (mã cần thiết luôn có mặt) |
| Dữ liệu | Hàm đích gọi chuỗi $k=3$ hàm phụ thuộc; mỗi hàm có $m=2$ phép cộng/trừ hằng số và một nhánh chẵn/lẻ; tên ngẫu nhiên. Bể nhiễu: 50% hàm cùng cấu trúc, 50% hàm tiện ích. Đáp án lấy bằng thực thi |
| Điều kiện | C0: chỉ mã cần thiết (≈400 token). C1(p): ≈58 khối hàm, 4 khối cần thiết, ≈3,66K token, đặt ở đầu / giữa / cuối; tập và thứ tự khối nhiễu không đổi theo vị trí (V1) |
| Mô hình, máy | Qwen2.5-Coder-7B-Instruct Q4_K_M, LM Studio, RTX A2000 4 GB; nhiệt độ 0, hạt giống 2, tối đa 3 072 token ra, cửa sổ 8 192; suy luận từng bước rồi `ANSWER: <giá trị>` |
| Quy mô | Giai đoạn thăm dò 48 mục; giai đoạn xác nhận 60 mục mới × 4 điều kiện = 240 truy vấn |
| Phân tích | Ghi trước hai so sánh vị trí (đầu–giữa, cuối–giữa), McNemar chính xác, hiệu chỉnh Holm (`prereg/`, mã băm cấu hình `ce9dca47`). Bộ phân tích đầu ra được sửa sau khi chạy (V2); mọi số liệu dùng bản chấm lại |

## Cấu trúc

```
S1_semtrace_dep/
├── run.py, rescore.py, count.py   điểm vào; chấm lại nhật ký; đếm token
├── src/it5440/                    bộ sinh dữ liệu, bộ dựng ngữ cảnh C0–C3, bộ chạy, bộ phân tích đầu ra, thống kê
├── configs/                       cấu hình dữ liệu và lần chạy (run_scalar.json là lần chạy xác nhận)
├── prereg/                        giả thuyết ghi trước
├── data/dev/                      dữ liệu đã dùng (d2_scalar, d2_night, d2_pilot, d2_cal_*, ...)
├── data/external/, data/reference/   CRUXEval; số liệu tham chiếu của Štorek và cộng sự
├── logs/dev/*_qwen7b/qwen7b.jsonl    nhật ký thô: calib, pilot, night (thăm dò), scalar (xác nhận)
├── results/dev/                   kết quả phân tích của từng lần chạy
└── tests/                         50 bài kiểm thử đơn vị
```

## Chạy lại

```bash
python -m unittest discover -s tests -t .              # 50 bài; Windows: đặt PYTHONUTF8=1
python run.py selfcheck --ollama http://localhost:11434
python run.py gen-all --group scalar --split dev        # sinh lại dữ liệu của lần chạy xác nhận
python run.py run --run configs/run_scalar.json         # 240 truy vấn, cần LM Studio/Ollama
python rescore.py logs/dev/scalar_qwen7b/qwen7b.jsonl rescored_scalar.jsonl
```

Số liệu trong bài báo được tính lại từ nhật ký thô bằng `../analysis/run_all.py` (bước 01–02).

## Kết quả chính

- C0 đạt 48,3% (29/60). Khi chèn ≈3,7K token nhiễu cùng cấu trúc, độ chính xác giảm còn 27% (đầu), 8% (giữa), 13% (cuối).
- Tỷ lệ giữ lại so với C0: 41% / 7% / 17%. Hồ sơ vị trí: $E = -13{,}3$ đ.p.t., $D = +11{,}7$ đ.p.t.
- Lỗi bộ phân tích đầu ra (V2) làm thay đổi kết quả của một phần bản ghi; đã sửa và chấm lại toàn bộ.

Vị trí trong báo cáo tiểu luận: Bảng 5.11, Bảng 5.14, Hình 5.2, Hình 5.3.

## Nguồn gốc

Kho `Project_IT5440` của nhóm. Không đưa vào: `data/test/` (83 MB, sinh lại tất định bằng `python run.py gen-all --group main --split test`), bài báo và thư mục tạm của kiểm thử.
