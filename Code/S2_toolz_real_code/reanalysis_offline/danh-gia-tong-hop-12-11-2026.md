# Đánh giá tổng hợp kết quả pilot C1′-mini — 12/11/2026

> **Phạm vi.** Bản này đánh giá toàn bộ kết quả pilot trong `experiments/results/` (06–12/11/2026), cộng thêm phần đánh giá bổ sung chạy offline (không cần LLM) trong `reference-materials/hieu/offline/`.
>
> **Nguồn số liệu.** Mọi con số được tính lại từ các file `.jsonl` gốc, không chép từ báo cáo cũ. Có thể tái lập toàn bộ bằng `py -3 reference-materials/hieu/offline/run_all.py` (chỉ dùng Python stdlib, không cần model hay API).
>
> **Đọc kèm:** `experiments/results/pilot-12-11-2026.md` (báo cáo benchmark đã sửa), `experiments/README.md` (pipeline), `reference-materials/hieu/README.md` (runbook offline).

---

## Tóm tắt

1. **Hạ tầng dữ liệu là phần chắc nhất.** Có 304 mục sạch. Alpha-renaming được kiểm chứng bằng cách chạy lại, làm tỉ lệ đoán được mà không cần code giảm từ 66% xuống 5%. Thinking không lọt lần nào. Filler độc lập với layout đúng ở 480/480 bộ.
2. **Không có lost-in-the-middle, và giờ có thể khẳng định chặt hơn.** Gộp hai model × 3 độ dài, D (đầu/cuối − giữa) = +0,3pp với khoảng tin cậy 95% [−2,8; +3,7]. Khoảng tin cậy 90% nằm trong ±3,1pp, tức **đạt kiểm định tương đương TOST ±5pp**. Báo cáo 12/11 mới chỉ ghi "MDE 15–25pp".
3. **Kết luận "−12pp là artefact" chưa được chứng minh.**
   - Bản sửa 11/11 đổi hai thứ cùng lúc: filler cố định theo layout, **và** thành phần filler (82% xuống 25% số hàm toolz).
   - Hiệu ứng cũ là có hệ thống, không phải nhiễu: +12,1pp, khoảng tin cậy [+7,2; +17,4], n = 176.
   - Trên item `tail`, 108/112 câu sai trả về kết quả của `take`. Đây là dấu hiệu nhiễu từ "hàm anh em".
4. **Recency chỉ đúng một phần.** Đúng là cuối > đầu ở 10/12 ô (2 ô hòa, không phải "10/10"), trung bình +6,0pp. Nhưng phần lớn hiệu ứng đến từ k3, và harness cũ cho kết quả ngược lại.
5. **Benchmark kém nhạy vì cách xây item.**
   - Item k1 nằm ở trần: 33/40 item đúng ở cả 9 ô.
   - Độ đa dạng rất thấp: 87,5% item k1 chỉ dùng 4 hàm.
   - Truy hồi gần như tầm thường: câu hỏi gọi thẳng tên hàm, và lexical copy đạt 100%.
6. **Đã chuẩn bị sẵn thí nghiệm quyết định.**
   - Hai bundle prompt đóng băng, tổng 3.339 lời gọi, đã qua self-test và kiểm thử bằng mock. Chỉ còn chạy trên máy có API.
   - Mô phỏng power cho thấy: muốn tăng độ tin cậy thì thêm filler seed, không chạy lại cùng prompt. Đồng thời phải phân tích theo nhóm hàm.

---

## 1. Thiết kế đang được đánh giá

| Thành phần | Nội dung |
|---|---|
| Câu hỏi (Topic Card C1′-mini) | Suy giảm theo vị trí khi LLM suy luận về code Python trong ngữ cảnh dài do **định vị** (H-ret) hay do **tổng hợp** (H-agg)? |
| Dữ liệu | `toolz_final_clean`: 304 mục (176 k1 + 128 k3). Đã đổi tên hàm, mỗi mục giải đúng 3/3 ở oracle (calib bằng DeepSeek), đã lọc bằng điều kiện no-context |
| Phân tích chương trình | Trình thông dịch làm oracle; vết gọi hàm động (`sys.setprofile`) xác định các mảnh; backward slice cho setup; alpha-renaming bằng AST, kiểm chứng bằng chạy lại |
| Mô hình | DeepSeek-V4-Flash (mục tiêu) và Qwen3.6-27B. Thinking tắt tường minh, T = 0. Endpoint FPT Cloud |
| Lượt chính (12/11) | n = 40 mỗi nhóm k, 1 lần chạy mỗi ô. Độ dài oracle/4k/16k/32k. Bố cục k1: start/middle/end; k3: cluster_start/middle/end/spread. Chỉ tác vụ `semantic` |
| Harness cũ (11/11, 21:43–22:22) | `main16k_r1..r3`: DeepSeek, 16k, 304 mục, semantic + rtt, 3 lần chạy với prompt giống hệt |

