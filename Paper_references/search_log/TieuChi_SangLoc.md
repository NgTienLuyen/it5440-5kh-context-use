# Tiêu chí sàng lọc tài liệu (soạn 17/12/2026, trước khi sàng lọc; nhóm trưởng dùng làm căn cứ khi ghi quyết định cuối; thay đổi sau đó ghi ở cuối tệp)

Áp dụng cho `sang_loc_openalex.csv` (766 bài chưa có trong danh mục, từ 8 truy vấn trên OpenAlex) và, nếu cần, cho kết quả arXiv trong `search_log.json`. Tiêu chí được ghi **trước** khi sàng lọc; mọi thay đổi sau đó ghi ngày và lý do ở cuối tệp.

## Tiêu chí chọn (đủ cả bốn)

- **I1.** Bài nghiên cứu về mô hình ngôn ngữ lớn (hoặc mô hình ngôn ngữ dùng cho mã nguồn).
- **I2.** Đo hoặc can thiệp vào **cách mô hình dùng ngữ cảnh đầu vào**: vị trí, độ dài, nhiễu, mức đủ bằng chứng, chọn lọc hoặc nén ngữ cảnh, từ chối khi thiếu thông tin; hoặc về hiệu lực đo, tái lập trong đánh giá LLM.
- **I3.** Có kết quả thực nghiệm hoặc một phương pháp đo được mô tả đủ để kiểm tra.
- **I4.** Tiếng Anh, có toàn văn truy cập được.

## Tiêu chí loại (ghi mã vào cột `ly_do_loai`)

- **E1.** Không về LLM, hoặc chỉ dùng LLM như công cụ cho một bài toán khác (ví dụ: sinh dữ liệu y tế).
- **E2.** Về LLM nhưng không liên quan đến cách dùng ngữ cảnh (ví dụ: chỉ về huấn luyện, lượng tử hóa, an toàn nội dung).
- **E3.** Không có thực nghiệm hoặc phương pháp đo (bài quan điểm, tóm tắt hội thảo, bài giới thiệu công cụ không có đánh giá).
- **E4.** Trùng với một bài đã có (bản arXiv của bài đã đăng chính thức, hoặc bản mở rộng của cùng nghiên cứu).
- **E5.** Không truy cập được toàn văn.

## Quy trình

1. Hai người sàng lọc độc lập trên tên và tóm tắt (cột `quyet_dinh_ten_tom_tat`), ghi tên vào cột `nguoi_sang_loc`. Bất đồng thì người thứ ba quyết.
2. Bài qua vòng 1 được đọc toàn văn; ghi kết quả ở cột `quyet_dinh_toan_van`.
3. Ghi số lượng qua từng bước vào sơ đồ lọc ở Phụ lục D của báo cáo (nhận diện 800 → loại trùng 786 → đã có trong danh mục 20 → sàng lọc 766 → đọc toàn văn … → đưa vào …).
4. Bài được đưa vào phải được trích ở đúng chỗ trong báo cáo và bài báo; nếu không có chỗ dùng thì ghi "liên quan nhưng không trích" kèm lý do.

Ghi chú: AI không đưa ra quyết định chọn hay loại. Các cột quyết định để trống cho người sàng lọc.

## Thay đổi sau khi ghi tiêu chí

**18/12/2026, phạm vi và cách làm vòng 1 (nhóm trưởng chốt).**

- **Phạm vi:** không sàng lọc cả 766 bài. Vòng 1 chỉ xét các bài chưa có trong danh mục thỏa một trong hai điều kiện:
  - xuất hiện ở ít nhất 2 trong 8 truy vấn;
  - nằm trong 30 kết quả đầu của ít nhất một truy vấn.

  Kết quả là **226 bài**.
  - 30 kết quả đầu được lấy bằng cách chạy lại đúng 8 truy vấn ngày 18/12 (`openalex_scope_vong1.py`); chỉ giữ các bài đã có trong lần tìm ngày 17/12.
  - Có 1 bài mới vào top 30 của Q6 sau ngày 17/12; bài này không được thêm vào.
  - Tóm tắt lấy từ OpenAlex; 15 bài không có tóm tắt.
  - 540 bài còn lại ghi là "ngoài phạm vi sàng lọc" trong sơ đồ lọc, không tính là bị loại.
