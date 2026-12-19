# Phiếu đọc toàn văn T2 (sau đánh giá lần 2, 15/12/2026)

Mục đích: ba bài [27], [28], [43] trước đây mới được đọc ở mức tóm tắt (Bảng 2.3 báo cáo ghi "theo tóm tắt đã đọc"). Mỗi bài cần **một thành viên đọc toàn văn** và xác nhận các câu nhóm viết về bài đó.

Phân công đề xuất: Tuấn đọc [27], Hiếu đọc [28], Vinh đọc [43]. Nhóm trưởng có thể đổi.

Cách dùng phiếu:
- Phần "Ghi chú chuẩn bị" do AI soạn ngày 17/12/2026 sau khi đọc lướt tóm tắt và phần phương pháp. Đây chỉ là gợi ý chỗ cần kiểm tra, **không thay cho việc đọc**.
- Người đọc điền Phần B bằng lời của mình. Nếu thấy ghi chú chuẩn bị sai, ghi rõ chỗ sai.
- Điền xong thì gửi nhóm trưởng. Nhóm trưởng sửa bài theo Phần B và bỏ chữ "theo tóm tắt đã đọc" ở Bảng 2.3.

---

## [27] Jia, Barr, Mechtaev. Compressing Code Context for LLM-Based Issue Resolution. ASE 2026, tr. 841–853, doi:10.1145/3832783.3834397

PDF: `Paper_references/[27] Jia 2026 Compressing Code Context.pdf` (12 trang, bản arXiv 2603.28119v1).

### A. Nhóm đang trích bài này ở đâu

| Nơi | Câu hiện tại |
|---|---|
| Báo cáo, Mục 2 (đoạn "Chọn lọc ngữ cảnh ở quy mô kho mã") | "LongCodeZip [26] và Jia cùng cộng sự [27] nén ngữ cảnh mã dài" |
| Báo cáo, Bảng 2.3, dòng [25]–[28] | "Đề xuất phương pháp; Chọn lọc hoặc nén ngữ cảnh mã; Không có phân rã khả dụng và sử dụng (theo tóm tắt đã đọc)" |
| Bản IEEE, Springer, tiếng Việt (Related Work) | "Jia et al. [27] and Trace Gadgets [28] slice code along control and data flow" |
| Bản IEEE (Introduction) | trích chung trong nhóm "selection and compression of code context" |

### Ghi chú chuẩn bị (AI soạn, cần người đọc xác nhận)

- **Phương pháp, theo tóm tắt và Mục 3:**
  - Họ dùng OCD (Oracle-guided Code Distillation): tìm tập con ngữ cảnh "1-minimal sufficient" bằng thuật toán di truyền, rồi rút gọn tiếp bằng hierarchical delta debugging.
  - "Đủ" được xác định bằng một oracle thực thi: gọi mô hình sửa lỗi rồi kiểm tra bản vá bằng test.
  - Dữ liệu đã rút gọn được dùng để tinh chỉnh (LoRA) mô hình nén SWEzze.
- **Kết quả theo tóm tắt:**
  - đánh giá trên SWE-bench Verified với 3 LLM;
  - tỷ lệ nén khoảng 6 lần, giảm token 51,8–71,3%;
  - tỷ lệ giải issue tăng 5,0–9,2%.
- **Cập nhật 18/12/2026:** AI đã đọc toàn văn Mục 1–3 của [27] để kiểm câu này. Kết quả: [27] không cắt lát chương trình. OCD tìm ngữ cảnh đủ tối thiểu (1-minimal) bằng thuật toán di truyền và hierarchical delta debugging, với oracle là bản vá phải qua bộ kiểm thử. SWEzze là cross-encoder tinh chỉnh từ Qwen3-Reranker-0.6B. Câu trong bản IEEE, Springer, hội nghị và tiếng Việt đã được sửa theo đề xuất bên dưới. Người đọc vẫn cần xác nhận ở Phần B.
- **Điểm có thể sai trong bài của nhóm (ghi ngày 17/12):** câu ở bản IEEE, Springer và tiếng Việt nói Jia "cắt mã theo luồng điều khiển và dữ liệu" (slice). Theo phần đọc lướt, Jia không cắt lát chương trình mà tìm kiếm có oracle thực thi rồi huấn luyện mô hình nén. Câu ở báo cáo ("nén ngữ cảnh mã dài") thì đúng.
  - Đề xuất sửa: "Jia et al. [27] distill a minimal sufficient context with an execution oracle (patch validation) and train a compressor on it; Trace Gadgets [28] slice code along control and data flow".
