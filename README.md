# it5440-5kh-context-use

**Đo lường việc sử dụng ngữ cảnh của mô hình ngôn ngữ lớn trên mã nguồn bằng một giao thức có kiểm soát và bằng chứng lặp lại**
*(Measuring Context Use in Code LLMs with a Controlled Protocol and Replicated Evidence)*

Kho của nhóm KHMT 2 (lớp Khoa học máy tính CH2026B) cho tiểu luận học phần **IT5440 – Nguyên lý và kỹ thuật phân tích chương trình**, học kỳ 2026.1, Đại học Bách khoa Hà Nội.
Đề tài 5-KH, Chương 13: *Mô hình ngôn ngữ lớn cho hiểu mã nguồn và phân tích chương trình*.
Giảng viên hướng dẫn: PGS. TS. Huỳnh Quyết Thắng.

**Đọc nhanh:** [báo cáo tiểu luận (PDF)](Report/BaoCaoTieuLuan_5KH_KHMT2_final.pdf) · [slide bảo vệ (PDF)](Slide/Slide_BaoVe_IT5440_5KH_KHMT2_BanMoi.pdf) · [bài báo IEEE](Paper_publish/main_ieee.pdf) · [bản hội nghị](Paper_publish/main_conference_ieee.pdf) · [bảng bằng chứng](Evidence/README.md) · [trả lời góp ý](REVIEW_RESPONSE.md) · [thư giải trình lần 2 (PDF)](Report/GiaiTrinh_Lan2_5KH_KHMT2.pdf) · [cài đặt](INSTALL.md) · [tái lập](REPRODUCE.md)

**Bản nộp cuối:** tag `IT5440-FINAL-20261223` (gắn ngày 24/12/2026). Bản nộp lần 2: tag `IT5440-R3-20261220`.

