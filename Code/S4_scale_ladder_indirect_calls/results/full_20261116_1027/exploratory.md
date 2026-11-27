# Phân tích thăm dò — `full_20261116_1027`

Các phân tích dưới đây làm **sau khi xem dữ liệu** (post hoc), không thuộc `prereg.json`.

## 1. Chuỗi tính toán gãy ở đâu

Tỷ lệ (%) phản hồi chứa đúng giá trị trung gian của từng bước, tính liên tiếp theo thứ tự thực thi (Exp A, mục 0–39). `arg0` = đối số của hàm phụ đầu tiên, `g1` = kết quả hàm phụ 1, `g2` = hàm phụ 2, `v1` = giá trị sau bước 2. "Tên bịa" = phản hồi dùng định danh `fn_…`/`TBL_…` không có ở đâu trong prompt.

| Model | Điều kiện | arg0 | g1 | g2 | v1 | Tên bịa | Token ra (trung vị) |
|---|---|---|---|---|---|---|---|
| qwen2.5-coder:3b | C0 | 20 | 2 | 0 | 0 | 0/40 | 62 |
| qwen2.5-coder:3b | C1@0.0 | 0 | 0 | 0 | 0 | 0/40 | 22 |
| qwen2.5-coder:3b | C1@0.5 | 0 | 0 | 0 | 0 | 0/40 | 5 |
| qwen2.5-coder:3b | C1@1.0 | 0 | 0 | 0 | 0 | 0/40 | 5 |
| qwen2.5-coder:7b | C0 | 70 | 60 | 38 | 35 | 0/40 | 244 |
| qwen2.5-coder:7b | C1@0.0 | 80 | 42 | 30 | 25 | 0/40 | 214 |
| qwen2.5-coder:7b | C1@0.5 | 82 | 12 | 8 | 0 | 7/40 | 150 |
| qwen2.5-coder:7b | C1@1.0 | 80 | 22 | 18 | 10 | 3/40 | 195 |
| qwen2.5-coder:14b | C0 | 95 | 92 | 85 | 82 | 0/40 | 316 |
| qwen2.5-coder:14b | C1@0.0 | 100 | 88 | 80 | 72 | 0/40 | 242 |
| qwen2.5-coder:14b | C1@0.5 | 98 | 90 | 78 | 55 | 0/40 | 244 |
| qwen2.5-coder:14b | C1@1.0 | 95 | 80 | 72 | 48 | 0/40 | 250 |

## 2. Tỷ lệ giữ lại theo độ dài chuỗi k (Exp A, mục 0–39)

| Model | k | Đúng ở C0 | R đầu | R giữa | R cuối |
|---|---|---|---|---|---|
| qwen2.5-coder:3b | 2 | 0/20 | 0/0 | 0/0 | 0/0 |
| qwen2.5-coder:3b | 3 | 0/20 | 0/0 | 0/0 | 0/0 |
| qwen2.5-coder:7b | 2 | 12/20 | 6/12 | 0/12 | 2/12 |
| qwen2.5-coder:7b | 3 | 2/20 | 1/2 | 0/2 | 0/2 |
| qwen2.5-coder:14b | 2 | 16/20 | 13/16 | 13/16 | 12/16 |
| qwen2.5-coder:14b | 3 | 12/20 | 8/12 | 0/12 | 4/12 |

## 3. Hành vi khi thiếu và khi đủ bằng chứng

| Model | Exp | Điều kiện | Bằng chứng | Đúng | UNKNOWN | Số sai (đoán) | Không có ANSWER |
|---|---|---|---|---|---|---|---|
| qwen2.5-coder:3b | A | C0 | đủ | 0 | 0 | 37 | 3 |
| qwen2.5-coder:3b | A | C1@0.0 | đủ | 0 | 1 | 38 | 1 |
| qwen2.5-coder:3b | A | C1@0.5 | đủ | 0 | 24 | 16 | 0 |
| qwen2.5-coder:3b | A | C1@1.0 | đủ | 0 | 33 | 7 | 0 |
| qwen2.5-coder:7b | A | C0 | đủ | 14 | 0 | 26 | 0 |
| qwen2.5-coder:7b | A | C1@0.0 | đủ | 9 | 0 | 25 | 6 |
| qwen2.5-coder:7b | A | C1@0.5 | đủ | 0 | 1 | 30 | 9 |
| qwen2.5-coder:7b | A | C1@1.0 | đủ | 3 | 0 | 30 | 7 |
| qwen2.5-coder:7b | B | C0 | đủ | 7 | 0 | 33 | 0 |
| qwen2.5-coder:7b | B | C3ref | đủ | 10 | 0 | 26 | 4 |
| qwen2.5-coder:7b | B | C3call | thiếu | 0 | 5 | 23 | 12 |
| qwen2.5-coder:7b | B | C1@0.5 | đủ | 0 | 0 | 30 | 10 |
| qwen2.5-coder:14b | A | C0 | đủ | 28 | 0 | 12 | 0 |
| qwen2.5-coder:14b | A | C1@0.0 | đủ | 28 | 0 | 12 | 0 |
| qwen2.5-coder:14b | A | C1@0.5 | đủ | 18 | 1 | 21 | 0 |
| qwen2.5-coder:14b | A | C1@1.0 | đủ | 17 | 0 | 23 | 0 |
| qwen2.5-coder:14b | B | C0 | đủ | 25 | 0 | 15 | 0 |
| qwen2.5-coder:14b | B | C3ref | đủ | 23 | 0 | 17 | 0 |
| qwen2.5-coder:14b | B | C3call | thiếu | 0 | 24 | 12 | 4 |
| qwen2.5-coder:14b | B | C1@0.5 | đủ | 17 | 0 | 23 | 0 |

## 4. 7B: mục chính (0–39) so với mục thưởng (40–59)

| Mục | C0 | Đầu | Giữa | Cuối |
|---|---|---|---|---|
| 0–39 | 14/40 | 9/40 | 0/40 | 3/40 |
| 40–59 | 7/20 | 3/20 | 0/20 | 0/20 |

## 5. Đối chiếu tỷ lệ giữ lại với các nghiên cứu của nhóm

Số của S1, P, S2 chép từ paper nháp của nhóm (không tính lại ở đây).

| Nghiên cứu | Model | n | C0 (%) | R đầu / giữa / cuối (%) |
|---|---|---|---|---|
| S1 | Qwen2.5-Coder-7B (LM Studio, RTX A2000) | 60 | 48.3 | 41/7/17 |
| P | qwen2.5-coder:7b (Ollama, M2 Pro) | 50 | 68.0 | 26/41/12 |
| S2 | DeepSeek-V4-Flash / Qwen3.6-27B (API, toolz) | 80 | 93.8 / 85.0 | 81-92 (mọi vị trí, 4K-32K) |
| M4 | qwen2.5-coder:3b | 40 | 0.0 | –/–/– |
| M4 | qwen2.5-coder:7b | 60 | 35.0 | 38/0/10 |
| M4 | qwen2.5-coder:14b | 40 | 70.0 | 75/46/57 |

