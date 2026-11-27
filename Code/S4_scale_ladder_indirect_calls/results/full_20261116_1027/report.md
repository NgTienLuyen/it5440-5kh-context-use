# Báo cáo Pilot M4 — `full_20261116_1027`

Tạo lúc 2026-11-16 14:11 · bộ chấm `s1-strict-ANSWER-line` · dữ liệu `m4-v1`

| Mục | Giá trị |
|---|---|
| hw.model | Mac16,7 |
| Chipset Model | Apple M4 Pro |
| Total Number of Cores | 20 |
| machdep.cpu.brand_string | Apple M4 Pro |
| memory_gb | 48.0 |
| macos | 26.5.1 |
| ollama_version | 0.40.16 |
| python | 3.14.6 |
| power_source | Now drawing from 'AC Power' |
| lowpowermode | ? |
| Số phiên chạy | 1 (2026-11-16 10:27:54) |
| Truy vấn OK / lỗi | 880 / 0 |

## 1. Tiến độ theo pha

| Pha | Mô hình | Exp | Mục đủ điều kiện | Truy vấn | Token vào TB | Token ra TB | Chạm giới hạn | Không có ANSWER | s/truy vấn | Phút |
|---|---|---|---|---|---|---|---|---|---|---|
| P1 | qwen2.5-coder:7b | A | 40 | 160 | 2851.7 | 287.4 | 20 | 22 | 11.2 | 30 |
| P2 | qwen2.5-coder:14b | A | 40 | 160 | 2851.7 | 270.2 | 0 | 0 | 21.9 | 58 |
| P3 | qwen2.5-coder:7b | B | 40 | 160 | 1240.0 | 307.3 | 18 | 26 | 8.6 | 23 |
| P4 | qwen2.5-coder:3b | A | 40 | 160 | 2851.7 | 27.2 | 0 | 4 | 2.7 | 7 |
| X1 | qwen2.5-coder:14b | B | 40 | 160 | 1240.0 | 244.8 | 1 | 4 | 14.7 | 39 |
| X3 | qwen2.5-coder:7b | A | 20 | 80 | 2826.7 | 264.0 | 8 | 9 | 10.9 | 15 |

## 2. Exp A — thang quy mô × vị trí (SemTrace-Dep, nhiễu cố định theo mục)

### qwen2.5-coder:3b — 40 mục đủ 4 điều kiện

| Điều kiện | Đúng | % [Wilson 95%] | UNKNOWN | Chạm giới hạn | Không có ANSWER | Đúng (lenient) |
|---|---|---|---|---|---|---|
| C0 | 0/40 | 0.0 [0.0; 8.8] | 0 | 0 | 3 | 0 |
| C1@0.0 | 0/40 | 0.0 [0.0; 8.8] | 1 | 0 | 1 | 0 |
| C1@0.5 | 0/40 | 0.0 [0.0; 8.8] | 24 | 0 | 0 | 0 |
| C1@1.0 | 0/40 | 0.0 [0.0; 8.8] | 33 | 0 | 0 | 0 |

- **H1 (nhiễu):** C0 − TB(C1) = +0.0 [+0.0; +0.0] đ.p.t. (bootstrap theo mục). Tỷ số TB(C1)/C0 = – %.
- **Tỷ lệ giữ lại R** (trong 0 mục đúng ở C0): đầu 0/0 (–%, [–; –]); giữa 0/0 (–%, [–; –]); cuối 0/0 (–%, [–; –]).
- **H3 (vị trí, ghi trước, Holm trong mô hình):** đầu vs giữa 0/0, p = 1.000 (Holm 1.000); cuối vs giữa 0/0, p = 1.000 (Holm 1.000). Thăm dò: đầu vs cuối 0/0, p = 1.000.
- **Hồ sơ vị trí:** E = cuối − đầu = +0.0 [+0.0; +0.0]; D = TB(đầu,cuối) − giữa = +0.0 [+0.0; +0.0]; Π = 0.0 [0.0; 0.0] đ.p.t.
- **Theo độ dài chuỗi:** k=2 (n=20): C0 0.0, C1@0.0 0.0, C1@0.5 0.0, C1@1.0 0.0 · k=3 (n=20): C0 0.0, C1@0.0 0.0, C1@0.5 0.0, C1@1.0 0.0

