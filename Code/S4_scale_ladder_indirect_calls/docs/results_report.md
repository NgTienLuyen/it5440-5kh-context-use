# Kết quả Pilot M4: thang quy mô có kiểm soát và gọi gián tiếp

**Lần chạy:** `results/full_20261116_1027` · 16/11/2026 · MacBook Pro M4 Pro, 48 GB · Ollama 0.40.16 · 880 truy vấn, 0 lỗi, 2 giờ 52 phút

Trong cùng một thiết lập, tăng từ Qwen2.5-Coder 7B lên 14B nâng độ chính xác khi có nhiễu thêm **42,5 điểm % [30,8; 54,2]**. Phần lớn khoảng cách giữa 7B và các model lớn trong paper của nhóm vì vậy nhiều khả năng do quy mô.

## 1. Giả thuyết ghi trước (`prereg.json`)

| Giả thuyết | Kết quả chính | Kết luận |
|---|---|---|
| H1: nhiễu làm giảm độ chính xác | 7B −26,7 đ.p.t. [15,6; 38,3]; 14B −17,5 đ.p.t. [1,7; 33,3] | Ủng hộ (3B ở mức 0%, không kiểm được) |
| **H2: giữ lại tăng theo quy mô (chính: 14B − 7B)** | TB có nhiễu **+42,5 đ.p.t. [30,8; 54,2]**; tỷ số giữ lại +46,4 đ.p.t. [22,9; 72,0] | **Ủng hộ mạnh** |
| H3: vị trí (Holm trong model) | Đầu > giữa: 7B 12/0 mục, p < 0,001; 14B 13/3, p Holm 0,043. Cuối vs giữa: không ý nghĩa | Ủng hộ phần đầu > giữa |
| H4: bao đóng theo tham chiếu > theo cạnh gọi | 7B 10/0, p = 0,002; 14B 23/0, p < 0,001 | Ủng hộ |

## 2. Exp A: độ chính xác (%) theo quy mô và vị trí (40 mục chung)

| Model | C0 | Đầu | Giữa | Cuối | TB có nhiễu | R đầu / giữa / cuối |
|---|---|---|---|---|---|---|
| qwen2.5-coder:3b | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | – |
| qwen2.5-coder:7b | 35,0 | 22,5 | 0,0 | 7,5 | 10,0 | 38 / 0 / 10 (60 mục) |
| qwen2.5-coder:14b | 70,0 | 70,0 | 45,0 | 42,5 | 52,5 | 75 / 46 / 57 |

R = tỷ lệ mục vẫn đúng khi có nhiễu, tính trên các mục đúng ở C0. Chỉ số E = cuối − đầu: 7B −15,0 [−26,7; −5,0]; 14B −27,5 [−45,0; −12,5]. E âm ở cả hai model, tức chiều vị trí không đổi theo quy mô.

## 3. Exp B: khả dụng (a) và sử dụng (u)

| Model | C0 | C3ref (a = 1) | C3call (a = 0) | C1 giữa (a = 1, nhiều nhiễu) |
|---|---|---|---|---|
| qwen2.5-coder:7b | 17,5 | 25,0 | 0 | 0 |
| qwen2.5-coder:14b | 62,5 | 57,5 | 0 | 42,5 |

- Chỉ đổi thuật toán bao đóng, độ chính xác của 14B đi từ 0% lên 57,5%: đây là tác động qua a. Thêm nhiễu giảm tiếp 15 đ.p.t. (10/4 mục, p = 0,18): tác động qua u, chưa có ý nghĩa.
- Khi thiếu bằng chứng, 14B trả UNKNOWN ở 24/40 mục và đoán bừa ở 12/40. 7B chỉ trả UNKNOWN ở 5/40, đoán bừa ở 23/40, lặp vòng ở 12/40.
- Với 14B, bảng dispatch dễ hơn callback: 80% so với 45% ở C0.

## 4. Thăm dò (post hoc, xem `results/full_20261116_1027/exploratory.md`)