---

## 2. Kết quả hiện đạt được

### 2.1 Hạ tầng và kiểm soát độ hợp lệ

| Kiểm tra | Kết quả |
|---|---|
| Lỗi API / thinking lọt / thiếu dòng `ANSWER:` | 0 / 0 / 0 trên 1.840 bản ghi |
| Filler độc lập với layout (`filler_hash`) | 0 vi phạm / 480 bộ item × độ dài × model |
| Cùng tập item cho mọi model × độ dài | Đúng (80 item) |
| Số token thật (DeepSeek, trung bình) | 4k: 3.995 · 16k: 15.390 · 32k: 30.629 |
| Số token thật (Qwen, trung bình) | 4k: 4.186 · 16k: 15.873 · 32k: 31.504 |
| Alpha-renaming kiểm chứng bằng chạy lại | 497/503 mục giữ nguyên đáp án và mảnh lõi |
| Đoán được mà không cần code | 66% (tên gốc) → **5%** (25/497 sau khi đổi tên) |

### 2.2 Benchmark đã sửa: accuracy theo ô (%, n = 40)

**DeepSeek-V4-Flash** (oracle: k1 100%, k3 87,5%)

| Độ dài | k1 start | k1 middle | k1 end | k3 c_start | k3 c_middle | k3 c_end | k3 spread |
|---|---|---|---|---|---|---|---|
| 4k | 90,0 | 92,5 | 97,5 | 72,5 | 72,5 | 80,0 | 82,5 |
| 16k | 92,5 | 92,5 | 92,5 | 75,0 | 72,5 | 87,5 | 77,5 |
| 32k | 90,0 | 95,0 | 95,0 | 70,0 | 80,0 | 82,5 | 82,5 |

**Qwen3.6-27B** (oracle: k1 100%, k3 70,0%)

| Độ dài | k1 start | k1 middle | k1 end | k3 c_start | k3 c_middle | k3 c_end | k3 spread |
|---|---|---|---|---|---|---|---|
| 4k | 95,0 | 90,0 | 95,0 | 60,0 | 72,5 | 72,5 | 67,5 |
| 16k | 90,0 | 90,0 | 92,5 | 65,0 | 72,5 | 70,0 | 52,5 |
| 32k | 87,5 | 87,5 | 92,5 | 62,5 | 65,0 | 65,0 | 62,5 |

Kiểm định McNemar chính xác từng ô: chỉ 2/42 phép so sánh có p < 0,05.
- DeepSeek 16k, cluster_end so với cluster_middle: p = 0,03.
- Qwen 16k, spread so với cluster_middle: p = 0,01.

Con số này đúng bằng mức kỳ vọng do ngẫu nhiên (~2/42).

### 2.3 Phân tích gộp

Gộp 2 model × 3 độ dài. Khoảng tin cậy tính bằng cluster bootstrap theo item, p bằng sign-flip permutation, và kiểm định tương đương TOST với biên ±5pp.

| Phép so sánh | Ước lượng | CI 95% | p | TOST ±5pp |
|---|---|---|---|---|
| **LITM D = đầu/cuối − giữa** | **+0,31pp** | [−2,81; +3,65] | 0,90 | **Đạt** (CI 90% [−2,29; +3,12]) |
| start − middle | −2,71pp | [−7,29; +1,87] | 0,30 | Không đạt (cần biên 6,5) |
| end − start (recency) | +6,04pp | [+1,46; +10,83] | 0,019 | — |
| end − middle | +3,33pp | [0,00; +6,88] | 0,083 | — |
| k1: end − start | +3,33pp | [−1,67; +9,17] | 0,32 | — |
| k3: cluster_end − cluster_start | +8,75pp | [+0,83; +16,67] | 0,043 | — |
| k3: spread − cluster_middle | −1,67pp | [−6,25; +3,33] | 0,61 | — |

Tách theo model, LITM D:
- DeepSeek: +1,25pp [−3,75; +6,25].
- Qwen: −0,62pp [−5,21; +3,75].