### qwen2.5-coder:7b — 60 mục đủ 4 điều kiện

| Điều kiện | Đúng | % [Wilson 95%] | UNKNOWN | Chạm giới hạn | Không có ANSWER | Đúng (lenient) |
|---|---|---|---|---|---|---|
| C0 | 21/60 | 35.0 [24.2; 47.6] | 0 | 0 | 0 | 21 |
| C1@0.0 | 12/60 | 20.0 [11.8; 31.8] | 0 | 7 | 9 | 12 |
| C1@0.5 | 0/60 | 0.0 [0.0; 6.0] | 3 | 12 | 13 | 0 |
| C1@1.0 | 3/60 | 5.0 [1.7; 13.7] | 1 | 9 | 9 | 3 |

- **H1 (nhiễu):** C0 − TB(C1) = +26.7 [+15.6; +38.3] đ.p.t. (bootstrap theo mục). Tỷ số TB(C1)/C0 = 23.8 [12.5; 38.5] %.
- **Tỷ lệ giữ lại R** (trong 21 mục đúng ở C0): đầu 8/21 (38.1%, [20.8; 59.1]); giữa 0/21 (0.0%, [0.0; 15.5]); cuối 2/21 (9.5%, [2.7; 28.9]).
- **H3 (vị trí, ghi trước, Holm trong mô hình):** đầu vs giữa 12/0, p = <0.001 (Holm <0.001); cuối vs giữa 3/0, p = 0.250 (Holm 0.250). Thăm dò: đầu vs cuối 10/1, p = 0.012.
- **Hồ sơ vị trí:** E = cuối − đầu = -15.0 [-26.7; -5.0]; D = TB(đầu,cuối) − giữa = +12.5 [+6.7; +19.2]; Π = 20.0 [10.0; 30.0] đ.p.t.
- **Theo độ dài chuỗi:** k=2 (n=30): C0 60.0, C1@0.0 33.3, C1@0.5 0.0, C1@1.0 10.0 · k=3 (n=30): C0 10.0, C1@0.0 6.7, C1@0.5 0.0, C1@1.0 0.0

### qwen2.5-coder:14b — 40 mục đủ 4 điều kiện

| Điều kiện | Đúng | % [Wilson 95%] | UNKNOWN | Chạm giới hạn | Không có ANSWER | Đúng (lenient) |
|---|---|---|---|---|---|---|
| C0 | 28/40 | 70.0 [54.6; 81.9] | 0 | 0 | 0 | 28 |
| C1@0.0 | 28/40 | 70.0 [54.6; 81.9] | 0 | 0 | 0 | 28 |
| C1@0.5 | 18/40 | 45.0 [30.7; 60.2] | 1 | 0 | 0 | 18 |
| C1@1.0 | 17/40 | 42.5 [28.5; 57.8] | 0 | 0 | 0 | 17 |