- **Cách làm:** đổi so với quy trình ở trên. Thay vì hai người sàng lọc độc lập từ đầu, làm như sau:
  1. AI đọc tên và tóm tắt của 226 bài, ghi **gợi ý** (giữ, loại kèm mã E1–E5, hoặc cần xem) cùng mức chắc chắn và lý do. Các gợi ý nằm ở các cột `*_AI` của `sang_loc_vong1.csv`.
  2. Một thành viên kiểm từng dòng và ghi **quyết định** vào cột `quyet_dinh_nguoi_kiem`. Quyết định của người kiểm là quyết định cuối. Gợi ý của AI không được tính là quyết định.
  3. Người kiểm đọc kỹ ba nhóm dòng: mọi dòng AI gợi ý "giữ", mọi dòng "phanvan" và mọi dòng "can_xem". Với các dòng "loai, chac", người kiểm ít nhất đọc lướt tên bài.
  4. Báo cáo và bài báo ghi rõ: vòng 1 do AI gợi ý và một người kiểm toàn bộ; số dòng người kiểm đổi so với gợi ý.
- **Lý do:** giới hạn khối lượng sàng lọc cho vừa thời gian của nhóm. Phạm vi top 30 và ít nhất 2 truy vấn giữ được các bài liên quan nhất theo thứ hạng của OpenAlex.
- **Gợi ý của AI (226 bài):**

  | Gợi ý | Chắc | Phân vân | Tổng |
  |---|---|---|---|
  | Giữ | 63 | 47 | 110 |
  | Loại | 76 | 29 | 105 |
  | Cần xem | – | – | 11 |

  Theo mã loại: E2 = 52, E1 = 32, E3 = 15, E4 = 6. Có 6 trường hợp trùng:
  - 2 bài đã có trong danh mục nhưng không khớp tự động: LongCodeU [9] và artifact của Jia [27];
  - 4 bản ghi trùng nhau trong OpenAlex.

**19/12/2026, quy tắc cho các cụm gợi ý còn tranh cãi ở vòng 1 (đã duyệt 19/12/2026; người duyệt: Luyen Nguyen Tien, nhóm trưởng).**

Các quy tắc dưới đây chỉ làm rõ cách hiểu I1 và I2 của tiêu chí đã ghi ngày 17/12. Không đổi bốn tiêu chí chọn. Quy tắc được ghi trước khi người kiểm điền `quyet_dinh_nguoi_kiem`. Quyết định từng dòng vẫn là của người kiểm; cột `*_AI` giữ nguyên.

- **Q1. Benchmark suy luận mã.** Giữ khi bài thay đổi hoặc đo ngữ cảnh đầu vào (ngữ cảnh repository, thông tin gây nhiễu, thiếu thông tin) hoặc đo hiệu lực đo (nhiễm dữ liệu). Còn lại ghi E2. Áp dụng: stt 170, 171, 172, 173, 174, 175, 192 chuyển sang loại E2. Giữ nguyên 176, 185, 189, 196. Ngoại lệ: nếu toàn văn một dòng trong 170–175 và 192 cho thấy có thao tác ngữ cảnh, người kiểm đổi và ghi vào `ghi_chu`.
- **Q2. Nén ngữ cảnh.** Giữ khi nén thay đổi thông tin mô hình nhận ở đầu vào (nén văn bản, prompt, vector nhớ thay cho ngữ cảnh, nén ảnh của ngữ cảnh) và bài đánh giá chất lượng trả lời sau nén. Loại E2 khi nén bộ nhớ trung gian của suy luận (KV cache) hoặc nén trọng số, vì không đo cách mô hình dùng ngữ cảnh. Áp dụng: stt 4, 94, 95, 100, 110 chuyển từ loại sang đọc toàn văn. Các dòng KV cache và nén trọng số giữ E2.
- **Q3. Mô hình thị giác-ngôn ngữ và đa phương thức.** Không tính là LLM theo I1. Ghi E1 (không phải E2). Áp dụng: stt 54, 128, 130, 131, 133, 137, 147, 163, 168 đổi mã từ E2 sang E1. Bài liên quan có thể dùng làm tài liệu nền nhưng không đưa vào; ghi "liên quan nhưng không trích".
- **Q4. Từ chối trả lời.** Giữ khi từ chối gắn với thiếu bằng chứng hoặc thiếu dữ kiện trong đầu vào (câu không trả lời được, bằng chứng truy xuất không đủ, tài liệu dài). Loại E2 khi từ chối theo độ bất định, hiệu chỉnh, tri thức tham số hoặc an toàn mà không đo ngữ cảnh. Áp dụng: giữ 115, 118, 125, 135, 139; chuyển sang loại E2: 119, 120, 122, 127, 132, 136, 138, 141; người kiểm đọc tóm tắt rồi quyết 114, 116, 117, 126.
- **Q5. Bộ truy xuất và chia đoạn ngữ cảnh mã.** Giữ vào đọc toàn văn nếu bài đánh giá tác động lên kết quả sinh mã, vì I2 có "chọn lọc ngữ cảnh". Áp dụng: 18 dòng truy xuất mã giữ nguyên; stt 47 (chia đoạn cho RAG) chuyển từ loại sang đọc toàn văn cho nhất quán với stt 81.
- **Q6. Các điểm nhỏ.** Bài quan điểm ghi E3 (stt 218 chuyển sang loại; stt 199 mở DOI xem có thực nghiệm không rồi quyết). Bài huấn luyện thuần ghi E2 (stt 28 chuyển sang loại). Gói mã hoặc dữ liệu không phải bài báo ghi E3, trừ khi là artifact của bài đã chọn (E4); áp dụng cho stt 19 và 21, mở DOI xác nhận. stt 53 chuyển từ loại sang đọc toàn văn.

