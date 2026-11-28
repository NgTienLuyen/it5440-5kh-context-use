# it5440-5kh-context-use

**Đo lường việc sử dụng ngữ cảnh của mô hình ngôn ngữ lớn trên mã nguồn bằng một giao thức có kiểm soát và bằng chứng lặp lại**
*(Measuring Context Use in Code LLMs with a Controlled Protocol and Replicated Evidence)*

Kho của nhóm KHMT 2 (lớp Khoa học máy tính CH2026B) cho tiểu luận học phần **IT5440 – Nguyên lý và kỹ thuật phân tích chương trình**, học kỳ 2026.1, Đại học Bách khoa Hà Nội.
Đề tài 5-KH, Chương 13: *Mô hình ngôn ngữ lớn cho hiểu mã nguồn và phân tích chương trình*.
Giảng viên hướng dẫn: PGS. TS. Huỳnh Quyết Thắng.

---

## 1. Vấn đề

Cửa sổ ngữ cảnh của LLM ngày càng dài, nhưng đưa đúng mã vào ngữ cảnh chưa chắc mô hình đã dùng được mã đó. Khi một LLM trả lời sai câu hỏi về mã nguồn, có hai khả năng rất khác nhau:

- **Thiếu bằng chứng:** mã cần thiết không có trong ngữ cảnh. Khi đó cần truy xuất tốt hơn.
- **Không dùng được bằng chứng:** mã đã có, nhưng bị mã giống nó che lấp hoặc nằm ở vị trí bất lợi. Khi đó truy xuất thêm không giúp gì; phải thu gọn hoặc sắp xếp lại ngữ cảnh.

Phần lớn benchmark hiện nay chỉ báo cáo một con số độ chính xác, nên không phân biệt được hai trường hợp này. Nhóm tách độ chính xác thành hai thành phần:

$$\mathrm{Acc} = a \cdot u + (1 - a) \cdot g$$

trong đó:
- $a$ (**khả dụng**, *availability*): xác suất bằng chứng cần thiết có mặt trong ngữ cảnh;
- $u$ (**sử dụng**, *utilization*): độ chính xác khi bằng chứng đã có mặt;
- $g$: độ chính xác khi thiếu bằng chứng (đoán).

Giao thức đo gồm bốn phần:
- đáp án lấy bằng **thực thi mã** (không dùng LLM sinh đáp án);
- **thiết kế ghép cặp theo mục**, kiểm định chính xác (McNemar, bootstrap) có hiệu chỉnh đa so sánh;
- **phân tích gộp** giữa các lần chạy (DerSimonian–Laird);
- **tám kiểm soát hiệu lực đo V1–V8**.

| | Nguồn sai lệch | Kiểm soát |
|---|---|---|
| V1 | Nội dung độn thay đổi theo vị trí | Độn chỉ phụ thuộc mục và độ dài; kiểm tra bằng `filler_hash` |
| V2 | Bộ phân tích đầu ra chấm sai do định dạng | Chấm lại toàn bộ từ phản hồi gốc bằng bộ chấm có phiên bản và kiểm thử |
| V3 | Mô hình đoán theo tên hàm đã biết | Định danh ngẫu nhiên; lọc mục đoán được khi không có mã |
| V4 | Gold viết tay chưa đủ làm cận trên | Oracle theo vết thực thi |
| V5 | Bộ chấm chỉnh sau khi xem dữ liệu | Ghi phiên bản, chấm lại, báo cáo ảnh hưởng |
| V6 | Hiệu ứng sàn hoặc trần | Hiệu chỉnh độ khó trước khi chạy; loại lần chạy ở mức sàn khỏi phân tích gộp |
| V7 | Cắt cụt đầu ra phụ thuộc điều kiện | Đếm phản hồi chạm giới hạn; phân tích độ nhạy |
| V8 | Không tất định ở nhiệt độ 0, nhạy thứ tự trình bày | Chạy lặp; đo tỷ lệ đổi kết quả khi chỉ đổi thứ tự |

**Câu hỏi nghiên cứu**
- **RQ1 (khả dụng):** Ở cùng ngân sách token, chiến lược chọn ngữ cảnh ảnh hưởng thế nào đến độ chính xác? Độ bao phủ bằng chứng giải thích được bao nhiêu, và mô hình xử lý ra sao khi thiếu bằng chứng?
- **RQ2 (vị trí):** Khi đủ bằng chứng, độ chính xác thay đổi thế nào theo vị trí của mã cần thiết?
- **RQ3 (khối lượng nhiễu):** Nhiễu, độ dài và quy mô mô hình ảnh hưởng thế nào? Thu gọn hay sắp xếp lại ngữ cảnh có khôi phục được độ chính xác không?
- **RQ4 (hiệu lực đo):** Các nguồn sai lệch đo lớn đến đâu?

