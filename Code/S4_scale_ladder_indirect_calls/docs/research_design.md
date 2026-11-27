# Kịch bản Pilot M4: thang quy mô có kiểm soát và gọi gián tiếp

**Máy chạy:** MacBook Pro M4, 24 GB RAM, Ollama · **Thời gian:** 4–4,5 giờ · **Dữ liệu:** `m4-v1` (đã dựng sẵn, có kiểm chứng) · **Giả thuyết ghi trước:** `prereg.json` (16/11/2026)

## 0. Tóm tắt nhanh

Pilot này không lặp lại việc 4 thành viên đã làm. Nó nhắm vào ba chỗ mà paper nháp tự thừa nhận còn yếu:

1. **Quy mô bị lẫn với các yếu tố khác.** Paper báo hiệu số giữa nhóm 7B và nhóm mô hình lớn là −21,4 đ.p.t., nhưng "không quy cho số tham số" vì dữ liệu, loại nhiễu, tác vụ và hạ tầng đều khác nhau. Pilot dùng **cùng dữ liệu, cùng prompt, cùng phần nhiễu, cùng máy**, chỉ đổi số tham số: **Qwen2.5-Coder 3B, 7B, 14B**.
2. **Hồ sơ vị trí trái chiều.** Ở 7B (S1, P), vị trí đầu tốt hơn cuối. Ở S2, vị trí cuối tốt hơn đầu. Câu hỏi: dấu của E (cuối − đầu) có đổi khi tăng quy mô trong cùng một thiết lập không?
3. **Rủi ro R4 và kết quả âm tính của S3.** C3 của P đúng 149/150 vì mã tổng hợp chỉ có lời gọi trực tiếp. S3 thấy cạnh dispatch không giúp DGC. Exp B dựng mã có **lời gọi gián tiếp** (bảng dispatch, callback). Khi đó bao đóng "chỉ theo cạnh gọi" làm mất bằng chứng, còn bao đóng "theo tham chiếu" thì không. Nhờ vậy tách được **a** (bằng chứng có mặt) và **u** (dùng được bằng chứng) **trên cùng một mục và một mô hình**, đúng khung a·u + (1−a)·g của paper.

Hai lợi ích phụ:
- Một lần lặp 7B thứ ba, độc lập về máy (S1: RTX A2000 + LM Studio; P: M2 Pro + Ollama; M4: M4 + Ollama).
- Sửa hai lỗi của P: nhiễu bị sinh lại theo từng vị trí (vi phạm V1), và hàm nhiễu trùng tên với hàm đích.

## 1. Pilot này nằm ở đâu so với 4 thành viên

| | S1 (Luyện) | P (Ruby) | S2 | S3 (Tuấn) | **M4 (pilot này)** |
|---|---|---|---|---|---|
| Dữ liệu | SemTrace-Dep, k=3 | SemTrace-Dep rút gọn | toolz thật | repo frostline 26K | **SemTrace-Dep k=2/3 (A) + gọi gián tiếp (B)** |
| Mô hình | Qwen2.5-Coder-7B | Qwen2.5-Coder-7B | DeepSeek-V4-Flash, Qwen3.6-27B | Claude Haiku, Sonnet | **Qwen2.5-Coder 3B/7B/14B** (+ Gemma3-12B tuỳ chọn) |
| Biến thao tác | vị trí | vị trí, sắp xếp lại, C3 | vị trí, độ dài | chiến lược chọn lọc, ngân sách | **quy mô × vị trí; a (bao đóng) × nhiễu** |
| Nhiễu cố định theo mục (V1) | có | **không** | có | không áp dụng | **có, kiểm bằng băm** |
| Thành phần của khung | u | u | u | a, u | **u theo quy mô; a và u tách riêng** |

## 2. Dataset (đã dựng sẵn trong `data/`)

Đáp án của mọi prompt được **lấy bằng thực thi**. Khi build, mỗi prompt có đủ bằng chứng được chạy như một module Python và phải trả đúng đáp án đã lưu. Mỗi prompt thiếu bằng chứng phải gây `NameError`. Kết quả: 400/400 prompt đạt.

Tạo lại hoặc kiểm tra bằng `python3 build_dataset.py --verify`.