- **Điểm gãy dịch về sau khi model lớn hơn.** 7B có nhiễu vẫn tính đúng đối số đầu tiên ở 82% câu, nhưng chỉ 12% tính đúng hàm phụ đầu tiên (60% khi không nhiễu). 14B giữ 80–90% ở hàm phụ đầu và gãy ở bước cuối (82% → 48–55%).
- **Bịa tên hàm.** 7B dùng định danh không có trong prompt ở 7/40 câu khi mã nằm giữa, ví dụ biến hằng số thành `fn_824(...)`. 14B: 0 câu.
- **Theo độ dài chuỗi.** 14B với k = 2 giữ khoảng 80% ở mọi vị trí; với k = 3, R giữa là 0/12 mục.
- **Báo nhầm thiếu mã.** 3B trả UNKNOWN ở 24/40 (giữa) và 33/40 (cuối) mục dù mã cần thiết có trong ngữ cảnh.

## 5. Đối chiếu với các nghiên cứu của nhóm

| Nghiên cứu | Model, máy | n | C0 (%) | R đầu / giữa / cuối (%) | E (cuối − đầu) |
|---|---|---|---|---|---|
| S1 | Qwen2.5-Coder-7B, RTX A2000 | 60 | 48,3 | 41 / 7 / 17 | −13,3 |
| P | qwen2.5-coder:7b, M2 Pro | 50 | 68,0 | 26 / 41 / 12 | −18 |
| **M4** | qwen2.5-coder:7b, M4 Pro | 60 | 35,0 | 38 / 0 / 10 | −15,0 |
| **M4** | qwen2.5-coder:14b, M4 Pro | 40 | 70,0 | 75 / 46 / 57 | −27,5 |
| S2 | DeepSeek-V4-Flash, Qwen3.6-27B (toolz) | 80 | 93,8 / 85,0 (oracle) | 81–92 mọi vị trí | +6,0 |

- M4 lặp lại hồ sơ của S1 (đầu tốt nhất, giữa thấp nhất) trên máy thứ ba, có kiểm soát nhiễu cố định. P có giữa ≈ đầu, và P là lần duy nhất sinh lại nhiễu theo vị trí; đây là giả thuyết, chưa kiểm chứng.
- R tăng từ khoảng 16% (7B) lên khoảng 60% (14B) trong cùng thiết lập; 81–92% của S2 nằm trên cùng xu hướng.
- E âm ở mọi lần chạy Qwen2.5-Coder có truy vết từng bước và dương ở S2 (trả lời trực tiếp, tắt thinking). Mâu thuẫn hướng vị trí vì vậy do thiết lập, không do quy mô.

## 6. Kiểm tra hiệu lực và hạn chế

- **Hiệu lực:** code và dữ liệu khớp SHA-256 trong `data/manifest.json`; 400/400 prompt kiểm bằng thực thi; nhiễu cố định 0/60 mục vi phạm; token đo/ước tính 0,99–1,01 ở C1; chấm lenient bằng chấm chính.
- **3B là hiệu chỉnh thất bại**, không phải bằng chứng quy mô: trả lời 5–62 token, gần như không xét nhánh chẵn/lẻ.
- **7B thấp hơn S1/P** (C0 35% so với 48% và 68%), có thể do yêu cầu "truy vết ngắn" (trung vị ~244 token ra so với ~800 ở P); k = 3 chỉ 10% ở C0.
- **Chạm sàn:** 7B ở giữa 0/60 và Exp B C1 0/40, nên so sánh cuối vs giữa ở 7B gần như không kiểm được.
- **Cỡ mẫu:** n = 40, một lần chạy, một họ model, mã tổng hợp; chưa đo flip-rate. 7B lặp vòng tới giới hạn 1.024 token ở 28/180 câu C1 (60 mục × 3 vị trí), các câu này tính sai.

## 7. Đề xuất

1. Đưa vào paper như nghiên cứu S4 "thang quy mô có kiểm soát"; Exp B làm minh hoạ trực tiếp cho Acc = a·u + (1 − a)·g. 3B ghi vào hạn chế.
2. Nếu còn thời gian trước 30/11: chạy `qwen2.5-coder:32b` trên Exp A (khoảng 1,5–2 giờ trên máy 48 GB) để có điểm sát cỡ 27B của S2.
3. Chạy lặp 14B một lần để đo flip-rate; thử lại 7B với prompt truy vết đầy đủ để tách ảnh hưởng của prompt.