Bản lưu trữ v1.0 của mã, dữ liệu và nhật ký (thư mục `Code/`, README, LICENSE; commit `ae7edb5`, ngày 20/12/2026) trên Zenodo: [doi.org/10.5281/zenodo.25443389](https://doi.org/10.5281/zenodo.25443389). Bản đó có trước lần sửa kết luận về câu L4 ngày 23/12/2026; kho này là bản mới hơn.

---

## 1. Vấn đề

Cửa sổ ngữ cảnh của LLM ngày càng dài, nhưng đưa đúng mã vào ngữ cảnh chưa chắc mô hình đã dùng được mã đó. Khi một LLM trả lời sai câu hỏi về mã nguồn, có hai khả năng rất khác nhau:

- **Thiếu bằng chứng:** mã cần thiết không có trong ngữ cảnh. Khi đó cần truy xuất tốt hơn.
- **Không dùng được bằng chứng:** mã đã có, nhưng bị mã giống nó che lấp hoặc nằm ở vị trí bất lợi. Khi đó truy xuất thêm không giúp gì; phải thu gọn hoặc sắp xếp lại ngữ cảnh.

Phần lớn benchmark hiện nay chỉ báo cáo một con số độ chính xác, nên không phân biệt được hai trường hợp này. Nhóm tách độ chính xác thành hai thành phần bằng **công thức xác suất toàn phần**:

$$\mathrm{Acc} = a \cdot u + (1 - a) \cdot g$$

trong đó:
- $a$ (**khả dụng**, *availability*): xác suất bằng chứng cần thiết có mặt trong ngữ cảnh;
- $u$ (**sử dụng**, *utilization*): độ chính xác khi bằng chứng đã có mặt;
- $g$: độ chính xác khi thiếu bằng chứng (đoán).

### 1.1. Công thức được dựng từ đâu

**Đối tượng.** Mỗi mục đánh giá gồm:
- một câu hỏi $q$ về hành vi của mã, ví dụ "hàm `f(42)` trả về gì?";
- đáp án $y$, lấy bằng cách **chạy mã thật**;
- tập đơn vị mã cần thiết $\mathcal{S}$, gồm các hàm và lớp mà lần thực thi thực sự đi qua, xác định bằng **vết thực thi** (ở S3, định nghĩa chính là gold viết tay; gold theo vết dùng để đối chiếu; không tập nào mặc nhiên là "đủ để trả lời", xem mục 1.5).

Một bộ dựng ngữ cảnh $c$ chọn mã từ cơ sở mã $K$ theo câu hỏi $q$ và ngân sách token $B$, rồi đưa ngữ cảnh đó cho mô hình trả lời.

**Hai biến cố.** Với mỗi lần hỏi, xét:
- $V$: mọi đơn vị trong $\mathcal{S}$ **có mặt đầy đủ** trong ngữ cảnh ("đủ bằng chứng"); $\neg V$ là trường hợp ngược lại;
- $C$: mô hình **trả lời đúng** $y$.

**Áp dụng xác suất toàn phần.** Hai biến cố $V$ và $\neg V$ xung khắc và hợp lại thành toàn bộ không gian (một hệ đầy đủ), nên với bất kỳ biến cố $C$ nào:

$$P(C) = P(C \mid V) \cdot P(V) + P(C \mid \neg V) \cdot P(\neg V)$$

Đặt tên cho từng đại lượng:

| Ký hiệu | Định nghĩa | Ý nghĩa | Ai quyết định |
|---|---|---|---|
| $\mathrm{Acc}(c)$ | $P(C)$ | Độ chính xác chung, con số benchmark thường báo cáo | Cả hệ thống |
| $a(c)$ | $P(V)$ | **Khả dụng**: tỷ lệ câu hỏi có đủ bằng chứng trong ngữ cảnh | Bộ dựng ngữ cảnh (truy xuất, chọn lọc, cắt) |
| $u(c)$ | $P(C \mid V)$ | **Sử dụng**: độ chính xác khi bằng chứng đã có đủ | Mô hình và cách trình bày ngữ cảnh (vị trí, nhiễu, độ dài) |
| $g(c)$ | $P(C \mid \neg V)$ | Độ chính xác khi thiếu bằng chứng: đoán đúng, hoặc tự suy ra được | Mô hình và độ khó của câu hỏi |

Thay $P(\neg V) = 1 - a$ vào là được $\mathrm{Acc} = a \cdot u + (1-a) \cdot g$.

**Đây là một đẳng thức, không phải một định luật hay một mô hình.** Công thức luôn đúng và không giả định $u$, $g$ độc lập với $a$. Giá trị của nó nằm ở chỗ cho phép **gán mỗi thao tác cho đúng thành phần mà thao tác đó tác động**:

| Thao tác trên ngữ cảnh | Thành phần bị tác động |
|---|---|
| Chọn lọc (BM25, đồ thị phụ thuộc), cắt ngữ cảnh, ngân sách token | $a$ |
| Vị trí của mã cần thiết, khối lượng mã gây nhiễu, độ dài ngữ cảnh, quy mô mô hình | $u$ |
| Thu gọn về bao đóng phụ thuộc | giữ $a$, giảm nhiễu nên tăng $u$; nếu bao đóng bỏ sót phụ thuộc gián tiếp thì $a$ giảm |

### 1.2. Vì sao một con số độ chính xác là không đủ

Cùng độ chính xác 60% có thể đến từ hai tình huống trái ngược, mỗi tình huống cần một cách sửa khác:

| Tình huống | $a$ | $u$ | $g$ | Acc | Nút thắt | Cách cải thiện |
|---|---|---|---|---|---|---|
| A | 0,6 | 1,0 | 0 | 0,6 | Khả dụng | Truy xuất, xếp hạng ngữ cảnh tốt hơn |
| B | 1,0 | 0,6 | — | 0,6 | Sử dụng | Bớt nhiễu, thu gọn ngữ cảnh; truy xuất thêm vô ích |

Vì vậy giao thức đo **từng thành phần riêng**, bằng cách cố định thành phần kia qua thiết kế thí nghiệm:

| Nghiên cứu | Cách xử lý $a$ | Đại lượng đo được |
|---|---|---|
| S1, P, S2, S4 (thí nghiệm A), S5 | Mã cần thiết luôn có trong ngữ cảnh, nên $a = 1$ theo cấu tạo | $\mathrm{Acc} = u$; đo $u$ theo vị trí, nhiễu, độ dài, quy mô |
| S4 (thí nghiệm B) | Điều khiển trực tiếp: bao đóng theo cạnh gọi làm mất phụ thuộc gián tiếp ($a = 0$); bao đóng theo mọi tham chiếu giữ đủ ($a = 1$) | $g$ khi $a=0$; $u$ khi $a=1$ |
| S3 | Đo $a$ bằng độ bao phủ các đơn vị gold trong ngữ cảnh | Ước lượng cả $a$, $u$, $g$ cho từng chiến lược × ngân sách |

### 1.3. Tách thêm phần thiếu bằng chứng: từ chối hay đoán sai

Khi $\neg V$, một phản hồi không đúng có thể là **từ chối** ("không đủ thông tin") hoặc **đoán sai**. Hai loại này cho cùng một $g$ thấp nhưng hệ quả thực tế khác nhau. Từ chối là tín hiệu để hệ thống truy xuất thêm. Đoán sai đưa lỗi vào kết quả mà không có cảnh báo. Ở S4, khi thiếu bằng chứng ($a=0$), mô hình 14B từ chối 24/40 mục, còn mô hình 7B đoán sai 23/40 mục.

### 1.4. Hồ sơ vị trí: phân tích $u$ theo vị trí

Khi $a = 1$, đặt mã cần thiết ở đầu, giữa hoặc cuối ngữ cảnh, đo $u_{\mathrm{start}}$, $u_{\mathrm{mid}}$, $u_{\mathrm{end}}$, rồi tính hai chỉ số:

$$E = u_{\mathrm{end}} - u_{\mathrm{start}} \qquad D = \tfrac{1}{2}\left(u_{\mathrm{start}} + u_{\mathrm{end}}\right) - u_{\mathrm{mid}}$$

- $E < 0$: mô hình ưu tiên mã ở đầu; $E > 0$: ưu tiên mã ở cuối.
- $D > 0$: mức giữa thấp hơn hai đầu, tức dạng chữ U kiểu *Lost in the Middle*.

Tách $E$ và $D$ giúp trả lời riêng hai câu hỏi thường bị gộp: mô hình có bỏ sót phần giữa không, và mô hình thiên về đầu hay cuối ngữ cảnh.

### 1.5. Cách dùng công thức để chẩn đoán một hệ thống

1. Đo $a$ trước. Nếu $a < 1$, nút thắt nằm ở **khả dụng**: cải thiện chọn lọc và xếp hạng ngữ cảnh, hoặc dùng tín hiệu từ chối để truy xuất thêm nếu mô hình biết từ chối.
2. Nếu $a = 1$ mà độ chính xác vẫn thấp, nút thắt nằm ở **sử dụng**: giảm mã gây nhiễu, thu gọn về các phụ thuộc cần thiết. Sắp xếp lại vị trí chỉ có ích khi mô hình có mức giữa thấp ($D > 0$).

Áp dụng vào dữ liệu của nhóm:
- Ở S3, trên những câu mà cả BM25 lẫn DGC đều đưa đủ bằng chứng, hai mô hình Claude trả lời đúng 92–100% với cả hai chiến lược, nên khi đủ gold thì $u$ như nhau, và xếp hạng là thành phần quyết định. Hai chiến lược có độ chính xác gần nhau vì lý do khác nhau: từ BM25 sang DGC, $a$ đóng góp +9,5 điểm và $g$ đóng góp −8,3 điểm (Haiku); +7,6 và −10,9 điểm (Sonnet).
- Câu luồng dữ liệu nhiều tầng (L4) là chỗ **gold viết tay chưa đủ**. Chỉ nhận gold viết tay, không có nhiễu, hai mô hình chỉ đúng 4/12 và 5/12 câu; thêm mã được thực thi thì đúng 12/12. Vì vậy con số $u$ = 33% của DGC ở L4 (2/6 cặp câu–ngân sách) phản ánh thiếu bằng chứng, không phải nút thắt sử dụng, và $a$ ở mức này bị ước lượng quá cao.
- Ở S1, P, S4, S5, $a = 1$ nhưng khoảng 3,7K token nhiễu cùng cấu trúc làm mô hình 7B mất 26–53 điểm phần trăm; chỉ thu gọn ngữ cảnh mới khôi phục được.

**Giới hạn của cách đo:**
- $V$ là biến cố nhị phân, nên chưa phân biệt thiếu một phần nhỏ với thiếu phần lớn bằng chứng. Ở S3, khi có dưới một nửa gold, hai mô hình đúng 19% và 35%; có từ một nửa đến dưới 100%, đúng 46% và 57%; đủ 100%, đúng 95% và 96%.
- $a$ ở S3 chỉ là gần đúng (V4). Gold viết tay, mã được thực thi và tập đủ để trả lời là ba khái niệm khác nhau: gold viết tay thiếu đơn vị ở câu L4, còn vết thực thi tính cả mã không cần cho đáp án (L4-08 thiếu 24/69 đơn vị được thực thi mà hai mô hình vẫn đúng). Trên 352 cặp của 44 câu có vết, hai định nghĩa không khớp ở 73 cặp. Gold của L4 chưa được dựng lại.
- Hai bối cảnh "nút thắt khả dụng" và "nút thắt sử dụng" khác nhau đồng thời về mô hình và cách thao tác ngữ cảnh, nên đây là mô tả hai tình huống đã đo, chưa phải quy luật theo quy mô mô hình.

### 1.6. Giao thức đo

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
- **RQ1 (hiệu lực đo):** Những lựa chọn thiết kế nào của phép đo (nội dung độn, bộ phân tích đầu ra, giới hạn đầu ra, thứ tự trình bày, oracle) làm thay đổi kết luận, và thay đổi bao nhiêu?
- **RQ2 (khả dụng):** Ở cùng ngân sách token, chiến lược chọn ngữ cảnh ảnh hưởng thế nào đến $a$ và độ chính xác khi đã tính đến độ khó của câu hỏi, và thành phần nào của bộ dựng theo đồ thị là quyết định?
- **RQ3 (sử dụng theo vị trí):** Khi $a = 1$, hồ sơ vị trí ($E$, $D$) có lặp lại qua các lần chạy độc lập không, và có đổi theo quy mô, độ dài không?
- **RQ4 (sử dụng dưới nhiễu):** Mã nhiễu cùng cấu trúc làm giảm $u$ bao nhiêu, và thu gọn hay sắp xếp lại khôi phục được bao nhiêu?
- **RQ5 (thiếu bằng chứng):** Khi $a = 0$, mô hình từ chối hay đoán sai, và tỷ lệ từ chối có đủ để kích hoạt truy xuất thêm không?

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
| 2 | Nguyễn Đức Thịnh | 20262442M | Thành viên | Người duyệt độc lập thứ nhất 40 bản ghi của bộ chấm S3; rà soát bài báo và báo cáo | [`Code/S3_repo_context_strategies/audit/`](Code/S3_repo_context_strategies/audit) |
| 3 | Nguyễn Ngọc Tuấn | 20262434M | Thành viên | S3: repository `frostline`, 13 chiến lược dựng ngữ cảnh | [tuannt2906/code-context-benchmark](https://github.com/tuannt2906/code-context-benchmark) |
| 4 | Vũ Ngọc Vinh | 20262094M | Thành viên | S2: mã thật của thư viện toolz, DeepSeek-V4-Flash và Qwen3.6-27B | [ngocvinhvu/Principles-of-Program-Analysis](https://github.com/ngocvinhvu/Principles-of-Program-Analysis) |
| 5 | Lattana Aphixay | 20262696M | Thành viên | P và S5: chạy cục bộ trên Ollama, Qwen2.5-Coder-7B và qwen3.5-9B; tài liệu tham khảo | [infinityrbx/it5440-5kh-local-runs](https://github.com/infinityrbx/it5440-5kh-local-runs) |
| 6 | Trần Thanh Lâm | 20262440M | Thành viên | Người duyệt độc lập thứ hai 40 bản ghi của bộ chấm S3; kiểm tra tái lập toàn bộ số liệu bằng `analysis/run_all.py` | [`Code/S3_repo_context_strategies/audit/`](Code/S3_repo_context_strategies/audit) |
| 7 | Nguyễn Văn Hiếu | 20262227M | Thành viên | S4: thang quy mô Qwen2.5-Coder 3B/7B/14B và lời gọi gián tiếp | [hieunv183534/llm4code-benmark](https://github.com/hieunv183534/llm4code-benmark) |

- **Tỷ lệ đóng góp:** nhóm thỏa thuận chia đều cho bảy thành viên, mỗi người khoảng 14,3% (Bảng B.1, Phụ lục B của báo cáo); con số này không tính từ số giờ hay số commit. Việc cụ thể của từng người: [`CONTRIBUTIONS.md`](CONTRIBUTIONS.md).

## 4. Kết quả đạt được

### 4.1. Năm nghiên cứu và một lần chạy lặp

Các nghiên cứu do các thành viên khác nhau thực hiện độc lập, trên ba máy (RTX A2000, MacBook M2 Pro, MacBook M4 Pro) và qua các API, với tám mô hình mã nguồn mở và thương mại.

| | Dữ liệu | Mô hình | Quy mô | Kết quả chính |
|---|---|---|---|---|
| [S1](Code/S1_semtrace_dep/STUDY.md) | SemTrace-Dep tổng hợp (chuỗi 3 hàm, nhiễu cùng cấu trúc) | Qwen2.5-Coder-7B | 60 mục × 4 điều kiện, ghi trước | Không nhiễu (C0) 48,3%. Có ≈3,7K token nhiễu: đầu 27%, giữa 8%, cuối 13% |
| [P](Code/P_replication_ollama/STUDY.md) | SemTrace-Dep, chạy lặp độc lập | Qwen2.5-Coder-7B | 50 × 6 | C0 68%, C1 30/32/12%. Thu gọn theo đồ thị gọi hàm (C3) đạt 74%, ngang C0; dồn mã cần thiết ra cuối (C2) chỉ 26% |
| [S2](Code/S2_toolz_real_code/STUDY.md) | Mã thật toolz 1.0.0, đã đổi tên định danh | DeepSeek-V4-Flash, Qwen3.6-27B | 80 × 18 ô | Oracle 93,8% / 85,0%. Không có mức giữa thấp kiểu chữ U đến 32K; ưu thế nhẹ ở vị trí cuối, $E=+6{,}0$ [1,3; 10,8] đ.p.t. |
| [S3](Code/S3_repo_context_strategies/STUDY.md) | Repository `frostline` viết tay, 26K token, 64 câu hỏi L1–L5 | Claude Haiku 5.5, Sonnet 5.5 | 64 × 33 × 2, ghi trước | Chọn lọc có xếp hạng vượt cắt ngữ cảnh 33–50 đ.p.t. (Holm $p<10^{-4}$). Trên tập câu đủ gold chung của BM25 và DGC, $u$ = 92–100%. Ở câu luồng dữ liệu nhiều tầng (L4), gold viết tay chưa đủ: 4–5/12 so với 12/12 khi thêm mã được thực thi |
| [S4](Code/S4_scale_ladder_indirect_calls/STUDY.md) | SemTrace-Dep cùng lời gọi gián tiếp | Qwen2.5-Coder 3B / 7B / 14B | 880 truy vấn, ghi trước | 14B hơn 7B +42,5 [30,8; 54,2] đ.p.t. khi có nhiễu. Thiếu bằng chứng: 14B từ chối 24/40, 7B đoán sai 23/40 |
| [S5](Code/S5_fixed_filler_local/STUDY.md) | SemTrace-Dep v5, độn cố định, 4K và 16K | Qwen2.5-Coder-7B, qwen3.5-9B | 50 × 6 × 2 × 2 | qwen3.5-9B có dạng chữ U ở 16K (98/78/98%, $D=+20$ đ.p.t., $p=0{,}002$); dồn mã cần thiết ra cuối khôi phục lên 98% |

### 4.2. Trả lời câu hỏi nghiên cứu

- **RQ1:** Bốn nguồn sai lệch đủ lớn để tạo ra hoặc che mất một hiệu ứng nếu không được kiểm soát: độn thay đổi theo vị trí, lỗi bộ phân tích đầu ra, cắt cụt đầu ra và tính không tất định. Ví dụ, sửa bộ phân tích đầu ra ở S1 làm C0 tăng từ 16/60 lên 29/60; chỉ đổi thứ tự khối mã đã làm 22–30% mục đổi kết quả (S4). Ngoài ra, cách định nghĩa "đủ bằng chứng" làm đổi cách đọc $a$ và $u$ ở câu L4 của S3 (V4).
- **RQ2:** Ở cùng ngân sách token, chọn lọc có xếp hạng vượt cắt ngữ cảnh 33–50 đ.p.t.; xếp hạng là thành phần quyết định. Dựng ngữ cảnh theo đồ thị phụ thuộc tăng độ bao phủ bằng chứng nhưng không tăng độ chính xác. DGC có $a$ cao hơn, BM25 có $g$ cao hơn, hai phần bù trừ nhau; trên tập câu mà cả hai chiến lược đều đủ gold, $u$ như nhau (92–100%). Ở câu luồng dữ liệu nhiều tầng (L4), gold viết tay chưa đủ, nên $u$ thấp ở đó là thiếu bằng chứng.
- **RQ3:**
  - Họ Qwen2.5-Coder ưu ái mã ở đầu ngữ cảnh, ổn định qua năm lần chạy: $E$ gộp = −18,2 [−24,1; −12,2] đ.p.t., $I^2$ = 0%; hiệu ứng vẫn giữ ở bản 14B, nên không đổi chiều theo quy mô trong họ này.
  - Có phải đặc tính của họ mô hình hay không thì **chưa kết luận được**: qwen3.5-9B không có ưu thế đầu nhưng gần trần (C0 100%).
  - Mức giữa thấp ($D$) kém vững hơn: gộp năm lần chạy $D$ = +9,3 [3,3; 15,3], $I^2$ = 45%; bỏ từng lần chạy ngoài P thì cận dưới nằm trong khoảng −1,0 đến +1,5: bỏ S1 cho [−0,3; 16,2] và bỏ S4-7B cho [−1,0; 15,9] (chạm 0), còn bỏ S5-7B cho [0,1; 16,3] và bỏ S4-14B cho [1,5; 15,8].
  - Hai mô hình lớn trên mã thật có ưu thế nhẹ ở vị trí cuối; đường cong chữ U của *Lost in the Middle* không phải hồ sơ vị trí phổ quát.
- **RQ4:**
  - Mã nhiễu có cấu trúc giống mã cần thiết làm mô hình 7B mất 26–53 đ.p.t., dù bằng chứng luôn có mặt.
  - **Thu gọn** ngữ cảnh về đúng các phụ thuộc cần thiết khôi phục được độ chính xác (trên mã tổng hợp, nơi bao đóng trùng tập cần thiết: đây là cận trên).
  - **Sắp xếp lại** chỉ có ích với mô hình có mức giữa thấp kiểu chữ U.
- **RQ5:** Khi thiếu bằng chứng ($a = 0$), mô hình 14B từ chối 24/40 mục, còn 7B đoán sai 23/40 mục.

**Thông điệp chung:** một con số độ chính xác không đủ để đánh giá cách dựng ngữ cảnh. Cần biết bằng chứng có mặt hay không, mô hình có dùng được hay không, và kết quả có lặp lại khi đo lại hay không.

### 4.3. Sản phẩm

| Sản phẩm | Vị trí |
|---|---|
| Bài báo tiếng Anh, mẫu IEEE | [`Paper_publish/main_ieee.pdf`](Paper_publish/main_ieee.pdf) |
| Bài báo tiếng Anh, mẫu Springer Nature | [`Paper_publish/main_springer.pdf`](Paper_publish/main_springer.pdf) |
| Bài báo tiếng Anh, bản hội nghị (10 trang nội dung, 2 trang tài liệu) và phụ lục trực tuyến | [`Paper_publish/main_conference_ieee.pdf`](Paper_publish/main_conference_ieee.pdf), [`Paper_publish/appendix_online.pdf`](Paper_publish/appendix_online.pdf) |
| Bản hội nghị và phụ lục ẩn danh (cho phản biện hai chiều ẩn danh) | [`Paper_publish/main_conference_ieee_anon.pdf`](Paper_publish/main_conference_ieee_anon.pdf), [`Paper_publish/appendix_online_anon.pdf`](Paper_publish/appendix_online_anon.pdf) |
| Nhật ký tìm kiếm tài liệu (chạy lại được) | [`Paper_references/search_log/`](Paper_references/search_log) |
| Bài báo tiếng Việt | [`Paper_publish/paper_khung_vi.pdf`](Paper_publish/paper_khung_vi.pdf) |
| Mã nguồn LaTeX của các bản bài báo, kèm hướng dẫn biên dịch | [`Paper_publish/latex/`](Paper_publish/latex) |
| Báo cáo tiểu luận cuối kỳ | [PDF](Report/BaoCaoTieuLuan_5KH_KHMT2_final.pdf), [DOCX](Report/BaoCaoTieuLuan_5KH_KHMT2_final.docx) |
| Slide bảo vệ, bản trình bày ngày 26/12/2026 (thiết kế lại sau tag, thêm biểu đồ) | [PDF](Slide/Slide_BaoVe_IT5440_5KH_KHMT2_BanMoi.pdf), [PPTX](Slide/Slide_BaoVe_IT5440_5KH_KHMT2_BanMoi.pptx) |
| Slide bảo vệ, bản nộp trong tag `IT5440-FINAL-20261223` | [PDF](Slide/Slide_BaoVe_IT5440_5KH_KHMT2_final.pdf), [PPTX](Slide/Slide_BaoVe_IT5440_5KH_KHMT2_final.pptx) |
| Slide báo cáo tiến độ lần 1 và lần 2 | [`Slide/`](Slide) |
| Thư giải trình chỉnh sửa | Lần 1: [PDF](Report/GiaiTrinh_ChinhSua_theo_NhanXet_5KH_KHMT2.pdf); lần 2: [PDF](Report/GiaiTrinh_Lan2_5KH_KHMT2.pdf); tóm tắt cả ba lần: [`REVIEW_RESPONSE.md`](REVIEW_RESPONSE.md) |
| Bảng bằng chứng: khẳng định, bảng/hình, dữ liệu, chương trình, trạng thái | [`Evidence/`](Evidence) |
| Ma trận tính mới; định hướng nghiên cứu tiếp theo | [`Research/`](Research) |
| Đóng góp của từng thành viên | [`CONTRIBUTIONS.md`](CONTRIBUTIONS.md) |
| Công cụ AI đã dùng và cách kiểm tra | [`AI_USAGE.md`](AI_USAGE.md) |
| Cài đặt; tái lập | [`INSTALL.md`](INSTALL.md); [`REPRODUCE.md`](REPRODUCE.md) |
| Mã nguồn, dữ liệu, nhật ký thô, phân tích | [`Code/`](Code) (xem [`Code/README.md`](Code/README.md)) |

### 4.4. Công cụ dùng lại được

| Công cụ | Dùng để | Vị trí |
|---|---|---|
| `ccbench` + repository `frostline` | Benchmark hiểu repository: đáp án tính bằng thực thi, đơn vị gold, vết động, 13 chiến lược dựng ngữ cảnh theo ngân sách token | [`Code/S3_repo_context_strategies/`](Code/S3_repo_context_strategies) |
| Bộ sinh SemTrace-Dep | Sinh chuỗi hàm có đáp án thực thi; kiểm soát V1 qua `filler_hash`, điều khiển $a$ theo cấu tạo (C3call, C3ref) | [`Code/S4_scale_ladder_indirect_calls/`](Code/S4_scale_ladder_indirect_calls), [`Code/S5_fixed_filler_local/pilot/pilot.py`](Code/S5_fixed_filler_local/pilot/pilot.py) |
| Bộ phân tích hồ sơ vị trí | Tính độ chính xác theo vị trí, $E$, $D$ (KTC 95% bootstrap), $R$ và McNemar cho một mô hình bất kỳ | [`Code/analysis/position_profile.py`](Code/analysis/position_profile.py); gộp nhiều lần chạy (DerSimonian–Laird): [`Code/analysis/04_meta_analysis_S4_S5/`](Code/analysis/04_meta_analysis_S4_S5) |

Đo hồ sơ vị trí cho mô hình của bạn (Ollama, khoảng 50 mục, 200 lời gọi; thêm C2, C3 thì 300):

```bash
cd Code/S5_fixed_filler_local/pilot
python pilot.py --model <tên-mô-hình> --n 50 --tokens 4000 --cot --k 5 --depth 2 --max-out 2048 --conds C0,C1 --seed 3
python ../../analysis/position_profile.py results/<tệp-kết-quả>.jsonl
```

Kiểm tra trên dữ liệu của nhóm: chạy `position_profile.py` trên hai tệp qwen3.5-9B 16K của S5 cho $D=+20{,}0$ [10,0; 32,0], trên tệp của P cho $E=-18{,}0$, khớp bài báo.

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
| [`Paper_publish/`](Paper_publish) | Bài báo: tiếng Anh mẫu IEEE (`main_ieee.pdf`, 26 trang), bản hội nghị rút gọn (`main_conference_ieee.pdf`, 12 trang) kèm `appendix_online.pdf`, bản ẩn danh (`main_conference_ieee_anon.pdf`, `appendix_online_anon.pdf`), mẫu Springer Nature (`main_springer.pdf`, 39 trang), tiếng Việt (`paper_khung_vi.pdf`, 25 trang); `latex/`: mã nguồn .tex, .bib, bảng, hình |
| [`Report/`](Report) | Báo cáo tiểu luận cuối kỳ (80 trang) và hai thư giải trình |
| [`Slide/`](Slide) | Slide bảo vệ bản trình bày (`_BanMoi`: 25 trang chính, 30 trang phụ lục) và bản nộp trong tag (`_final`: 25 trang chính, 28 trang phụ lục); slide báo cáo tiến độ |
| [`Evidence/`](Evidence) | Bảng truy vết từ khẳng định tới dữ liệu và chương trình, kể cả giả thuyết không được ủng hộ |
| [`Research/`](Research) | Ma trận tính mới và định hướng nghiên cứu tiếp theo |
| `INSTALL.md`, `REPRODUCE.md`, `REVIEW_RESPONSE.md`, `CONTRIBUTIONS.md`, `AI_USAGE.md` | Cài đặt, tái lập, trả lời góp ý, đóng góp, sử dụng AI |

## 6. Tái lập nhanh

Hướng dẫn đầy đủ ở [`INSTALL.md`](INSTALL.md) và [`REPRODUCE.md`](REPRODUCE.md). Chỉ cần Python ≥ 3.9 và thư viện chuẩn; numpy, scipy, matplotlib chỉ cần cho một số bước phân tích và vẽ hình.

```bash
cd Code
python analysis/run_all.py      # tái lập số liệu, bảng và hình của bài báo từ nhật ký thô (không gọi mô hình)

# kiểm thử các bộ chạy (91 bài)
cd S1_semtrace_dep && python -m unittest discover -s tests -t . && cd ..          # 50
cd S3_repo_context_strategies && python -m unittest discover -s tests && cd ..    # 26
cd S4_scale_ladder_indirect_calls && python -m unittest discover -s tests && cd .. # 15
```

Để chạy lại thực nghiệm có gọi mô hình, xem mục "Chạy lại" trong `STUDY.md` của từng nghiên cứu. Kho không chứa khóa API nào.