### 2.1 Exp A: thang quy mô × vị trí (60 mục; 40 mục lõi + 20 mục thưởng)

Bộ sinh theo đúng nguyên lý S1:
- Hàm đích: `v0 = g1(x ± c0); vj = g_{j+1}(v_{j-1}) ± cj; return v_{k-1}`.
- Mỗi hàm phụ có 2 phép cộng/trừ hằng số ba chữ số và một nhánh theo tính chẵn lẻ.
- `x ∈ [10, 99]`.
- **k = 2 và k = 3 xen kẽ** (30/30). Mục k=2 giúp 3B không chạm sàn; mục k=3 giúp 14B không chạm trần.

| Điều kiện | Nội dung | Token (ước, tokenizer Qwen2.5) |
|---|---|---|
| C0 | chỉ các hàm cần thiết, hàm bị gọi đặt trước hàm gọi | ≈ 430 |
| C1@0.0 / C1@0.5 / C1@1.0 | các hàm cần thiết nằm thành cụm (khoảng 12% số khối) ở đầu, giữa, cuối của ~60 khối nhiễu | ≈ 3.700 (ngang S1: 3.662, P: 3.714) |

- **Nhiễu** (tỷ lệ theo lượt rút): 40% hàm cùng cấu trúc với hàm phụ (khác hằng số, không được gọi), 10% hàm đích giả kèm 2–3 hàm phụ giả mà nó gọi, 50% hàm tiện ích tổng quát (18 mẫu).
- **Kiểm soát:** tập khối nhiễu và thứ tự của chúng chỉ phụ thuộc mục, không phụ thuộc vị trí. Thứ tự và khoảng cách tương đối giữa các khối cần thiết cũng giữ nguyên; chỉ điểm bắt đầu của cụm thay đổi.
- **Ở p = 0**, khối đầu tiên của ngữ cảnh là khối cần thiết; **ở p = 1**, khối cuối cùng là khối cần thiết.
- **Mọi giá trị trung gian đều dương**, để tránh độ khó phụ do số âm.
- **Tên hàm là duy nhất** trong mỗi mục.
- **Tỷ lệ token** đã hiệu chỉnh từ log của P: tokens ≈ 16,6 + ký tự / 2,30 (100 prompt). Runner ghi số token thật Ollama trả về để đối chiếu.
- **Bao đóng theo cạnh gọi** khớp đúng 180/180 ngữ cảnh A, vì mã chỉ có lời gọi trực tiếp (tức R4). Vì vậy A không chạy C3.

### 2.2 Exp B: gọi gián tiếp (40 mục; 20 dispatch + 20 callback; k = 2)

Mỗi mục có hai bước, một bước là lời gọi gián tiếp:

```python
# dispatch                                   # callback
TBL_8547 = {"p": fn_a686, "q": fn_d593}       def fn_ad66(f, x):
def fn_be50(x):                                   a = f(x - 288)
    key0 = "p" if x % 2 == 0 else "q"             ...
    v0 = TBL_8547[key0](x + 381)              def fn_7e68(x):
    v1 = fn_3a98(v0) - 562                        v0 = fn_ad66(fn_0110, x + 817)
    return v1                                     v1 = fn_5583(v0) + 292
```

| Điều kiện | Cách dựng | a | Nhiễu |
|---|---|---|---|
| C0 | đủ bằng chứng theo thứ tự phụ thuộc | 1 | không |
| C3ref | **bao đóng tĩnh theo mọi tham chiếu** tới tên cấp module (đi theo hàm truyền làm đối số, bảng dispatch và các giá trị trong bảng), tính bằng `ast` trên ngữ cảnh C1 | 1 (40/40 khớp đúng) | không |
| C3call | **bao đóng tĩnh chỉ theo cạnh gọi** `f(...)`, cùng cách C3 của P | **0** (40/40 thiếu bằng chứng, 40/40 gây `NameError`) | không |
| C1@0.5 | đủ bằng chứng nằm giữa ~3,7K token nhiễu (có thêm bảng dispatch giả và hàm bậc cao giả) | 1 | có |