**Đọc kết quả:**
- Không có chỗ lõm ở giữa. Với dữ liệu đã có, có thể viết "loại trừ hiệu ứng lớn hơn ~3pp".
- Thứ tự quan sát được là start ≤ middle ≤ end: tăng dần về phía câu hỏi, không có hình chữ U.

### 2.4 Oracle và độ phạt do ngữ cảnh

| Model | k | Oracle (Wilson 95%) | Có ngữ cảnh (TB 9 ô) | Độ phạt |
|---|---|---|---|---|
| DeepSeek | k1 | 100,0 [91,2; 100,0] | 93,1 | +6,9pp |
| DeepSeek | k3 | 87,5 [73,9; 94,5] | 77,9 | +9,6pp |
| Qwen | k1 | 100,0 [91,2; 100,0] | 91,1 | +8,9pp |
| Qwen | k3 | 70,0 [54,6; 81,9] | 65,6 | +4,4pp |

- Độ phạt do ngữ cảnh tương đương nhau ở k1 và k3 (4–10pp). Không có tương tác k × ngữ cảnh nhất quán.
- Vì vậy kết luận "khoảng cách k1→k3 chủ yếu do độ khó nội tại của item" là **đúng**.

### 2.5 Các pilot trước

| Pilot | Kết quả chính | Ghi chú |
|---|---|---|
| G1 (06/11), toolz tên gốc | 77/116 mục đoán được mà không cần code; lexical 1,00; không tất định tới 0,2 mỗi ô | Dẫn tới đổi tên và chuỗi ghép |
| A + C (06/11) | Đoán được còn 5%; oracle k3 chỉ 0,10 (sàn) | Dẫn tới bước calib độ giải được và bộ sinh EASY |
| So sánh (09/11), **harness cũ** | DeepSeek SemTrace-4 ở 32k: start 0,63 / middle 0,23 / end 0,77, D = +0,47 [+0,28; +0,63]. Toolz 16k: D = +0,12 [+0,01; +0,25]. Gemma toolz 16k: D = +0,31 | Chưa chạy lại trên harness mới. Gemma tái lập [2] thất bại (50% so với 12,25%) |
| Pilot Ruby (10–11/11), qwen2.5-coder 7B chạy local, SemTrace-Dep tổng hợp, CoT, ~3,7k token, n = 50 | C0 68%; C1 ở p = 0 / 0,5 / 1 lần lượt 30 / 32 / **12**%; C2 26%; **C3 (bao đóng call graph) 74%**, so với C1@0,5 có 24/3, p = 5·10⁻⁵ | Vị trí *cuối* tệ nhất, ngược với recency. C3 đúng gần tuyệt đối vì code tổng hợp không có lời gọi gián tiếp. 32/300 câu trả lời không parse được |

---

## 3. Vì sao chỉ số chưa tốt

"Chưa tốt" ở đây không có nghĩa là model yếu. Vấn đề là benchmark **không phân biệt được các điều kiện**: phần lớn ô nằm ở trần, nên không đo được hiệu ứng nào. Các lý do dưới đây xếp theo mức ảnh hưởng.

### 3.1 Bản "sửa lỗi" đổi hai biến cùng lúc (quan trọng nhất)

| | Harness cũ (`main16k_r*`) | Harness mới (`main_*`) |
|---|---|---|
| Filler cố định theo layout | Không (304/304 item có filler khác nhau giữa các layout) | Có |
| Tỉ lệ hàm toolz trong filler (16k) | **82%** (toàn bộ 104 hàm + ~22 hàm stdlib) | **24–25%** (trộn ngẫu nhiên) |
| Khối thư viện chiếm bao nhiêu ký tự (16k) | ~62% (38.436 ký tự ≈ 9,9k token) | — |
| `take` có trong ngữ cảnh của item `tail` | Luôn có | Ước tính 5% (4k) / 12% (16k) / 22% (32k) |

**Hiệu ứng ở harness cũ là có hệ thống.** Tính trên trung bình 3 lần chạy của từng item, bootstrap theo item:

| Phép so sánh (harness cũ) | Ước lượng | CI 95% | p |
|---|---|---|---|
| k1 start − middle | **+12,12pp** | [+7,20; +17,42] | 0,0002 |
| k1 end − start | −7,58pp | [−12,88; −2,46] | 0,008 |
| k1 end − middle | +4,55pp | [−0,19; +9,47] | 0,08 |
| k3 cluster_start − cluster_middle | −4,17pp | [−10,68; +2,08] | 0,23 |

