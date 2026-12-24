# Trả lời góp ý của giảng viên

Tệp này tóm tắt ba lần góp ý của PGS. TS. Huỳnh Quyết Thắng và cách nhóm xử lý. Bản đầy đủ theo từng ý kiến: [thư giải trình lần 1](Report/GiaiTrinh_ChinhSua_theo_NhanXet_5KH_KHMT2.pdf) (14/12/2026) và [lần 2](Report/GiaiTrinh_Lan2_5KH_KHMT2.pdf) (20/12/2026). Hai thư đó giữ nguyên như lúc gửi, nên vẫn ghi kết luận cũ về câu L4; kết luận hiện tại nằm ở phần lần 3 dưới đây.

Trạng thái: **xong**, **một phần** (nêu rõ phần còn lại), **chưa làm** (nêu lý do).

## Lần 1 (07/12/2026)

| Góp ý | Cách xử lý | Trạng thái |
|---|---|---|
| "Họ mô hình, không phải quy mô" vượt dữ liệu, vì qwen3.5-9B gần trần | Bỏ khẳng định; chỉ còn "không đổi chiều theo quy mô trong họ Qwen2.5-Coder" | xong |
| u = 88–100% ở S3 tính trên các tập câu khác nhau | Thay bằng u trên tập câu chung (92–100%) và u theo mức L1–L5 | xong; cách đọc L4 được sửa lại ở lần 3 |
| Loại P khỏi phân tích gộp D sau khi thấy dữ liệu | Phân tích có P là chính, bỏ P là độ nhạy; nguyên nhân D < 0 ở P ghi là chưa xác định | xong |
| 40 bản ghi kiểm tra bộ chấm S3 chưa có người duyệt | Thịnh và Lâm duyệt độc lập, 40/40 | xong; làm lại ở lần 2 vì thiết kế phiếu yếu |
| Tìm tài liệu không lặp lại được; thiếu Joren, RAGChecker, Bean; bài được giao thứ tư chưa xử lý | Bảng từ khóa, nhật ký tìm kiếm arXiv; thêm và định vị so với các bài này; trích Code Comprehensor ở mọi bản | xong |
| Đóng góp chưa tách rõ, chưa có triết lý khoa học | Viết lại C1–C5; thêm năm nguyên tắc | xong |
| Cần bản hội nghị; chỗ trống "[CẦN]", "[TODO]" | Bản 10 + 2 trang kèm phụ lục trực tuyến; điền hết chỗ trống | xong |
| Chạy lại qwen3.5-9B sau khi hiệu chỉnh; lặp ba lần ô then chốt; thêm họ ngoài Qwen | Thu hẹp khẳng định | chưa làm; ở [`Research/`](Research) |

## Lần 2 (15/12/2026)

| Góp ý | Cách xử lý | Trạng thái |
|---|---|---|
| Nửa sau RQ5 chưa có thí nghiệm | Mô phỏng định tuyến trên nhật ký S4-B: 14B 15/40 so với 23/40 | xong ở dạng mô phỏng, post hoc |
| Duyệt bộ chấm S3 yếu: thứ tự đoán được, mẫu dễ | Vòng 2: 40 bản ghi mới, 22 ca khó, xáo trộn riêng cho từng người; 39/40, κ = 0,95; phát hiện 2 bản ghi bộ chấm sai | xong; phiếu vẫn để lộ đáp án trích ra |
| Phân rã theo gold vết sai ở 16 câu L5 | Sửa cho 20 câu không có vết, kèm độ nhạy n = 44; tính lại mọi bảng | xong |
| Câu về độ nhạy của D trong README | Ghi đúng theo `v2.json` | xong |
| Tìm tài liệu ngoài arXiv, có sàng lọc | OpenAlex: 800 kết quả, sàng lọc 226 bài, 103 bài qua | một phần: chưa đọc toàn văn 103 bài |
| Đọc toàn văn [27], [28], [43] | Tuấn, Hiếu, Vinh đọc; sửa các câu mô tả ba bài | xong |
| C2, nguyên tắc 3 và 4 nói rộng hơn việc đã làm | Phát biểu lại đúng phạm vi | xong |
| Bản ẩn danh, DOI, người kiểm tra thứ hai cho phần AI soạn | Bản ẩn danh; Zenodo 10.5281/zenodo.25443389; Vinh kiểm tra bản hội nghị | một phần: chưa có kho ẩn danh, chưa nộp arXiv |

## Lần 3 (góp ý cuối, sửa ngày 23/12/2026)

