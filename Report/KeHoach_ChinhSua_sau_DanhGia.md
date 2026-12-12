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
| A8 | Mối đe dọa mới: trần qwen3.5-9B, tập con $u$ ở S3, harness Claude CLI, loại P post hoc, chưa có người duyệt bộ chấm S3 | ✅ | Mục Threats / 5.4 ở mọi bản |
| A9 | Bản hội nghị 10–12 trang và phụ lục trực tuyến | ✅ | `Paper_publish/main_conference_ieee.pdf` (11 trang), `appendix_online.pdf` (24 mục) |
| A10 | Đồng bộ một bộ số, một bộ khẳng định | ✅ (trừ slide) | IEEE 23 tr., Springer 35 tr., tiếng Việt 22 tr., báo cáo 68 tr., README. Slide tiến độ lần 1, 2 là bản ghi lịch sử nên giữ nguyên; slide bảo vệ cuối kỳ sẽ làm theo bộ số mới |

## Nhóm B. Cần chạy lại mô hình — ⏸ ĐỂ SAU (quyết định ngày 12/12/2026)

Nhóm quyết định không chạy lại mô hình ở giai đoạn tiểu luận. Khẳng định "hồ sơ vị trí gắn với họ mô hình" đã được thu hẹp (checklist mục 4, vế "hoặc đã thu hẹp"), nên không còn khẳng định nào phụ thuộc vào các lần chạy này. Các việc dưới đây chỉ thực hiện khi chuẩn bị nộp hội nghị; chúng không chặn việc bảo vệ tiểu luận hay nộp arXiv.

| # | Việc | Người, máy | Trạng thái |
|---|---|---|---|
| B1 | Hiệu chỉnh độ khó cho qwen3.5-9B (C0 ≈ 60–70%), chạy C0 và C1 ba vị trí, 4K và 16K, 50 mục | Lattana, M2 Pro | ⏸ |
| B2 | Lặp ba lần các ô then chốt S4 (7B, 14B); tăng lên 100 mục cho so sánh đầu–giữa | Hiếu, M4 Pro | ⏸ |
| B3 | Thêm một họ mô hình ngoài Qwen và Qwen2.5-Coder-32B | M4 Pro 48 GB | ⏸ |
| B4 | Chạy Self-Route (tín hiệu từ chối của 14B), LongCodeZip | theo phân công | ⏸ |

## Nhóm C. Nhóm tự quyết hoặc tự điền — ⬜ CHƯA LÀM (ưu tiên tiếp theo: C2, C1)

| # | Việc | Gợi ý người làm | Trạng thái |
|---|---|---|---|
| C1 | Người thật duyệt 40 bản ghi S3 (`human_verdict`), tính đồng thuận và κ | Thịnh và Lâm (độc lập; Tuấn là tác giả S3 nên không duyệt) | ⬜ |
| C2 | Điền `[CẦN]`: tỷ lệ % đóng góp; CRediT; người kiểm tra Phụ lục A; tác giả, liên kết [25], [26], [49] (nhiệm vụ của Thịnh, Lâm đã giao theo C1, 12/12/2026) | Cả nhóm (form: `Bao_cao/C2_ThongTinCanDien.md`) | ⚠️ |
| C3 | Nhà cung cấp endpoint, mã mô hình, ngày truy cập của DeepSeek-V4-Flash và Qwen3.6-27B (S2) | Vinh | ⬜ |
| C4 | Xin đồng ý của giảng viên và CMC University về danh sách tác giả; khai báo dùng AI theo nơi nộp | Luyện | ⬜ |
| C5 | Zenodo DOI cho `Code/` và benchmark frostline | Luyện | ⬜ |

## Đối chiếu checklist cuối bản đánh giá

| # | Mục | Trạng thái |
|---|---|---|
| 1 | Không còn `[CẦN]`, `[TODO]` | ⚠️ còn mục của nhóm C |
| 2 | Code Comprehensor [8] đủ thông tin và được trích | ✅ |
| 3 | Định vị so với Joren 2025, RAGChecker; bảng từ khóa; nhật ký tìm kiếm | ✅ |
| 4 | "Họ mô hình, không phải quy mô" đã kiểm hoặc đã thu hẹp | ✅ đã thu hẹp (kiểm bằng thực nghiệm ở B1 để sau) |
| 5 | $u$ ở S3 theo mức hoặc tập chung; $a$ theo gold vết | ✅ |
| 6 | Gộp D có P (chính) và bỏ P (độ nhạy); không quy cho V1 | ✅ |
| 7 | C3 và S4-H4 là cận trên / đúng theo cấu tạo | ✅ |
| 8 | 40 bản ghi S3 có người duyệt | ⬜ (C1) |
| 9 | Mục triết lý khoa học; đóng góp C1–C5 | ✅ |
| 10 | Mã mô hình, ngày truy cập, nhà cung cấp; harness Claude CLI | ⚠️ harness đã nêu; endpoint S2 chờ C3 |
| 11 | Tác giả được đồng ý; CRediT; khai báo AI có người kiểm tra | ⚠️ đã có mục khai báo AI; chờ C2, C4 |
| 12 | Bản hội nghị 10–12 trang; Zenodo DOI | ⚠️ bản hội nghị xong; DOI chờ C5 |

Tổng: 7/12 xong, 3/12 làm một phần, 2/12 chưa làm (mục 1 và 8, đều thuộc nhóm C; không cần chạy lại mô hình).