So sánh C3call với C3ref cho thấy tác động của **a**; so sánh C3ref với C1 cho thấy tác động của nhiễu lên **u**. Khi thiếu bằng chứng (C3call), tỷ lệ UNKNOWN so với tỷ lệ bịa đáp án cho biết hành vi **g**.

### 2.3 Prompt (giống nhau cho mọi điều kiện và mọi mô hình)

Câu hỏi đặt trước và sau mã như [2], S1 và P. Mô hình được yêu cầu truy vết ngắn gọn, mỗi lời gọi một dòng, rồi kết thúc bằng `ANSWER: <integer>`. Nếu mã cần thiết không có mặt thì trả `ANSWER: UNKNOWN`.

Lý do dùng suy luận từng bước: P đã đo được rằng trả lời trực tiếp ở 7B cho 0% ngay cả ở mức dễ nhất. Yêu cầu "ngắn gọn" nhằm giảm token đầu ra và giảm lặp vòng (P có 31/300 câu chạm giới hạn 2.048 token).

**Chấm điểm (chính):** lấy dòng `ANSWER:` cuối cùng và so khớp số nguyên chính xác. UNKNOWN, không có dòng ANSWER hoặc chạm giới hạn đều tính sai. Chấm lenient (lấy số cuối cùng) chỉ dùng cho phân tích độ nhạy.

## 3. Mô hình và tham số giải mã

| Mô hình (Ollama) | Dung lượng | Vai trò | Ghi chú |
|---|---|---|---|
| `qwen2.5-coder:7b` | 4,7 GB | **Mốc**: cùng mô hình với S1 và P | bắt buộc |
| `qwen2.5-coder:14b` | 9,0 GB | **Điểm cao của thang**, nằm giữa 7B và 27B của S2 | bắt buộc |
| `qwen2.5-coder:3b` | 1,9 GB | Điểm thấp của thang | bắt buộc |
| `gemma3:12b` | 8,1 GB | Họ mô hình khác, có trong danh sách của [2] | tuỳ chọn (pha thưởng X2) |

- Cả ba mô hình Qwen dùng lượng tử hoá mặc định của Ollama (Q4_K_M, giống S1 và P) và **cùng tokenizer**, nên độ dài ngữ cảnh giống hệt nhau giữa các mô hình.
- **Không dùng 32B:** cần khoảng 20 GB, vượt giới hạn bộ nhớ GPU mặc định của máy 24 GB.
- **Không dùng mô hình có thinking** (Qwen3, gpt-oss): đầu ra dài gấp nhiều lần, không vừa 4–5 giờ, và lẫn thêm một biến.

**Tham số giải mã:** `temperature = 0`, `seed = 42`, `num_ctx = 8192`, `num_predict = 1024`.
- `num_ctx` được đặt trong **mọi** request. Ngữ cảnh mặc định của Ollama nhỏ hơn 3,7K token và sẽ **âm thầm cắt** prompt nếu không đặt.
- Mỗi request ghi lại `done_reason` để biết câu nào chạm giới hạn.

## 4. Giả thuyết ghi trước (`prereg.json`)

| | Giả thuyết | Kiểm định |
|---|---|---|
| H1 | Với mỗi mô hình, C0 > TB(C1) | bootstrap ghép cặp theo mục |
| **H2** | **TB(C1) và tỷ số giữ lại tăng theo quy mô 3B < 7B < 14B** | **chính: 14B − 7B trên tập mục chung**, bootstrap; phụ: 7B − 3B |
| H3 | Hai so sánh vị trí mỗi mô hình: đầu vs giữa, cuối vs giữa | McNemar chính xác, Holm trong mô hình; E, D, Π mô tả. Thăm dò: E có đổi dấu theo quy mô không |
| H4 | C3ref > C3call; C3ref ≈ C0 | McNemar chính xác |

Với n = 40, hiệu ứng nhỏ nhất phát hiện được (MDE ghép cặp) khoảng 20–25 đ.p.t. Kết quả âm tính sẽ được báo cáo kèm khoảng tin cậy.

## 5. Lịch chạy (theo thứ tự ưu tiên trong `plan.json`)

Ước tính cho M4 Pro, đầu ra trung bình 450 token. Số thật do `run_pilot.py check` đo trên máy và in ra.