Seed ngẫu nhiên riêng cho từng item chỉ tạo nhiễu có trung bình bằng 0. Khoảng tin cậy bootstrap theo item đã tính phần nhiễu đó, nhưng vẫn loại trừ 0. Vì vậy **không thể quy hiệu ứng này cho "lỗi RNG theo layout"**.

**Lỗi ở harness cũ là thay hàm anh em.** Ký hiệu `as_X` nghĩa là mô hình trả về kết quả của hàm X:

| Hàm | Vị trí | Harness cũ: sai/tổng (3 lần chạy) | Kiểu lỗi | Mới DeepSeek | Mới Qwen |
|---|---|---|---|---|---|
| `tail` | start | 10/90 | as_take 7 | 0/18 | 0/18 |
| `tail` | middle | 47/90 | **as_take 46** | 3/18 | 0/18 |
| `tail` | end | 55/90 | **as_take 55** | 3/18 | 1/18 |
| `drop` | start / middle / end | 20 / 34 / 12 trên 195 | chủ yếu lệch một phần tử (other) | 7 / 2 / 0 trên 51 | 5 / 9 / 4 trên 51 |
| `take` | mọi vị trí | 0 | — | 0 | 0 |

**Giả thuyết hợp lý hơn: nhiễu từ hàm anh em đứng trước needle.**
- Nếu harness cũ xếp khối thư viện lên trước (docstring của `build_contexts.py` mô tả đúng như vậy), thì `take` đứng *trước* `tail` với tỉ lệ khoảng 0% ở start, ~80% ở middle và 100% ở end.
- Tỉ lệ lỗi quan sát được là 10 : 47 : 55, khớp định tính với dự đoán đó.
- Code cũ không còn, nên thứ tự này **chưa kiểm chứng** được trực tiếp.

**Hệ quả:** Kết quả SemTrace +0,47 (09/11) cũng chạy trên harness cũ, giàu hàm thư viện, nên cũng chưa được xác nhận.

### 3.2 Trần do cách chọn item

| Model | k | Luôn đúng ở 9 ô | Luôn sai | Item còn thông tin |
|---|---|---|---|---|
| DeepSeek | k1 | 33/40 | 0 | **7** |
| DeepSeek | k3 | 17/40 | 2 | 21 |
| Qwen | k1 | 33/40 | 0 | **7** |
| Qwen | k3 | 15/40 | 5 | 20 |

- Lọc theo "oracle đúng 3/3" và dùng bộ sinh EASY khiến oracle k1 đạt 100%. Vì vậy chỉ ~7 item k1 mỗi model còn có thể dao động theo vị trí.
- Item được chọn theo calib của DeepSeek, nên thiên vị DeepSeek. Qwen chưa phải "positive control" theo đúng nghĩa.

### 3.3 Độ đa dạng thấp (pseudo-replication)

| Tập | Số item | Số hàm / tổ hợp khác nhau | 4 hàm đầu chiếm |
|---|---|---|---|
| 304 mục, k1 | 176 | 23 hàm | **87,5%** (drop 65, tail 31, take 29, unique 29) |
| 304 mục, k3 | 128 | 23 tổ hợp, 14 hàm | 37,5% |
| Lượt chính, k1 | 40 | 9 hàm | 87,5% (drop 17, unique 8, tail 6, take 4) |
| Lượt chính, k3 | 40 | 17 tổ hợp | 45% |

- Có 277/304 mục là chuỗi tổng hợp và chỉ 27 mục từ doctest.
- Tương quan độ khó item giữa hai model: r = 0,70 (k1) và 0,40 (k3).
- Thực chất benchmark đang đo "cắt list theo hướng nào" hơn là "hiểu code".

### 3.4 Truy hồi quá dễ

- Câu hỏi gọi thẳng `fn_NNN(...)`, nên chỉ cần khớp tên là tìm được needle.
- Ở harness mới, needle `fn_NNN` nổi bật giữa ~75% code stdlib mang tên thật.
- Lexical copy đạt 100% kể cả ở 64k.
- Độ dài 4k–32k chỉ là phần nhỏ so với cửa sổ ngữ cảnh của các model này. Hiệu ứng vị trí thường chỉ xuất hiện khi truy hồi khó: có distractor giống needle, hoặc không có khóa khớp chính xác.

### 3.5 Đo lường và power