Tác động ước tính lên gợi ý: giữ 110 giảm còn khoảng 100 (17 dòng giữ chuyển sang loại: Q1 có 7, Q4 có 8, cộng stt 218 và 28; 7 dòng loại chuyển sang đọc toàn văn: 4, 94, 95, 100, 110, 47, 53), chưa tính stt 199 và 11 dòng "cần xem". Số cuối cùng do người kiểm quyết.

Ghi chú sửa: bản đề xuất đầu ghi "16 dòng giữ chuyển sang loại"; đếm lại là 17. Kết quả vẫn khoảng 100 dòng giữ.

Các dòng quy tắc chưa nêu tên, người kiểm tự áp quy tắc: 151 (theo Q3); 123 và 129 (theo Q4); 13 và 92 (giữ, phân vân, thông tin đã đủ); 221 và 223 (loại E1, I2 có mục tái lập đánh giá; xét theo ngữ cảnh ứng dụng); 140, 159, 166 và 212 (gợi ý loại dù không có tóm tắt, đọc lướt tên hoặc mở DOI).

**19/12/2026, kết quả vòng 1 và hoãn vòng 2 (nhóm trưởng Luyen Nguyen Tien quyết).**

- **Kết quả vòng 1:** người kiểm quyết định đủ 226 dòng: 103 giữ, 123 loại (E1 42, E2 57, E3 18, E4 6). So với gợi ý của AI, người kiểm đổi 27/215 quyết định và đổi mã ở 9 dòng. 16 dòng cuối điền theo đề xuất của AI sau khi tra tóm tắt (`tom_tat_bo_sung_vong1.md`), người kiểm xác nhận; các dòng này có ghi chú ở cột `ghi_chu`.
- **Hoãn vòng 2 (bước 2 của Quy trình):** chưa đọc toàn văn 103 bài qua vòng 1. Nhóm sẽ tự đọc sau; khi đọc thì thêm cột `quyet_dinh_toan_van` vào `sang_loc_vong1.csv`.
- **Lý do:** nhận xét lần 2 của giảng viên yêu cầu nguồn ngoài arXiv, tiêu chí chọn và loại, số bài qua mỗi bước và sơ đồ lọc. Yêu cầu đọc toàn văn trong nhận xét chỉ áp dụng cho ba bài Jia, Trace Gadgets và TraceEval (việc T2). Bước đọc toàn văn 103 bài là do nhóm tự đặt trong quy trình ngày 17/12.
- **Cách báo cáo:** sơ đồ lọc ở Phụ lục D dừng ở "qua sàng lọc tên và tóm tắt: 103". Báo cáo ghi rõ chưa đọc toàn văn và nêu điều này trong phần hạn chế; không ghi 103 bài là "được đưa vào".