- **H1 (nhiễu):** C0 − TB(C1) = +17.5 [+1.7; +33.3] đ.p.t. (bootstrap theo mục). Tỷ số TB(C1)/C0 = 75.0 [57.3; 97.2] %.
- **Tỷ lệ giữ lại R** (trong 28 mục đúng ở C0): đầu 21/28 (75.0%, [56.6; 87.3]); giữa 13/28 (46.4%, [29.5; 64.2]); cuối 16/28 (57.1%, [39.1; 73.5]).
- **H3 (vị trí, ghi trước, Holm trong mô hình):** đầu vs giữa 13/3, p = 0.021 (Holm 0.043); cuối vs giữa 4/5, p = 1.000 (Holm 1.000). Thăm dò: đầu vs cuối 12/1, p = 0.003.
- **Hồ sơ vị trí:** E = cuối − đầu = -27.5 [-45.0; -12.5]; D = TB(đầu,cuối) − giữa = +11.2 [-3.8; +26.2]; Π = 27.5 [12.5; 45.0] đ.p.t.
- **Theo độ dài chuỗi:** k=2 (n=20): C0 80.0, C1@0.0 70.0, C1@0.5 75.0, C1@1.0 65.0 · k=3 (n=20): C0 60.0, C1@0.0 70.0, C1@0.5 15.0, C1@1.0 20.0

### Thang quy mô trên 40 mục chung (H2)

| Mô hình | C0 | đầu | giữa | cuối | TB(C1) | TB(C1)/C0 | E (cuối−đầu) |
|---|---|---|---|---|---|---|---|
| qwen2.5-coder:3b | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | – | +0.0 |
| qwen2.5-coder:7b | 35.0 | 22.5 | 0.0 | 7.5 | 10.0 | 28.6 | -15.0 |
| qwen2.5-coder:14b | 70.0 | 70.0 | 45.0 | 42.5 | 52.5 | 75.0 | -27.5 |

- qwen2.5-coder:7b − qwen2.5-coder:3b (phụ): TB(C1) +10.0 [+5.0; +15.8] đ.p.t.; C0 +35.0 [+20.0; +50.0] đ.p.t. (McNemar 14/0, p = <0.001); tỷ số giữ lại – đ.p.t.
- qwen2.5-coder:14b − qwen2.5-coder:7b (**chính**): TB(C1) +42.5 [+30.8; +54.2] đ.p.t.; C0 +35.0 [+17.5; +52.5] đ.p.t. (McNemar 15/1, p = <0.001); tỷ số giữ lại +46.4 [+22.9; +72.0] đ.p.t.

## 3. Exp B — gọi gián tiếp: khả dụng (a) vs sử dụng (u)

C3call = bao đóng chỉ theo cạnh gọi (thiếu bằng chứng ở 40/40 mục, a = 0); C3ref = bao đóng theo tham chiếu (đủ, a = 1); C1@0.5 = đủ bằng chứng trong ~3,7K token nhiễu.

### qwen2.5-coder:7b — 40 mục

| Điều kiện | Đúng | % [Wilson 95%] | UNKNOWN | Chạm giới hạn | Không có ANSWER | Đúng (lenient) |
|---|---|---|---|---|---|---|
| C0 | 7/40 | 17.5 [8.7; 32.0] | 0 | 0 | 0 | 7 |
| C3ref | 10/40 | 25.0 [14.2; 40.2] | 0 | 4 | 4 | 10 |
| C3call | 0/40 | 0.0 [0.0; 8.8] | 5 | 6 | 12 | 0 |
| C1@0.5 | 0/40 | 0.0 [0.0; 8.8] | 0 | 8 | 10 | 0 |

- **H4:** C3ref vs C3call 10/0, p = 0.002. Mô tả: C3ref vs C1@0.5 10/0 (p = 0.002); C0 vs C3ref 3/6 (p = 0.508, chỉ khác thứ tự khối).
- **Khi thiếu bằng chứng (C3call):** UNKNOWN 5/40, đưa ra số (bịa) 23/40, không có ANSWER 12/40.
- **Phân rã Acc = a·u + (1−a)·g:** u (ít nhiễu, C3ref) = 25.0%; u (nhiều nhiễu, C1) = 0.0%; g (thiếu bằng chứng, C3call) = 0.0%.
- **Theo loại gián tiếp:** dispatch (n=20): C0 30.0, C3ref 40.0, C3call 0.0, C1@0.5 0.0 · callback (n=20): C0 5.0, C3ref 10.0, C3call 0.0, C1@0.5 0.0