- Mỗi ô chỉ chạy 1 lần.
- Ở T = 0, cùng một prompt vẫn đổi đúng/sai qua 3 lần chạy ở **6,3%** prompt `semantic` (66/1.040) và **11,9%** prompt `rtt` (61/512).
- Khi n = 40, McNemar từng ô có power rất thấp (xem 4.2). Báo cáo 12/11 không làm phân tích gộp.
- File `main16k_r1` và `r2` có bản ghi trùng (88 và 296 khóa). Phải khử trùng trước khi phân tích; `reference-materials/hieu/offline/common.py` đã làm việc này.

### 3.6 Câu hỏi gốc chưa được kiểm tra, và sai sót trong báo cáo

- Lượt chính chỉ chạy `semantic`. Lexical chạm trần và RTT không được chạy, nên **H-ret/H-agg, câu hỏi lõi của Topic Card, chưa có dữ liệu**.
- Đếm lại recency: có **12 ô** (2 model × 3 độ dài × 2 nhóm k): 10 ô dương, 2 ô hòa, 0 ô âm.
  - Trung bình trên cả 12 ô là **+6,04pp**. Con số +7,25pp chỉ là trung bình của 10 ô dương.
  - Câu "10/10 ô, ~+7pp" trong báo cáo 12/11 cần sửa.
- Recency không bền giữa các harness và model: harness cũ cho end − start = −7,6pp, còn pilot Ruby thấy vị trí cuối là tệ nhất. Không nên đưa recency lên làm phát hiện chính.

---

## 4. Đánh giá bổ sung chạy offline (không cần LLM)

### 4.1 Bộ script

Thư mục `reference-materials/hieu/offline/` chỉ dùng Python stdlib. Chạy toàn bộ bằng `py -3 reference-materials/hieu/offline/run_all.py`, mất khoảng 40 giây.

| Bước | Script | Đầu ra |
|---|---|---|
| 1 | `reanalyze.py`: tái phân tích (mục 2–3 của bản này) | `reference-materials/hieu/results/reanalysis.json` |
| 2 | `power_sim.py`: power/MDE cho các thiết kế | `reference-materials/hieu/results/power.json` |
| 3 | `bundle.py build`: dựng và đóng băng prompt, kèm self-test | `reference-materials/hieu/bundles/<tên>/` |
| 4 | `run_bundle.py --dry-run`: dựng lại prompt và đối chiếu sha1 | 0 lệch trên 3.339 prompt |
| 5 | `bundle.py mock` + `analyze`: mock model có hiệu ứng biết trước | `reference-materials/hieu/bundles/<tên>/mock/` |

### 4.2 Mô phỏng power / MDE

Độ khó item lấy từ các lượt chính. Hiệu ứng thật được cài trên thang logit: P(đúng | middle) = expit(θᵢ − β). Mỗi kịch bản chạy 1.000 lần mô phỏng.

**S1. Thiết kế hiện tại** (40 item mỗi k, 2 model × 3 độ dài, 1 lần chạy)

| k | β (logit) | Hiệu ứng thể hiện ra | Power khi gộp | Power McNemar từng ô |
|---|---|---|---|---|
| k1 (acc TB 0,88) | 0,5 | 4,2pp | 0,36 | 0,04 |
| k1 | 1,0 | 9,6pp | 0,93 | **0,15** |
| k1 | 2,0 | 25,1pp | 1,00 | 0,78 |
| k3 (acc TB 0,70) | 0,5 | 5,9pp | 0,47 | 0,06 |
| k3 | 1,0 | 12,4pp | 0,97 | 0,23 |

Kết luận: vì item ở trần, một hiệu ứng thật 1 logit chỉ hiện ra ~10pp. Kiểm định từng ô bỏ sót 85% số lần, nên phải phân tích gộp.

**S2. Ablation k1** (176 item, 1 model, 16k)

| Kịch bản | Hiệu ứng | Power |
|---|---|---|
| Đồng đều, β = 0,5 | 4,3pp | 0,30 |
| Đồng đều, β = 1,0 | 9,8pp | 0,84 |
| Chỉ ~18% item kiểu `tail` có hiệu ứng (β = 2,17, như harness cũ), phân tích gộp 176 item | 6,0pp | **0,36** |
| Như trên, phân tích riêng nhóm đó (n = 31) | 29,2pp | **0,88** |
| β = 0,5, chạy lại cùng prompt 3 lần | 4,4pp | 0,26 |
| β = 0,5, **3 filler seed** | 4,4pp | **0,66** |

**S3. Bỏ trần** (độ chính xác item ~ Beta(3,5; 1,5), trung bình 0,70; n = 176)