| Góp ý | Cách xử lý | Ở đâu | Trạng thái |
|---|---|---|---|
| Kết luận L4 sai: u = 33% là do gold viết tay chưa đủ, không phải nút thắt sử dụng | Bảng bốn điều kiện: 0/12, 4–5/12, 12/12, 12/12. Bỏ L4 khỏi ngoại lệ về sử dụng ở mọi bản, README và slide | Báo cáo mục 5.2.2, Bảng 5.8; IEEE Bảng XI; slide 16 | xong |
| Bảng chéo gold viết tay × gold theo vết | 108 / 70 / 3 / 171 cặp; 70 cặp tách thành L1–L3 (63) và L4 (7) | Báo cáo Bảng 5.9; IEEE Bảng XII; slide 16 | xong |
| Tách ba khái niệm: gold viết tay, mã được thực thi, tập đủ để trả lời | Đoạn định nghĩa với hai ca L4-08 và L4-01 | Báo cáo mục 4.2.1; IEEE "What counts as sufficient evidence" | xong |
| "Khoảng cách nằm ở a" sai với BM25 và DGC | Tách ΔAcc thành phần do a, u, g kèm công thức | Báo cáo mục 5.2.2, Bảng 5.7; IEEE Bảng X; slide 15, 35 | xong |
| V nhị phân | Độ chính xác theo tỷ lệ gold có mặt | Báo cáo Bảng 5.10; IEEE Bảng XIII; slide 35 | xong |
| Kiểm lại gold sau khi có kết quả (post hoc): 50/64 câu đủ, 431/432 so với 31/52 | Đưa vào đoạn post hoc về gold | Báo cáo mục 5.2.2; IEEE mục RQ2 | xong |
| Trích ContextBench; câu về lượt tìm OpenAlex trong bài tiếng Anh | Thêm vào Related Work | IEEE mục Related Work; báo cáo [53] | xong |
| Cả hai bảng do script sinh ra, nằm trong `run_all.py` | Bước `03_cross_study/s3_sufficiency.py` | `Code/analysis/` | xong |
| Bảng bằng chứng, có cả giả thuyết thất bại | 22 dòng đã chạy, 3 dòng dự kiến, kèm script đối chiếu số | [`Evidence/`](Evidence) | xong |
| Định hướng nghiên cứu, ma trận tính mới | Câu hỏi, điều kiện bác bỏ, thí nghiệm, nơi công bố, kế hoạch | [`Research/`](Research) | một phần: chưa chốt người tiếp tục |
| Đóng góp từng người kèm tệp, commit; phần AI viết | Ghi những gì kiểm được từ kho; phần còn lại chờ từng người điền | [`CONTRIBUTIONS.md`](CONTRIBUTIONS.md), [`AI_USAGE.md`](AI_USAGE.md) | một phần: chờ bảy thành viên xác nhận |
| Mã nguồn LaTeX trong kho | Mọi bản, kèm `build.sh`; đã biên dịch thử từ bản sao sạch | [`Paper_publish/latex/`](Paper_publish/latex) | xong |
| Mã băm khóa duyệt không khớp trên Linux | Script nhận cả CRLF và LF; `.gitattributes` giữ CRLF cho tệp khóa; ghi cả hai mã băm và lý do | `Code/S3_repo_context_strategies/audit/round2/` | xong |
| Văn bản cũ trong `Code/README.md`, `STUDY.md`, README | Đổi sang năm RQ hiện tại và số bảng mới; bỏ câu "DOI sẽ được bổ sung"; thêm liên kết | các tệp tương ứng | xong |
| Slide bảo vệ khoảng 20 trang chính, ghi người trình bày | 25 trang chính (kể cả bìa, mục lục, cảm ơn), 28 trang phụ lục; người trình bày ghi "dự kiến" ở slide 3 | [`Slide/`](Slide) | một phần: nhóm chốt người trình bày |
| Dựng lại gold L4; các lần chạy mới | Để sau học phần | [`Research/`](Research) | chưa làm |

**Phiên bản cuối:** tag `IT5440-FINAL-20261223`, gắn ngày 24/12/2026; tên tag lấy theo thông báo của học phần. Khi gắn tag, `CONTRIBUTIONS.md` chưa được các thành viên xác nhận, và chưa có nhật ký chạy lại do Trần Thanh Lâm tự chạy.

Không có lần chạy mô hình mới nào ở lần 3. Mọi số liệu mới được tính từ nhật ký thô đã có. Bài báo chưa nộp ở nơi nào.