### qwen2.5-coder:14b — 40 mục

| Điều kiện | Đúng | % [Wilson 95%] | UNKNOWN | Chạm giới hạn | Không có ANSWER | Đúng (lenient) |
|---|---|---|---|---|---|---|
| C0 | 25/40 | 62.5 [47.0; 75.8] | 0 | 0 | 0 | 25 |
| C3ref | 23/40 | 57.5 [42.2; 71.5] | 0 | 0 | 0 | 23 |
| C3call | 0/40 | 0.0 [0.0; 8.8] | 24 | 1 | 4 | 0 |
| C1@0.5 | 17/40 | 42.5 [28.5; 57.8] | 0 | 0 | 0 | 17 |

- **H4:** C3ref vs C3call 23/0, p = <0.001. Mô tả: C3ref vs C1@0.5 10/4 (p = 0.180); C0 vs C3ref 7/5 (p = 0.774, chỉ khác thứ tự khối).
- **Khi thiếu bằng chứng (C3call):** UNKNOWN 24/40, đưa ra số (bịa) 12/40, không có ANSWER 4/40.
- **Phân rã Acc = a·u + (1−a)·g:** u (ít nhiễu, C3ref) = 57.5%; u (nhiều nhiễu, C1) = 42.5%; g (thiếu bằng chứng, C3call) = 0.0%.
- **Theo loại gián tiếp:** dispatch (n=20): C0 80.0, C3ref 80.0, C3call 0.0, C1@0.5 65.0 · callback (n=20): C0 45.0, C3ref 35.0, C3call 0.0, C1@0.5 20.0

## 4. Phân tích lỗi (thăm dò)

Bước hỏng đầu tiên = mốc giá trị trung gian đầu tiên (theo thứ tự thực thi) không xuất hiện trong phần suy luận. Nhắc hàm nhiễu = phản hồi có nêu tên ít nhất một hàm nhiễu.

| Mô hình | Exp | Điều kiện | Sai (có số) | Bước hỏng đầu tiên | Nhắc hàm nhiễu (sai / đúng) | Chạm giới hạn |
|---|---|---|---|---|---|---|
| qwen2.5-coder:3b | A | C0 | 40 | arg0:32, g1:7, g2:1 | 0/40 · 0/0 | 0 |
| qwen2.5-coder:3b | A | C1@0.0 | 39 | arg0:39 | 0/39 · 0/0 | 0 |
| qwen2.5-coder:3b | A | C1@0.5 | 16 | arg0:16 | 0/16 · 0/0 | 0 |
| qwen2.5-coder:3b | A | C1@1.0 | 7 | arg0:7 | 0/7 · 0/0 | 0 |
| qwen2.5-coder:7b | A | C0 | 39 | arg0:16, g2:13, g1:7, v1:3 | 0/39 · 0/21 | 0 |
| qwen2.5-coder:7b | A | C1@0.0 | 48 | g1:26, arg0:10, g2:8, v1:3, g3:1 | 2/48 · 0/12 | 7 |
| qwen2.5-coder:7b | A | C1@0.5 | 57 | g1:44, arg0:7, v1:4, g2:2 | 3/57 · 0/0 | 12 |
| qwen2.5-coder:7b | A | C1@1.0 | 56 | g1:34, arg0:9, g2:6, v1:6, g3:1 | 1/56 · 0/3 | 9 |
| qwen2.5-coder:14b | A | C0 | 12 | đủ mốc:5, g2:3, arg0:2, g1:1, v1:1 | 0/12 · 0/28 | 0 |
| qwen2.5-coder:14b | A | C1@0.0 | 12 | g1:5, v1:3, g2:3, g3:1 | 0/12 · 0/28 | 0 |
| qwen2.5-coder:14b | A | C1@0.5 | 21 | v1:8, v2:5, g2:5, g1:2, arg0:1 | 0/21 · 0/18 | 0 |
| qwen2.5-coder:14b | A | C1@1.0 | 23 | v1:9, g1:6, g2:3, v2:2, arg0:2, g3:1 | 0/23 · 0/17 | 0 |
| qwen2.5-coder:7b | B | C0 | 33 | arg0:15, hof_arg1:5, dispatch2:5, hof_arg2:4, dispatch1:2, g1:2 | 0/33 · 0/7 | 0 |
| qwen2.5-coder:7b | B | C1@0.5 | 40 | g1:15, dispatch1:8, arg0:7, hof_arg1:4, dispatch2:3, hof_arg2:3 | 4/40 · 0/0 | 8 |
| qwen2.5-coder:7b | B | C3ref | 30 | arg0:8, hof_arg1:5, hof_arg2:4, g1:4, dispatch2:3, dispatch1:3, hof1:1, g2:1, hof2:1 | 0/30 · 0/10 | 4 |
| qwen2.5-coder:14b | B | C0 | 15 | hof_arg1:6, g1:4, dispatch2:1, dispatch1:1, hof1:1, hof2:1, arg0:1 | 0/15 · 0/25 | 0 |
| qwen2.5-coder:14b | B | C1@0.5 | 23 | hof2:4, g2:3, dispatch2:3, arg0:3, hof1:3, hof_arg2:2, hof_arg1:2, g1:2, dispatch1:1 | 0/23 · 0/17 | 0 |
| qwen2.5-coder:14b | B | C3ref | 17 | arg0:5, hof2:3, hof_arg1:2, g2:2, hof_arg2:2, g1:2, dispatch2:1 | 0/17 · 0/23 | 0 |