- **Liên quan đến bài của nhóm:**
  - "Ngữ cảnh đủ tối thiểu" theo oracle thực thi gần với cách nhóm định nghĩa "đủ bằng chứng" từ vết thực thi.
  - Nhận định "nhiễu làm mô hình phân tán" gần với kết quả về u của nhóm. Hình 7 có một ca ngữ cảnh giữ lại làm mô hình sửa lỗi bị phân tán.

### B. Người đọc điền

- Người đọc: ……  Ngày đọc xong: ……
- Tóm tắt bài bằng lời của mình (3–5 dòng): ……
- Câu "slice code along control and data flow" có đúng với Jia không? (Đúng / Sai, sửa thành: ……)
- Câu ở báo cáo và dòng Bảng 2.3 có đúng không? (Đúng / Sửa: ……)
- Jia có tách lỗi do **thiếu** mã cần thiết khỏi lỗi do **nhiễu** khi mã đã đủ không? Nếu có, ở mục nào, số liệu nào? ……
- Nơi đăng ASE 2026, tr. 841–853, DOI có khớp với bản chính thức không? ……
- Có kết quả nào nên trích thêm, hoặc mâu thuẫn với kết quả của nhóm không? ……
- Xác nhận đã đọc toàn văn: ……

---

## [28] Mächtle et al. Trace Gadgets: Minimizing Code Context for Machine Learning-Based Vulnerability Prediction. ASIA CCS 2026, tr. 1507–1523, doi:10.1145/3779208.3785375

PDF: `Paper_references/[28] Machtle 2026 Trace Gadgets.pdf` (16 trang, bản arXiv 2504.13676v2).

### A. Nhóm đang trích bài này ở đâu

| Nơi | Câu hiện tại |
|---|---|
| Báo cáo, Mục 2 | "Trace Gadgets [28] cắt mã theo luồng điều khiển và dữ liệu" |
| Báo cáo, đoạn phân loại cách dựng ngữ cảnh | "(iii) truy xuất theo cấu trúc chương trình, mở rộng từ đơn vị hạt giống theo đồ thị gọi hoặc phụ thuộc [25, 28]" |
| Báo cáo, Bảng 2.3, dòng [25]–[28] | như ở [27] |
| Bản IEEE, Springer, tiếng Việt | câu "slice code along control and data flow" (chung với [27]) |

### Ghi chú chuẩn bị (AI soạn, cần người đọc xác nhận)

- **Phương pháp:**
  - Trace Gadgets lần vết tĩnh (static tracing) để bỏ câu lệnh không liên quan, rồi cắt lát quanh câu lệnh có thể gây lỗ hổng (sink), có inline mã.
  - Phạm vi: lỗ hổng kiểu injection, làm trên bytecode JVM.
- **Kết quả theo tóm tắt:** các mô hình ML tốt nhất khi dùng Trace Gadgets, hơn CodeQL ít nhất 4% trên tập chưa thấy.
- **Liên quan trực tiếp đến kết quả của nhóm:** tóm tắt nói ngữ cảnh quá dài làm giảm khả năng hiểu mã của mô hình, nhất là mô hình nhỏ (Mục 5.1). Điều này cùng hướng với kết quả "nút thắt ở sử dụng với mô hình nhỏ" của nhóm, và có thể trích ở phần Thảo luận.
  - Cần kiểm tra Mục 5.1 có tách được độ dài khỏi lượng nhiễu không, mô hình nào, độ dài nào.