| β | Hiệu ứng | Power |
|---|---|---|
| 0,25 | 4,3pp | 0,18 |
| 0,5 | **8,7pp** (so với 4,3pp khi ở trần) | 0,56 |
| 1,0 | 18,1pp | 0,98 |

**S4. TOST khi không có hiệu ứng** (so sánh start − middle)

| Thiết kế | P(đạt ±3pp) | P(đạt ±5pp) |
|---|---|---|
| Hiện tại: 80 item × 2 model × 3 độ dài | 0,02 | 0,61 |
| Ablation: 176 item, 1 seed | 0,00 | 0,08 |
| Ablation: 176 item, 3 filler seed | 0,12 | **0,81** |

**S5. Chạy lại SemTrace** (30 item mỗi loại, 2 độ dài, độ chính xác nền ~0,7): β = 0,5 → power 0,27; β = 1,0 → 0,73; β = 2,0 → 1,00.

**Hệ quả cho thiết kế:**
1. Muốn tăng độ tin cậy thì **thêm filler seed**. Chạy lại cùng prompt gần như không giúp gì.
2. **Khai báo trước phân tích theo nhóm** slice family (take/drop/tail).
3. **Bỏ trần**: cùng một hiệu ứng logit sẽ hiện ra lớn gấp khoảng 2 lần.
4. SemTrace với n = 30 cho khoảng tin cậy rộng (±20pp); nên tăng lên 60.

### 4.3 Bundle prompt đóng băng (sẵn sàng chạy trên máy có API)

| Bundle | Nội dung | Số lời gọi | Token đầu vào (ước tính) |
|---|---|---|---|
| `ablation_k1_16k` | 176 item k1 × start/middle/end × 5 điều kiện, 16k | 2.559 | 40,8M |
| `semtrace_16k32k` | 60 item SemTrace (2 và 4 chữ số) × {mixed, libblock} × 16k/32k, cộng oracle | 780 | 17,3M |

Để so sánh: một lượt `main16k` cũ có 1.552 lời gọi và chạy khoảng 16 phút với 4 worker.

**Các điều kiện của bundle ablation:**

| Điều kiện | Mô tả | Số item |
|---|---|---|
| `mixed` | Harness hiện tại. Self-test xác nhận prompt **trùng từng byte** với `ContextBuilder` | 176 |
| `libblock` | Mô phỏng harness cũ: toàn bộ 104 hàm toolz xếp thành một khối ở đầu, sau đó là stdlib | 176 |
| `nosib` | Như `mixed`, nhưng loại bỏ các hàm anh em của needle | 167 |
| `sib_before` | Như `nosib`, cộng khối hàm anh em đặt ngay **trước** needle | 167 |
| `sib_after` | Như `nosib`, cộng khối hàm anh em đặt ngay **sau** needle | 167 |

- Ba điều kiện `nosib`, `sib_before`, `sib_after` dùng **cùng một filler** (cặp tối thiểu). 9 item không có hàm anh em nên không chạy ba điều kiện này.
- Hàm anh em được chọn bằng phân tích tĩnh: độ tương tự chuỗi token đã chuẩn hóa, ưu tiên cùng chữ ký, ngưỡng ≥ 0,5, lấy 3 hàm đứng đầu.
  - `drop → take, take_nth, nth` (65 item)
  - `tail → nth, take, drop` (31)
  - `take → drop, take_nth, nth` (29)
  - `unique → isdistinct` (29)
- Mọi self-test đều đạt:
  - dựng lại prompt từ snapshot 100%;
  - `mixed` trùng harness hiện tại (0 lệch);
  - filler giống nhau giữa các layout;
  - cặp tối thiểu đúng;
  - vị trí hàm anh em đúng;
  - không có tên hàm thư viện nào bị trùng.
  Tên `main` trùng giữa `calendar.py` và `tarfile.py` trong stdlib là vô hại, và harness hiện tại cũng có. Token ước tính bằng 0,986–0,998 lần độ dài mục tiêu.
- Prompt được dựng bằng stdlib của Python 3.15.2 trên máy này, nên chỉ so sánh **trong cùng bundle**. Điều kiện `mixed` đóng vai bản tái lập harness hiện tại ngay trong bundle.

### 4.4 Kiểm thử pipeline bằng mock model

Mock trả lời đúng với xác suất expit(θ_item + hiệu ứng cài đặt), trong đó độ chính xác nền trung bình là 0,9.