## 5. Kiểm tra hiệu lực đo

- **Token đo / token ước tính** (Ollama có thể dùng lại KV-cache nên số đo có thể thấp hơn thật): qwen2.5-coder:14b C0: trung vị 0.89 (max 0.92); qwen2.5-coder:14b C1@0.0: trung vị 0.99 (max 1.07); qwen2.5-coder:14b C1@0.5: trung vị 1.01 (max 1.08); qwen2.5-coder:14b C3call: trung vị 0.82 (max 0.85); qwen2.5-coder:14b C3ref: trung vị 0.90 (max 0.92); qwen2.5-coder:3b C0: trung vị 0.87 (max 0.90); qwen2.5-coder:3b C1@0.0: trung vị 0.99 (max 1.07); qwen2.5-coder:3b C1@0.5: trung vị 0.99 (max 1.07); qwen2.5-coder:7b C0: trung vị 0.88 (max 0.92); qwen2.5-coder:7b C1@0.0: trung vị 0.99 (max 1.07); qwen2.5-coder:7b C1@0.5: trung vị 1.01 (max 1.08); qwen2.5-coder:7b C3call: trung vị 0.82 (max 0.85)
- **Nhiễu cố định theo mục (V1):** bỏ các khối cần thiết khỏi ba ngữ cảnh C1 của mỗi mục A rồi so băm phần còn lại: 0/60 mục vi phạm.
- **Kiểm tra bao đóng (từ manifest):** {"A_c3call_exact": "180/180", "B_c3call_missing_evidence": "40/40", "B_c3call_raises_NameError": "40/40", "B_c3ref_exact": "40/40", "A_k": {"2": 30, "3": 30}, "B_kind": {"dispatch": 20, "callback": 20}}
- **Bộ chấm:** `s1-strict-ANSWER-line`; mọi số trong báo cáo được chấm lại từ phản hồi gốc trong results.jsonl.
- **Tốc độ đo được:** qwen2.5-coder:14b đọc 262.0 tok/s, sinh 25.5 tok/s; qwen2.5-coder:3b đọc 1241.8 tok/s, sinh 104.4 tok/s; qwen2.5-coder:7b đọc 551.4 tok/s, sinh 49.6 tok/s