- **Câu cần kiểm tra:** "mở rộng từ đơn vị hạt giống theo đồ thị gọi hoặc phụ thuộc". Trace Gadgets cắt lùi từ sink, nên gần với "theo phụ thuộc", nhưng người đọc xác nhận cách diễn đạt này có chính xác không.

### B. Người đọc điền

- Người đọc: ……  Ngày đọc xong: ……
- Tóm tắt bài bằng lời của mình (3–5 dòng): ……
- Câu "cắt mã theo luồng điều khiển và dữ liệu" có đúng không? ……
- Câu "(iii) … mở rộng từ đơn vị hạt giống theo đồ thị gọi hoặc phụ thuộc" có đúng với Trace Gadgets không? ……
- Mục 5.1: mô hình, độ dài, mức giảm. Có đối chứng độ dài với nội dung giữ nguyên không? Nên trích ở đâu trong bài của nhóm? ……
- Nơi đăng, số trang, DOI có khớp không? ……
- Xác nhận đã đọc toàn văn: ……

---

## [43] Li et al. An Execution-Verified Multi-Language Benchmark for Code Semantic Reasoning (TraceEval). arXiv:2605.11006, 2026

PDF: `Paper_references/[43] Li 2026 Execution-Verified Benchmark.pdf` (14 trang).

### A. Nhóm đang trích bài này ở đâu

| Nơi | Câu hiện tại |
|---|---|
| Báo cáo, Mục 2 | "CRUXEval [42] và các benchmark tương tự [43] có đáp án kiểm chứng bằng thực thi" |
| Báo cáo, Bảng 2.3, dòng [42], [43] | "Benchmark; Đáp án kiểm chứng bằng thực thi; Không điều khiển ngữ cảnh dựng" |
| Bản IEEE, Springer, tiếng Việt | "TraceEval [43] and other benchmarks use execution-verified answers to avoid LLM-generated labels" |

### Ghi chú chuẩn bị (AI soạn, cần người đọc xác nhận)

- **Tác vụ:** khôi phục đồ thị gọi lúc chạy (caller→callee) từ mã nguồn.
  - Mỗi cạnh dương được xác nhận bằng một lần thực thi có vết.
  - Dữ liệu: 10.583 chương trình Python, JavaScript và Java.
  - Claude-Opus-4.6 đạt F1 72,9%; Qwen2.5-Coder-32B sau tinh chỉnh đạt 71,2%.
- **Chi tiết đáng chú ý cho câu "avoid LLM-generated labels":**
  - Nhãn đến từ bộ lần vết, nhưng chương trình điều khiển (driver) và stub được GPT-5.4 sinh ra.
  - Đáp án là đồ thị gọi do **một** đầu vào phủ tới; tác giả nói rõ không khẳng định phủ nhánh hay đường đi.
  - Câu của nhóm nên giữ ý "nhãn từ thực thi", nhưng có thể cần thêm "đầu vào do LLM sinh".
- **Liên quan đến hiệu lực cấu trúc của nhóm:** đáp án "chỉ những gì đã chạy" có cùng giới hạn với gold theo vết ở S3: chỉ thấy hành vi của đầu vào đã chạy, và không có vết thì không có đáp án. Có thể trích bài này ở đoạn Hiệu lực cấu trúc, như một công trình cùng gặp giới hạn này.
- **Nơi đăng:** hiện mới là arXiv; cần kiểm tra bài đã được nhận ở đâu chưa.

### B. Người đọc điền

- Người đọc: ……  Ngày đọc xong: ……
- Tóm tắt bài bằng lời của mình (3–5 dòng): ……
- Câu "use execution-verified answers to avoid LLM-generated labels" có cần sửa không? ……
- Cột "Không điều khiển ngữ cảnh dựng" ở Bảng 2.3 có đúng không? ……
- Có nên trích ở đoạn Hiệu lực cấu trúc (giới hạn của đáp án theo vết) không? Đề xuất câu: ……
- Bài đã có nơi đăng chính thức chưa? ……
- Xác nhận đã đọc toàn văn: ……

---

## Đối chiếu và xác nhận ngày 19/12/2026