| Mock | Hiệu ứng cài | Phân tích tìm lại được |
|---|---|---|
| `null` | Không có | Không có phép so sánh chính nào có p < 0,05. `libblock − mixed` = −0,4pp (đạt TOST). D(`nosib`) = +5,7pp, p = 0,051: suýt dương tính giả, nhắc rằng phải khai báo trước phép so sánh chính |
| `position` | middle −1,0 logit ở mọi điều kiện | D > 0 ở cả 5 điều kiện (+9,7 tới +21,6pp, p ≤ 0,006). `libblock − mixed` ≈ 0 (đạt TOST). D(`libblock`) − D(`mixed`) = +0,3pp |
| `sibling` | −2,0 logit khi có hàm anh em đứng **trước** needle | `sib_before − nosib` = **−25,8pp** [−30,5; −21,0]. `sib_after − nosib` = −1,4pp (đạt TOST). `libblock`: start 89,2 / middle 66,5 / end 63,1 (D = +9,7pp, p = 0,012). `mixed`: D = +0,6pp |

**Nhận xét:**
- Phần phân tích tìm lại đúng các hiệu ứng đã cài.
- Chỉ riêng cơ chế "anh em đứng trước", khi kết hợp với cách xếp khối thư viện lên đầu, đã **đủ để tạo ra** hình dạng "start tốt, middle/end kém" của harness cũ, trong khi `mixed` gần như phẳng.
- Đây là **mô phỏng**: nó cho thấy cơ chế này đủ để giải thích hiện tượng, không chứng minh DeepSeek thực sự hoạt động như vậy.
- Mock SemTrace (cài middle −1,5 logit chỉ ở 32k): ở 32k, D = +23 tới +38pp (p ≤ 0,033). Ở 16k có một dương tính giả (libblock, 2 chữ số: +21,7pp, p = 0,046). Đây là thêm bằng chứng rằng n = 30 quá nhỏ.

---

## 5. Hướng đi và kế hoạch

### 5.1 Thứ tự ưu tiên

1. **Chạy hai bundle trên máy có API** (khoảng 3,3 nghìn lời gọi). Lệnh nằm ở mục 5.4. Đây là thí nghiệm quyết định cho luận điểm "artefact".
2. **Nếu kết quả null và muốn kết luận "tương đương":** dựng thêm filler seed 1 và 2 cho bundle ablation (`--filler-seed 1|2`), rồi phân tích gộp.
3. **Thao tác nhiễu có kiểm soát, kết hợp RTT.** Đây là hướng khoa học hứa hẹn nhất.
   - Nếu chép đúng thân `tail` mà vẫn trả lời như `take`, đó là lỗi tổng hợp (H-agg).
   - Nếu chép xong thì hết lỗi, đó là lỗi định vị (H-ret).
4. **Bỏ trần và tăng đa dạng.** Chọn item theo dải độ khó (oracle đúng 1–2/3; đã có dữ liệu calib trong `toolz_easy_anon_oracle_r*`). Giới hạn số item mỗi hàm. Thêm more-itertools hoặc boltons.
5. **Thống kê.** Dùng mô hình gộp (cluster bootstrap hoặc GLMM với hàm là random effect), TOST với biên khai báo trước, và báo cáo theo từng hàm.
6. **Sửa báo cáo 12/11:**
   - "10/10" → "10/12 (2 ô hòa), +6,0pp";
   - ghi recency là kết quả thăm dò;
   - dùng kết quả TOST mục 2.3;
   - **chưa viết "artefact"** trước khi có kết quả ablation.

### 5.2 Phép so sánh chính (khai báo trước) và cách đọc kết quả ablation

Ba phép so sánh chính:
1. D(`libblock`) − D(`mixed`) trên nhóm slice family.
2. `sib_before − nosib` trên nhóm slice family.
3. `sib_before − sib_after`.

Mọi phép so sánh khác chỉ mang tính thăm dò.

| Kết quả | Kết luận cho bài báo |
|---|---|
| `libblock` có D > 0, `sib_before` < `nosib`, `sib_after` ≈ `nosib` | Con −12pp do **nhiễu từ hàm anh em đứng trước** needle. Câu chuyện "interference" mạnh hơn nhiều so với "lỗi RNG" |
| `libblock` có D ≈ 0 và `sib_*` ≈ `nosib` (đạt TOST) | Thành phần filler không giải thích được con −12pp. Giả thuyết artefact còn đứng, nhưng cơ chế chưa rõ |
| D > 0 ở mọi điều kiện, kể cả `mixed` | Có hiệu ứng vị trí thật trên bộ 176 item. Cần xem lại vì sao lượt chính 12/11 (n = 40) không thấy |

