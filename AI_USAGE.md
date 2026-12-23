# Sử dụng công cụ trí tuệ nhân tạo

Khai báo này bổ sung cho Phụ lục A của báo cáo và mục "Use of AI Tools" của các bản bài báo. Các mô hình được **đánh giá** trong nghiên cứu (Qwen, DeepSeek, Claude Haiku và Sonnet ở S3) là đối tượng thực nghiệm, không nằm trong bảng dưới.

| Công cụ | Đã dùng để | Phạm vi | Người kiểm tra | Cách kiểm tra ghi nhận được |
|---|---|---|---|---|
| Claude Code (Anthropic) | Đọc tài liệu; đề xuất một phần khung phân tích, câu hỏi nghiên cứu, đóng góp; viết mã đánh giá và phân tích; **soạn phần lớn văn bản** của bài báo, báo cáo, slide, thư giải trình và các tệp `.md`; dịch | Mã S1, `Code/analysis/`; `Report/`, `Paper_publish/`, `Slide/`; tài liệu của kho | Nguyễn Tiến Luyện; Vũ Ngọc Vinh kiểm tra thêm bản hội nghị (xác nhận 20/12/2026) | Mọi số liệu tính lại từ nhật ký thô bằng `run_all.py`; 91 bài kiểm thử; đối chiếu số giữa các bản |
| Claude Code, tìm kiếm web | Tìm tài liệu bổ sung, đối chiếu thông tin xuất bản | Chương 2, danh mục tài liệu | Nguyễn Tiến Luyện | Đối chiếu với Crossref, OpenReview, PMLR, arXiv (14/12/2026) |
| Claude Code | Gợi ý giữ hoặc loại 226 bài khi sàng lọc OpenAlex | `Paper_references/search_log/sang_loc_vong1.csv` | Nguyễn Tiến Luyện | Quyết định ở cột riêng; người kiểm đổi 27 trong 215 quyết định |
| Công cụ AI và Claude Code | Soạn bản rà soát chi tiết ba bài [27], [28], [43] | `Paper_references/doc_toan_van/` | Tuấn [27], Hiếu [28], Vinh [43] | Ba người đọc toàn văn và xác nhận phiếu (19/12/2026) |
| Claude Code, do người phụ trách S2 và S3 dùng | S2: thẻ bài báo, hỗ trợ viết pipeline. S3: hỗ trợ kiểm tra bộ chấm, phân tích lỗi; Claude Sonnet chấm chéo 40 bản ghi mẫu | `Code/S2_toolz_real_code/`, `Code/S3_repo_context_strategies/` | Theo Phụ lục A: Nguyễn Tiến Luyện | Chấm lại từ phản hồi gốc, tái hiện 66/66 ô của S3; hai người duyệt 40 bản ghi (39/40) |

**Lần sửa ngày 23/12/2026** (sau góp ý lần 3): Claude Code viết `s3_sufficiency.py`, `check_evidence.py`, sửa các bản bài báo, báo cáo, slide và soạn các tệp `Evidence/`, `Research/`, `REVIEW_RESPONSE.md`, `CONTRIBUTIONS.md`, `INSTALL.md`, `REPRODUCE.md` và tệp này. Các số trùng với số giảng viên tự tính trong góp ý.

**Phiên bản mô hình ghi nhận được.** Cấu hình phiên `claude-sonnet-5-5` (theo Bảng A.1 của báo cáo); 50 commit ghi Claude Opus 5.5; lần sửa ngày 23/12/2026 dùng Claude Opus 5.6.

**Dấu vết trong git.** Commit có dùng Claude Code mang dòng `Co-Authored-By: Claude`. Tính đến commit `85e47d9` (20/12/2026): 50 trong 53 commit. Lệnh đếm: `git log --grep="Co-Authored-By: Claude" --oneline | wc -l`.

**Những việc AI không làm:**
- Đáp án của mọi benchmark lấy bằng thực thi mã, không do LLM sinh.
- Kết luận của người duyệt bộ chấm S3 ở cả hai vòng do Thịnh và Lâm đưa ra. Vòng 1: nhóm trưởng nhập lại từ phiếu gốc (lưu ngoài kho). Vòng 2: kho giữ nguyên bản xuất Google Sheets của từng người, script chỉ đọc.
- Quyết định cuối khi sàng lọc tài liệu do người ghi.

**Chưa kiểm được từ kho:** việc dùng AI ở mã của P, S4 và S5 không được ghi trong các tệp gốc. Người phụ trách bổ sung ở [`CONTRIBUTIONS.md`](CONTRIBUTIONS.md).