## 2. Các bài báo gốc của Đề tài 5

Giảng viên giao bốn bài làm điểm xuất phát:

| # | Bài báo | Loại | Vai trò trong đề tài |
|---|---|---|---|
| [1] | Q. Zhang và cộng sự, *A Survey on Large Language Models for Software Engineering*, [arXiv:2312.15223](https://arxiv.org/abs/2312.15223) (v2, 09/2024) | Khảo sát hệ thống | Khung phân loại tác vụ và mô hình; lập luận về rò rỉ dữ liệu đánh giá |
| [2] | A. Štorek và cộng sự, *Sense and Sensitivity: Examining the Influence of Semantic Recall on Long Context Code Understanding*, [arXiv:2505.13353](https://arxiv.org/abs/2505.13353) (v5), ACL | Thực nghiệm có đối chứng | Nền tảng trực tiếp: lexical recall và semantic recall tách rời theo vị trí; tác vụ SemTrace, được mở rộng thành SemTrace-Dep ở S1, P, S4, S5 |
| [3] | W. Lin và cộng sự, *Large Language Models at the Intersection of Software Engineering and Software Security: An Evidence-Centered Structured Survey and Research Agenda*, [arXiv:2608.21107](https://arxiv.org/abs/2608.21107) (v1, 08/2026) | Khảo sát có cấu trúc | Thang bằng chứng E1–E4 và quy trình báo cáo tối thiểu; giới hạn tuyên bố của đề tài ở mức E2 |
| [4] | S. Roychowdhury và cộng sự, *Code Comprehensor: Hierarchical Documentation and Cross-Modal Retrieval for Large Repositories*, [arXiv:2610.30016](https://arxiv.org/abs/2610.30016) (v2, 10/2026) | Hệ thống và đánh giá | Dựng ngữ cảnh cấp repository bằng đồ thị gọi hàm; cơ sở cho các chiến lược chọn ngữ cảnh ở S3 |

Các công trình đối chiếu chính: Lost in the Middle (Liu và cộng sự, TACL 2024), CRUXEval, RepoGraph, LongCodeZip, SWEzze/OCD, Trace Gadgets. Danh mục đầy đủ nằm ở phần Tài liệu tham khảo của báo cáo (`Report/`) và bài báo (`Paper_publish/`).

## 3. Thành viên

| STT | Họ và tên | MSHV | Vai trò | Phần thực hiện | Kho mã gốc |
|---|---|---|---|---|---|
| 1 | Nguyễn Tiến Luyện | 20262090M | Trưởng nhóm | S1; tổng hợp các nghiên cứu, phân tích gộp; bài báo, báo cáo; đóng gói kho này | [NgTienLuyen](https://github.com/NgTienLuyen) |
| 2 | Nguyễn Đức Thịnh | 20262442M | Thành viên | *chưa xác nhận* | |
| 3 | Nguyễn Ngọc Tuấn | 20262434M | Thành viên | S3: repository `frostline`, 13 chiến lược dựng ngữ cảnh (theo kho mã, chờ xác nhận) | [tuannt2906/code-context-benchmark](https://github.com/tuannt2906/code-context-benchmark) |
| 4 | Vũ Ngọc Vinh | 20262094M | Thành viên | S2: mã thật của thư viện toolz, DeepSeek-V4-Flash và Qwen3.6-27B | [ngocvinhvu/Principles-of-Program-Analysis](https://github.com/ngocvinhvu/Principles-of-Program-Analysis) |
| 5 | Lattana Aphixay | 20262696M | Thành viên | P và S5: chạy cục bộ trên Ollama, Qwen2.5-Coder-7B và qwen3.5-9B; tài liệu tham khảo | [infinityrbx/it5440-5kh-local-runs](https://github.com/infinityrbx/it5440-5kh-local-runs) |
| 6 | Trần Thanh Lâm | 20262440M | Thành viên | *chưa xác nhận* | |
| 7 | Nguyễn Văn Hiếu | 20262227M | Thành viên | S4: thang quy mô Qwen2.5-Coder 3B/7B/14B và lời gọi gián tiếp (theo kho mã, chờ xác nhận) | [hieunv183534/llm4code-benmark](https://github.com/hieunv183534/llm4code-benmark) |

- **Tỷ lệ đóng góp:** nhóm thống nhất sau (Phụ lục B của báo cáo).

## 4. Kết quả đạt được

### 4.1. Năm nghiên cứu và một lần chạy lặp

Các nghiên cứu do các thành viên khác nhau thực hiện độc lập, trên ba máy (RTX A2000, MacBook M2 Pro, MacBook M4 Pro) và qua các API, với tám mô hình mã nguồn mở và thương mại.

| | Dữ liệu | Mô hình | Quy mô | Kết quả chính |
|---|---|---|---|---|
| [S1](Code/S1_semtrace_dep/STUDY.md) | SemTrace-Dep tổng hợp (chuỗi 3 hàm, nhiễu cùng cấu trúc) | Qwen2.5-Coder-7B | 60 mục × 4 điều kiện, ghi trước | Không nhiễu (C0) 48,3%. Có ≈3,7K token nhiễu: đầu 27%, giữa 8%, cuối 13% |
| [P](Code/P_replication_ollama/STUDY.md) | SemTrace-Dep, chạy lặp độc lập | Qwen2.5-Coder-7B | 50 × 6 | C0 68%, C1 30/32/12%. Thu gọn theo đồ thị gọi hàm (C3) đạt 74%, ngang C0; dồn mã cần thiết ra cuối (C2) chỉ 26% |
| [S2](Code/S2_toolz_real_code/STUDY.md) | Mã thật toolz 1.0.0, đã đổi tên định danh | DeepSeek-V4-Flash, Qwen3.6-27B | 80 × 18 ô | Oracle 93,8% / 85,0%. Không có mức giữa thấp kiểu chữ U đến 32K; ưu thế nhẹ ở vị trí cuối, $E=+6{,}0$ [1,3; 10,8] đ.p.t. |
| [S3](Code/S3_repo_context_strategies/STUDY.md) | Repository `frostline` viết tay, 26K token, 64 câu hỏi L1–L5 | Claude Haiku 5.5, Sonnet 5.5 | 64 × 33 × 2, ghi trước | Chọn lọc có xếp hạng vượt cắt ngữ cảnh 33–50 đ.p.t. (Holm $p<10^{-4}$). Khi đủ bằng chứng, $u$ = 88–100% |
| [S4](Code/S4_scale_ladder_indirect_calls/STUDY.md) | SemTrace-Dep cùng lời gọi gián tiếp | Qwen2.5-Coder 3B / 7B / 14B | 880 truy vấn, ghi trước | 14B hơn 7B +42,5 [30,8; 54,2] đ.p.t. khi có nhiễu. Thiếu bằng chứng: 14B từ chối 24/40, 7B đoán sai 23/40 |
| [S5](Code/S5_fixed_filler_local/STUDY.md) | SemTrace-Dep v5, độn cố định, 4K và 16K | Qwen2.5-Coder-7B, qwen3.5-9B | 50 × 6 × 2 × 2 | qwen3.5-9B có dạng chữ U ở 16K (98/78/98%, $D=+20$ đ.p.t., $p=0{,}002$); dồn mã cần thiết ra cuối khôi phục lên 98% |

### 4.2. Trả lời câu hỏi nghiên cứu

- **RQ1:** Ở cùng ngân sách token, chọn lọc có xếp hạng vượt cắt ngữ cảnh 33–50 đ.p.t.; xếp hạng là thành phần quyết định. Dựng ngữ cảnh theo đồ thị phụ thuộc tăng độ bao phủ bằng chứng nhưng không tăng độ chính xác, vì khi đã đủ bằng chứng các mô hình lớn dùng được gần như trọn vẹn (tương quan bao phủ–độ chính xác $r$ = 0,98 / 0,96). Khi thiếu bằng chứng, mô hình 14B phần lớn từ chối, còn 7B phần lớn đoán sai.
- **RQ2:** Hiệu ứng vị trí gắn với **họ mô hình** hơn là với quy mô.
  - Họ Qwen2.5-Coder ưu ái mã ở đầu ngữ cảnh, ổn định qua năm lần chạy: $E$ gộp = −18,2 [−24,1; −12,2] đ.p.t., $I^2$ = 0%; hiệu ứng vẫn giữ ở bản 14B.
  - qwen3.5-9B chỉ có dạng chữ U khi ngữ cảnh dài 16K.
  - Hai mô hình lớn trên mã thật có ưu thế nhẹ ở vị trí cuối.
  - Đường cong chữ U của *Lost in the Middle* không phải hồ sơ vị trí phổ quát.
- **RQ3:**
  - Mã nhiễu có cấu trúc giống mã cần thiết làm mô hình 7B mất 26–53 đ.p.t., dù bằng chứng luôn có mặt.
  - **Thu gọn** ngữ cảnh về đúng các phụ thuộc cần thiết khôi phục được độ chính xác.
  - **Sắp xếp lại** chỉ có ích với mô hình có mức giữa thấp kiểu chữ U.
- **RQ4:** Bốn nguồn sai lệch đủ lớn để tạo ra hoặc che mất một hiệu ứng nếu không được kiểm soát: độn thay đổi theo vị trí, lỗi bộ phân tích đầu ra, cắt cụt đầu ra và tính không tất định. Ví dụ, sửa bộ phân tích đầu ra ở S1 làm C0 tăng từ 16/60 lên 29/60; chỉ đổi thứ tự khối mã đã làm 22–30% mục đổi kết quả (S4).

**Thông điệp chung:** một con số độ chính xác không đủ để đánh giá cách dựng ngữ cảnh. Cần biết bằng chứng có mặt hay không, mô hình có dùng được hay không, và kết quả có lặp lại khi đo lại hay không.

### 4.3. Sản phẩm

| Sản phẩm | Vị trí |
|---|---|
| Bài báo tiếng Anh, mẫu IEEE | [`Paper_publish/main_ieee.pdf`](Paper_publish/main_ieee.pdf) |
| Bài báo tiếng Anh, mẫu Springer Nature | [`Paper_publish/main_springer.pdf`](Paper_publish/main_springer.pdf) |
| Bài báo tiếng Việt | [`Paper_publish/paper_khung_vi.pdf`](Paper_publish/paper_khung_vi.pdf) |
| Báo cáo tiểu luận cuối kỳ | [`Report/BaoCaoTieuLuan_5KH_KHMT2_final.docx`](Report/BaoCaoTieuLuan_5KH_KHMT2_final.docx) |
| Slide báo cáo tiến độ lần 1 và lần 2 | [`Slide/`](Slide) |
| Mã nguồn, dữ liệu, nhật ký thô, phân tích | [`Code/`](Code) (xem [`Code/README.md`](Code/README.md)) |

**Giới hạn** (chi tiết ở Mục 6 của báo cáo):
- Mỗi ô chỉ chạy một lần; mỗi lần chạy trên chuỗi hàm tổng hợp chỉ có 40–60 mục.
- Mô hình mở đều thuộc dòng Qwen, tối đa 14B.
- Độ dài ngữ cảnh tối đa 32K.
- Tuyên bố giới hạn ở mức bằng chứng E2 (điểm chuẩn có kiểm soát).

## 5. Cấu trúc kho

| Thư mục | Nội dung |
|---|---|
| [`Code/`](Code) | Mã nguồn, dữ liệu, nhật ký thô và phân tích của S1–S5 và P; `analysis/` sinh lại bảng và hình của bài báo |
| [`Paper_references/`](Paper_references) | Tài liệu tham khảo nhóm đã dùng |
| [`Paper_publish/`](Paper_publish) | Bài báo (IEEE, Springer Nature, tiếng Việt) |
| [`Report/`](Report) | Báo cáo tiểu luận cuối kỳ |
| [`Slide/`](Slide) | Slide báo cáo tiến độ |

## 6. Tái lập nhanh

Chỉ cần Python ≥ 3.9 và thư viện chuẩn; numpy, scipy, matplotlib chỉ cần cho một số bước phân tích và vẽ hình.

```bash
cd Code
python analysis/run_all.py      # tái lập số liệu, bảng và hình của bài báo từ nhật ký thô (không gọi mô hình)

# kiểm thử các bộ chạy (91 bài)
cd S1_semtrace_dep && python -m unittest discover -s tests -t . && cd ..          # 50
cd S3_repo_context_strategies && python -m unittest discover -s tests && cd ..    # 26
cd S4_scale_ladder_indirect_calls && python -m unittest discover -s tests && cd .. # 15
```

Để chạy lại thực nghiệm có gọi mô hình, xem mục "Chạy lại" trong `STUDY.md` của từng nghiên cứu. Kho không chứa khóa API nào.
