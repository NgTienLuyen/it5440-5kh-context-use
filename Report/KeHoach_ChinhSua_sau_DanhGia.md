# Kế hoạch chỉnh sửa sau đánh giá của giảng viên (07/12/2026)

Nguồn: `DanhGia_NhomKHMT2_5KH_ContextUse.docx` (điểm trung bình ≈ 7,8). Ký hiệu: ✅ xong · ⚠️ làm một phần · ⬜ chưa làm · ⏸ để sau.

## Nhóm A. Sửa từ dữ liệu và tài liệu sẵn có — ✅ HOÀN THÀNH (07/12/2026)

| # | Việc | Trạng thái | Bằng chứng |
|---|---|---|---|
| A1 | S3: $u$, $g$ theo mức L1–L5; trên tập câu chung đủ bằng chứng ở BM25 và DGC; $a$ theo gold từ vết | ✅ | `Code/analysis/03_cross_study/s3_dec_v2.py`; bảng mới trong mọi bản bài báo và báo cáo (Bảng 5.5, 5.6) |
| A2 | Gộp D: có P là kết quả chính; bỏ P và bỏ từng lần chạy là phân tích độ nhạy; không quy cho V1 | ✅ | `synth_v2.py` (khóa `D_without_P`, `D_leave_one_out` trong `v2.json`) |
| A3 | Thu hẹp khẳng định: "họ mô hình" để ngỏ (qwen3.5-9B gần trần); C3 là cận trên; S4-H4 đúng theo cấu tạo; ngoại lệ L4 | ✅ | Tóm tắt, Kết quả, bảng giả thuyết, Thảo luận, Kết luận ở cả 4 bản |
| A4 | Tài liệu mới, kiểm tra trên arXiv: [8] Code Comprehensor (ICSME 2026), Joren 2025, RAGChecker, Bean 2025, Long Code Arena, Agentless, AbstentionBench; nền triết lý: Shadish, Popper, OSC 2015, Ioannidis | ✅ | Báo cáo [8], [51]–[60]; `refs_khung.bib` (64 mục) |
| A5 | Bảng từ khóa song ngữ (15 cặp) và nhật ký tìm kiếm chạy thật | ✅ | Báo cáo Bảng 2.1, Phụ lục D; `Paper_references/search_log/` (chạy lại bằng `arxiv_search.py`) |
| A6 | Mục Triết lý khoa học (5 nguyên tắc, mỗi nguyên tắc chỉ ra chỗ thể hiện) | ✅ | Báo cáo Mục 1.5; đoạn "Methodological stance" / "Lập trường phương pháp" trong bài báo |
| A7 | Đóng góp C1–C5 và bộ 5 RQ (theo gợi ý ở Kịch bản 2) | ✅ | Mục 1.2, 1.3 báo cáo; Giới thiệu và bảng RQ của bài báo; Kết quả sắp theo RQ1–RQ5 |
| A8 | Mối đe dọa mới: trần qwen3.5-9B, tập con $u$ ở S3, harness Claude CLI, loại P post hoc, kết quả người duyệt bộ chấm S3 (cập nhật 12/12/2026) | ✅ | Mục Threats / 5.4 ở mọi bản |
| A9 | Bản hội nghị 10–12 trang và phụ lục trực tuyến | ✅ | `Paper_publish/main_conference_ieee.pdf` (11 trang), `appendix_online.pdf` (25 mục) |
| A10 | Đồng bộ một bộ số, một bộ khẳng định | ✅ | IEEE 24 tr., Springer 37 tr., tiếng Việt 23 tr., báo cáo 70 tr., README. Slide tiến độ lần 1, 2 giữ nguyên làm bản ghi lịch sử; slide bảo vệ `Slide/Slide_BaoVe_IT5440_5KH_KHMT2_final.pptx` (56 slide, 12/12/2026) theo bộ số mới, có slide "Những điểm đã chỉnh sửa sau đánh giá" |

## Nhóm B. Cần chạy lại mô hình — ⏸ ĐỂ SAU (quyết định ngày 12/12/2026)

Nhóm quyết định không chạy lại mô hình ở giai đoạn tiểu luận. Khẳng định "hồ sơ vị trí gắn với họ mô hình" đã được thu hẹp (checklist mục 4, vế "hoặc đã thu hẹp"), nên không còn khẳng định nào phụ thuộc vào các lần chạy này. Các việc dưới đây chỉ thực hiện khi chuẩn bị nộp hội nghị; chúng không chặn việc bảo vệ tiểu luận hay nộp arXiv.