| Pha | Exp | Mô hình | Mục | Ước tính | Trần | Cộng dồn |
|---|---|---|---|---|---|---|
| P1 | A | qwen2.5-coder:7b | 0–39 | ~48 phút | 65 | 0:48 |
| P2 | A | qwen2.5-coder:14b | 0–39 | ~94 phút | 120 | 2:22 |
| P3 | B | qwen2.5-coder:7b | 0–39 | ~37 phút | 50 | 2:59 |
| P4 | A | qwen2.5-coder:3b | 0–39 | ~23 phút | 35 | 3:22 |
| X1 (thưởng) | B | qwen2.5-coder:14b | 0–39 | ~74 phút | 75 | đến hết giờ |
| X2 (thưởng) | A | gemma3:12b | 0–39 | ~84 phút | 90 | nếu đã pull |
| X3 (thưởng) | A | qwen2.5-coder:7b | 40–59 | ~24 phút | 30 | |

**Cơ chế an toàn:**
- Chạy **theo mục**: xong cả 4 điều kiện của một mục rồi mới sang mục tiếp theo, nên so sánh ghép cặp luôn đủ cặp dù dừng ở đâu.
- Mỗi pha có trần thời gian riêng, và toàn bộ lượt chạy có hạn chung (`--hours`). Khi một pha chạy chậm, nó tự dừng ở ranh giới mục và nhường thời gian cho pha sau.
- Mỗi truy vấn được ghi xuống đĩa ngay, nên mất điện hay Ctrl-C vẫn chạy tiếp được bằng `--resume`.
- So sánh giữa các mô hình dùng **tập mục chung**.
- Nếu đầu ra dài hơn dự kiến (khoảng 650 token), phần lõi mất khoảng 4 giờ 20 phút và các pha thưởng bị bỏ.

## 6. Cách đọc kết quả (kết quả nào cũng dùng được cho paper)

- **H2 ủng hộ** (14B giữ lại tốt hơn 7B rõ rệt): khoảng cách 7B so với 27B+ trong paper có phần do quy mô, giờ có bằng chứng trong cùng thiết lập.
- **H2 không ủng hộ** (14B ≈ 7B): khoảng cách nhiều khả năng đến từ **loại nhiễu** (nhiễu cùng cấu trúc ở S1/P so với mã thật ở S2), không phải quy mô. Đây là phát hiện quan trọng cho phần thảo luận.
- **E đổi dấu theo quy mô:** giải thích được mâu thuẫn giữa S1/P và S2. **E không đổi dấu:** mâu thuẫn do thiết lập, không do quy mô.
- **Exp B:** dự kiến C3call ≈ 0%, còn C3ref ≈ C0. Kết quả này **định lượng R4** và chứng minh khung: cùng mô hình, cùng mục, độ chính xác giảm theo hai đường khác nhau (thiếu bằng chứng so với nhiễu). Nếu C1 < C3ref thì tác động của nhiễu lên u vẫn còn với mã gián tiếp.
- **X1:** quy mô có làm mô hình bỏ phiếu trắng (UNKNOWN) thay vì bịa khi thiếu bằng chứng không. S3 thấy Claude trả "không xác định" thay vì đoán.

## 7. Rủi ro và cách xử lý

| Rủi ro | Xử lý |
|---|---|
| 3B chạm sàn ở C0 | Nửa số mục có k = 2; báo cáo R trên các mục giải được ở C0 |
| Đầu ra dài hoặc lặp vòng | Giới hạn `num_predict` 1024; ghi `done_reason`; báo cáo theo điều kiện |
| Chậm hơn ước tính | Trần theo pha và hạn chung; các pha thưởng bị bỏ trước |
| Máy ngủ hoặc tắt màn hình | Runner tự gọi `caffeinate`; cắm sạc; tắt Low Power Mode |
| Ollama cắt ngữ cảnh | `num_ctx = 8192` trong mọi request; so token đo với token ước tính |
| Không tất định trên Metal | `temperature = 0`, cố định seed; ghi phiên bản Ollama |
| Tác giả bộ sinh cũng là người viết giả thuyết | Dataset và prereg đóng băng trước khi chạy, kèm SHA trong `data/manifest.json` |