### 5.3 Lịch đến hạn 30/11

| Thời gian | Việc |
|---|---|
| 13–15/11 | Chạy hai bundle trên máy có API, phân tích trên máy này |
| 16–18/11 | Chốt câu chuyện theo bảng 5.2 |
| 19–24/11 | Thêm filler seed, **hoặc** thao tác nhiễu + RTT, **hoặc** bộ item theo dải độ khó (chọn một) |
| 25–30/11 | Viết bài, vẽ hình, chuẩn bị slide; để dự phòng 1–2 ngày |

### 5.4 Việc cần người có API

```bash
.venv/bin/python reference-materials/hieu/offline/run_bundle.py --bundle reference-materials/hieu/bundles/ablation_k1_16k --model DeepSeek-V4-Flash --workers 4
.venv/bin/python reference-materials/hieu/offline/run_bundle.py --bundle reference-materials/hieu/bundles/semtrace_16k32k --model DeepSeek-V4-Flash --workers 4
```

- Lệnh có thể resume: chạy lại sẽ bỏ qua job đã xong.
- Có thể chia việc bằng `--shard 1/3`, `2/3`, `3/3`.
- Prompt được dựng lại từ snapshot và đối chiếu sha1 trước khi gọi.
- Gửi lại các file `results_*.jsonl`, rồi phân tích trên máy này:

```bash
py -3 reference-materials/hieu/offline/bundle.py analyze --bundle reference-materials/hieu/bundles/ablation_k1_16k --results reference-materials/hieu/bundles/ablation_k1_16k/results_DeepSeek-V4-Flash.jsonl
```

---

## 6. Giới hạn của bản đánh giá này

- **Code của harness cũ không còn.** Điều kiện `libblock` là bản dựng lại dựa trên docstring ("library units first"), không chắc trùng với harness cũ. Vì vậy giả thuyết "anh em đứng trước" mới khớp định tính với dữ liệu cũ, chưa được kiểm chứng.
- **Mock chỉ là mô phỏng.** Nó cho thấy cơ chế đủ để giải thích hiện tượng, không chứng minh model thật hoạt động như vậy.
- **Giả định của mô phỏng power:** hiệu ứng cộng trên thang logit; độ khó item ước lượng từ 80 item, có co về trung bình (s + 0,5)/(n + 1); lần chạy lại cùng prompt lật với xác suất 3,2% mỗi lần (suy từ 6,3% qua 3 lần chạy); filler seed được coi là độc lập (cận trên của lợi ích).
- **Phạm vi kết luận:** một thư viện (toolz), Python, mức hàm, ngữ cảnh tĩnh, 2 model (DeepSeek-V4-Flash, Qwen3.6-27B), thinking tắt.
- `bundle.py analyze` in ra nhiều phép so sánh. Kết quả p < 0,05 đơn lẻ ngoài ba phép so sánh chính cần đọc như kết quả thăm dò.

---

## Phụ lục: file và lệnh tái lập

| Loại | Đường dẫn |
|---|---|
| Dữ liệu | `experiments/data/toolz_final_clean_{items.jsonl, units.json, mapping.json}` |
| Kết quả harness mới | `experiments/results/main_{ds,qw}_{0,4k,16k,32k}.jsonl`, `main_qw_16k_bf.jsonl` |
| Kết quả harness cũ | `experiments/results/main16k_r{1,2,3}.jsonl` |
| Pilot so sánh 09/11 | `experiments/results/compare_{deepseek,gemma}.jsonl` |
| Pilot Ruby | `reference-materials/ruby/extracted/pilot/REPORT.md` |
| Script offline | `reference-materials/hieu/offline/{common, reanalyze, power_sim, bundle, run_bundle, run_all}.py` |
| Runbook | `reference-materials/hieu/README.md` |
| Đầu ra offline | `reference-materials/hieu/results/{reanalysis, power}.json` |
| Bundle | `reference-materials/hieu/bundles/{ablation_k1_16k, semtrace_16k32k}/{jobs.jsonl, units_snapshot.json, manifest.json}` |
| Mock (có thể tạo lại, đã gitignore) | `reference-materials/hieu/bundles/*/mock/` |

Tái lập toàn bộ phần offline:

```bash
py -3 reference-materials/hieu/offline/run_all.py
```