| # | Việc | Người, máy | Trạng thái |
|---|---|---|---|
| B1 | Hiệu chỉnh độ khó cho qwen3.5-9B (C0 ≈ 60–70%), chạy C0 và C1 ba vị trí, 4K và 16K, 50 mục | Lattana, M2 Pro | ⏸ |
| B2 | Lặp ba lần các ô then chốt S4 (7B, 14B); tăng lên 100 mục cho so sánh đầu–giữa | Hiếu, M4 Pro | ⏸ |
| B3 | Thêm một họ mô hình ngoài Qwen và Qwen2.5-Coder-32B | M4 Pro 48 GB | ⏸ |
| B4 | Chạy Self-Route (tín hiệu từ chối của 14B), LongCodeZip | theo phân công | ⏸ |

## Nhóm C. Nhóm tự quyết hoặc tự điền — ⚠️ CÒN C5 (cập nhật 12/12/2026)

| # | Việc | Gợi ý người làm | Trạng thái |
|---|---|---|---|
| C1 | Người thật duyệt 40 bản ghi S3 (`human_verdict`), tính đồng thuận và κ | Thịnh và Lâm (độc lập; Tuấn là tác giả S3 nên không duyệt) | ✅ cả hai đồng ý với bộ chấm 40/40, κ = 1,0 (nhóm trưởng xác nhận 12/12/2026); đã ghi vào báo cáo và 4 bản bài báo. Kết quả nhóm trưởng nhập lại từ phiếu gốc: `audit/ket_qua_nhap_lai.csv`; `tinh_dong_thuan.py` cho `audit_result.json` (40/40, κ = 1,0 cho cả hai cặp với bộ chấm và giữa hai người); phiếu gốc lưu ngoài kho |
| C2 | Điền `[CẦN]`: tỷ lệ % đóng góp; CRediT; người kiểm tra Phụ lục A; tác giả, liên kết [25], [26], [49] | Cả nhóm (form: `Bao_cao/C2_ThongTinCanDien.md`) | ✅ không còn `[CẦN]`/`[TODO]` ở báo cáo và cả 4 bản bài báo (rà soát 12/12/2026: điền Funding, Competing Interests ở bản Springer; thêm Data Availability, Author Contributions (CRediT), Use of AI Tools ở bản IEEE, Springer, hội nghị và tiếng Việt) |
| C3 | Nhà cung cấp endpoint, mã mô hình, ngày truy cập của DeepSeek-V4-Flash và Qwen3.6-27B (S2) | Vinh | ✅ mã mô hình và thời gian chạy (23:06 11/11 – 05:36 12/11/2026) lấy từ nhật ký; endpoint tương thích OpenAI trên máy chủ riêng của một doanh nghiệp, tên đơn vị không công bố vì bảo mật |
| C4 | Xin đồng ý của giảng viên và CMC University về danh sách tác giả; khai báo dùng AI theo nơi nộp | Luyện | ✅ giảng viên đã đồng ý danh sách tác giả, kể cả đơn vị CMC University (12/12/2026); khai báo dùng AI có người kiểm tra ở mọi bản |
| C5 | Zenodo DOI cho `Code/` và benchmark frostline | Luyện | ⬜ |

## Đối chiếu checklist cuối bản đánh giá

| # | Mục | Trạng thái |
|---|---|---|
| 1 | Không còn `[CẦN]`, `[TODO]` | ✅ |
| 2 | Code Comprehensor [8] đủ thông tin và được trích | ✅ |
| 3 | Định vị so với Joren 2025, RAGChecker; bảng từ khóa; nhật ký tìm kiếm | ✅ |
| 4 | "Họ mô hình, không phải quy mô" đã kiểm hoặc đã thu hẹp | ✅ đã thu hẹp (kiểm bằng thực nghiệm ở B1 để sau) |
| 5 | $u$ ở S3 theo mức hoặc tập chung; $a$ theo gold vết | ✅ |
| 6 | Gộp D có P (chính) và bỏ P (độ nhạy); không quy cho V1 | ✅ |
| 7 | C3 và S4-H4 là cận trên / đúng theo cấu tạo | ✅ |
| 8 | 40 bản ghi S3 có người duyệt | ✅ 40/40, κ = 1,0 |
| 9 | Mục triết lý khoa học; đóng góp C1–C5 | ✅ |
| 10 | Mã mô hình, ngày truy cập, nhà cung cấp; harness Claude CLI | ✅ (nhà cung cấp S2 nêu ở mức "máy chủ riêng của doanh nghiệp" vì bảo mật) |
| 11 | Tác giả được đồng ý; CRediT; khai báo AI có người kiểm tra | ✅ giảng viên đồng ý danh sách tác giả; khai báo AI có người kiểm tra, CRediT và tỷ lệ đóng góp ở mọi bản |
| 12 | Bản hội nghị 10–12 trang; Zenodo DOI | ⚠️ bản hội nghị xong; DOI chờ C5 |

Tổng (12/12/2026): 11/12 xong, 1/12 làm một phần (mục 12 chờ Zenodo DOI ở C5); không ảnh hưởng đến việc bảo vệ tiểu luận.

## Việc còn lại