Bản rà soát chi tiết ba bài nằm trong `PhieuDoc_T2_ban_ra_soat_19-12_da_xac_nhan.docx` (cùng thư mục). Bản này thay cho Phần B ở trên. Phần B để trống vì kết quả được ghi trong bản rà soát.

- Nguồn gốc: bản rà soát được soạn có công cụ AI hỗ trợ. Bản PDF đầu tiên (19/12) có ba dòng xác nhận còn trống.
- Xác nhận: nhóm trưởng Nguyễn Tiến Luyện gom lại và gửi bản docx ngày 19/12/2026, trong đó ba dòng "Xác nhận người đọc thực tế" ghi Nguyễn Ngọc Tuấn [27], Nguyễn Văn Hiếu [28] và Vũ Ngọc Vinh [43]. Theo nhóm trưởng, ba bạn đã xác nhận nội dung; lần đầu dòng xác nhận để trống là do sơ suất khi ghép file.
- Việc dùng AI được ghi ở bảng công cụ AI của báo cáo.

AI đã đối chiếu từng số liệu và nhận xét trong bản rà soát với ba PDF gốc trong `Paper_references/`. Tất cả đều khớp:

- [27]: tỉ lệ nén 6,03×, 5,95× và 6,55×; thời gian nén trung bình 6,1 giây, nhanh hơn LongCodeZip khoảng 4 lần; tỉ lệ giải được 0,522, 0,420 và 0,578; RQ3 xét 30 trường hợp, gồm 5 do ngữ cảnh gây nhiễu, 8 do chấm điểm đoạn chưa chính xác và 17 do phá vỡ cấu trúc cú pháp (Mục 5.2–5.3).
- [28]: pipeline gồm xác định endpoint, Global Slicing (0-CFA rồi CHA), mô phỏng tĩnh để tạo vết, cắt lát cục bộ, tối ưu và dịch ngược. Mục 5.1 dùng 8 mô hình, 10 cặp hàm có lỗi và đã vá, hàm gây nhiễu lấy từ CRUXEval, và 1.600 lượt gọi cho mỗi mô hình. Kết quả: Claude 3.7 Sonnet giảm từ 82,0% xuống 50,0%, GPT-4o từ 78,8% xuống 66,7%, Phi-4 giảm 28,0%.
- [43]: có 10.583 chương trình (3.820 Python, 3.226 JS, 3.537 Java) lấy từ 1.655 kho; tập huấn luyện 8.454, tập kiểm tra 2.129. GPT-5.4 sinh driver và stub. Ground truth là đồ thị gọi được phủ bởi lần chạy, không gồm mọi cạnh có thể đạt tới theo phân tích tĩnh. Driver chạy một lần theo đường thẳng, và bài ghi rõ không tuyên bố độ phủ dòng, nhánh hay đường. Tính tất định được kiểm qua ba lần chạy. Claude-Opus-4.6 đạt F1 72,9%; Qwen2.5-Coder-32B sau tinh chỉnh đạt 71,2%.

Đã sửa trong các bản IEEE, Overleaf, Springer, arXiv, tiếng Việt và báo cáo:

- Câu về Trace Gadgets: kết hợp lần vết tĩnh với cắt lát quanh sink.
- Câu về TraceEval: nhãn lấy từ vết thực thi, còn driver do LLM viết.
- Mục hiệu lực cấu trúc: thêm trích dẫn [43] cho giới hạn "vết chỉ phủ đường mà đầu vào đi qua".
- Báo cáo, đoạn mô tả nhóm chiến lược (iii): tách [25] (mở rộng theo đồ thị) và [28] (cắt lát từ câu lệnh đích).
- Báo cáo, Bảng 2.3: dòng [42], [43] đổi thành "Không thay đổi ngữ cảnh đầu vào của mô hình".

Làm sau khi có xác nhận:

- Bỏ chữ "theo tóm tắt đã đọc" ở Bảng 2.3.
- Sửa câu "người soạn mới đọc phần tóm tắt" ở Mục 2.
- Sửa slide 10.
- Thêm một dòng vào bảng công cụ AI.
- Cập nhật thư giải trình (bỏ [CHỜ] của T2).