1. Gửi email trả lời đánh giá cho giảng viên, kèm link kho mã (Luyện).
2. C5: Zenodo DOI (Luyện, khi nộp hội nghị); các bài báo hiện ghi DOI sẽ bổ sung ở bản chính thức.
3. Mỗi thành viên ôn phần mình cho buổi bảo vệ.
4. Nhóm B: để sau, khi chuẩn bị nộp hội nghị.

## Rà soát đối chiếu Phần I của bản đánh giá (12/12/2026)

- u trên tập câu chung ở S3: Haiku 94–100%, Sonnet 92–100% (Sonnet BM25 2K: 11/12); mọi câu tóm tắt chung đổi thành 92–100%; g theo gold vết ghi riêng từng mô hình (31–75% Haiku, 47–83% Sonnet).
- Slide 22, 24, 28, 31: bỏ cách nói "D âm ở P nhiều khả năng do V1"; thống nhất "nguyên nhân chưa xác định" như bài báo.
- Thêm định danh mô hình Claude (claude-haiku-5-5, claude-sonnet-5-5; 13/11/2026) và hệ quả thiên lệch chọn mẫu của S2 (oracle DeepSeek 93,8%).
- Thêm đoạn "What would change our conclusions" vào bản IEEE, Springer, tiếng Việt.
- Báo cáo: sửa ánh xạ khoảng trống → RQ ở Mục 2.3 theo bộ RQ mới; bỏ "(theo tóm tắt)" ở dòng Štorek; Mục 2.1 không còn mâu thuẫn với nhật ký tìm kiếm; ví dụ phân rã ở S3 dùng g = 17/44 nên ra đúng 56,2%.

## Rà soát đối chiếu Phần II của bản đánh giá (12/12/2026)

| Kịch bản | P0 | P1 | P2 |
|---|---|---|---|
| 1. Tài liệu | ✅ [8] trích ở mục dựng ngữ cảnh cấp repository, định vị DGC; Joren, RAGChecker, Bean và đoạn khác biệt của lăng kính $a\cdot u$; Bảng 2.1 (15 cặp); nhật ký tìm kiếm (Phụ lục D). Chưa có tiêu chí loại trừ chính thức và sơ đồ lọc, ghi là giới hạn | ✅ Long Code Arena, SWE-bench Lite, Agentless, AbstentionBench. Thông tin xuất bản chính thức cập nhật cho CRUXEval (ICML 2024), Found in the Middle (Findings ACL 2024), Serial Position Effects (Findings ACL 2025), Trace Gadgets (ASIA CCS 2026), RepoQA (ICML 2024 Workshop LCFM); các mục còn lại chưa có nơi đăng chính thức nên giữ arXiv. [25], [26] chờ Zenodo (C5) | ✅ bảng định vị theo sáu trục (báo cáo Bảng 2.3; IEEE, Springer, tiếng Việt; phụ lục trực tuyến A.25), mỗi ô lấy từ toàn văn bài gốc |
| 2. RQ, thực nghiệm | ✅ bộ 5 RQ; A1, A2; C1 (người duyệt 40/40) | ⏸ Nhóm B | ⏸ |
| 3. Đóng góp, triết lý | ✅ C1–C5; triết lý 5 nguyên tắc (báo cáo Mục 1.5, đoạn Methodological stance); thu hẹp C3 | ✅ đoạn "What would change our conclusions" ở mọi bản | – |
| 4. Bài báo | ✅ không còn chỗ trống; Tóm tắt, Kết luận đồng bộ; bản hội nghị 11 trang; mã mô hình, ngày, nhà cung cấp, harness; tác giả được đồng ý | ⚠️ Zenodo DOI (C5); ⏸ chạy bổ sung | ⏸ bản tạp chí |

## Rà soát phần tổng quan và mục "Thiên lệch và rò rỉ" (12/12/2026)

- Ba điểm kéo điểm xuống ở phần kết luận chung (diễn giải vượt dữ liệu, loại P post hoc, phần hoàn thiện chưa xong): đã xử lý ở A2, A3, C1, C2.
- `Code/S3_repo_context_strategies/docs/pilot_experiment_report.md` (câu thầy trích "chưa có người duyệt") và README của S3: thêm ghi chú cập nhật trỏ tới kết quả người duyệt trong `audit/`; nội dung gốc giữ làm bản ghi lịch sử.
- Quét lại toàn bộ 623 tệp trong kho: không có khóa API, token, đường dẫn cá nhân; siêu dữ liệu tệp Office không chứa email. Sửa tiêu đề siêu dữ liệu của báo cáo từ "Báo cáo tiến độ (v2)" thành "Báo cáo tiểu luận cuối kỳ".
- Thiên lệch tập "đủ bằng chứng" ở S3 lệch về câu dễ: đã nêu ở Threats (construct validity) và báo $u$ theo mức, trên tập chung.
