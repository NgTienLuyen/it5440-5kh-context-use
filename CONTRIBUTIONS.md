# Đóng góp của từng thành viên

**Tình trạng khi gắn tag `IT5440-FINAL-20261223` (24/12/2026):** chưa thành viên nào xác nhận dòng của mình; các chỗ **[chưa bổ sung]** chưa có thông tin. Nếu được bổ sung sau, thay đổi sẽ nằm ở commit sau tag này.

**Cách đọc tệp này.** Cột "Kiểm được từ kho" chỉ ghi những gì có tệp, commit hoặc bản xác nhận trong kho. Chỗ ghi **[chưa bổ sung]** là phần chỉ người đó biết; người soạn không đoán thay. Mã của S2, S3, S4, S5 và P được nhập vào kho này trong một commit (`7e0c9d8`, 28/11/2026, do nhóm trưởng đẩy), nên lịch sử làm việc của từng người nằm ở kho gốc.

**Tỷ lệ 14,3% mỗi người** (Bảng B.1 của báo cáo) là thỏa thuận chia đều của nhóm. Tỷ lệ này không tính từ số giờ, số commit hay khối lượng, và không có nghĩa là phần việc như nhau.

| Thành viên | Vai trò | Kiểm được từ kho | Phần AI hỗ trợ và cách kiểm | Còn thiếu |
|---|---|---|---|---|
| **Nguyễn Tiến Luyện** (nhóm trưởng) | S1; phân tích tổng hợp; bài báo, báo cáo, slide; đóng gói kho | `Code/S1_semtrace_dep/`, `Code/analysis/`, `Paper_publish/`, `Report/`, `Slide/`; sàng lọc 226 bài (`Paper_references/search_log/sang_loc_vong1.csv`); 51 trong 53 commit tính đến `85e47d9` | Mã và phần lớn văn bản do Claude Code soạn (xem [`AI_USAGE.md`](AI_USAGE.md)); kiểm bằng `run_all.py`, kiểm thử, đối chiếu số giữa các bản | [chưa bổ sung] phần tự viết hoặc tự quyết định đáng kể, ví dụ thiết kế S1, chọn giả thuyết |
| **Nguyễn Đức Thịnh** | Người duyệt thứ nhất bộ chấm S3; rà soát bài báo và báo cáo | Phiếu vòng 2: `Code/S3_repo_context_strategies/audit/round2/S3_audit_v2_Thịnh_GoogleSheets.xlsx` (40 bản ghi, khớp bộ chấm 38/40); vòng 1: `audit/S3_audit_Thịnh.xlsx` (nhóm trưởng nhập lại) | Phiếu do Thịnh tự chấm | [chưa bổ sung] biên bản rà soát bài báo và báo cáo: ngày, bản đã đọc, góp ý, chỗ đã sửa theo |
| **Nguyễn Ngọc Tuấn** | S3 | Kho gốc [tuannt2906/code-context-benchmark](https://github.com/tuannt2906/code-context-benchmark), commit `cc3e4e6`; ở đây: `Code/S3_repo_context_strategies/` (`ccbench/`, `fixture_repo/frostline/`, 64 câu hỏi, `docs/`); phiếu đọc toàn văn [27] | Claude Code hỗ trợ kiểm tra bộ chấm và phân tích lỗi (Phụ lục A) | [chưa bổ sung] phần mã, phần câu hỏi và gold do AI soạn; cách đã kiểm |
| **Vũ Ngọc Vinh** | S2; kiểm tra bản hội nghị | Kho gốc [ngocvinhvu/Principles-of-Program-Analysis](https://github.com/ngocvinhvu/Principles-of-Program-Analysis), commit `cf1f333`; ở đây: `Code/S2_toolz_real_code/`; phiếu đọc toàn văn [43]; xác nhận đã kiểm tra bản hội nghị (20/12/2026, ghi trong thư giải trình lần 2) | Claude Code hỗ trợ viết pipeline và tóm tắt tài liệu (Phụ lục A) | [chưa bổ sung] phần mã do AI soạn; cách đã kiểm |
| **Lattana Aphixay** | P, S5; thu thập tài liệu tham khảo | Kho gốc [infinityrbx/it5440-5kh-local-runs](https://github.com/infinityrbx/it5440-5kh-local-runs); ở đây: `Code/P_replication_ollama/`, `Code/S5_fixed_filler_local/`; commit `2133e9c` (45 PDF tham khảo) | Commit `2133e9c` có Claude đồng tác giả; việc dùng AI ở mã P, S5 chưa được ghi | [chưa bổ sung] phần AI soạn trong `pilot.py`, `REPORT.md`; cách đã kiểm |
| **Trần Thanh Lâm** | Người duyệt thứ hai bộ chấm S3; kiểm tra tái lập | Phiếu vòng 2: `audit/round2/S3_audit_v2_Lâm_GoogleSheets.xlsx` (40 bản ghi, khớp bộ chấm 37/40); vòng 1: `audit/S3_audit_Lâm.xlsx` (nhóm trưởng nhập lại) | Phiếu do Lâm tự chấm | [chưa bổ sung] nhật ký chạy `run_all.py`: ngày, máy, phiên bản Python, kết quả; lưu vào `Evidence/logs/` (xem dưới) |
| **Nguyễn Văn Hiếu** | S4 | Kho gốc [hieunv183534/llm4code-benmark](https://github.com/hieunv183534/llm4code-benmark); ở đây: `Code/S4_scale_ladder_indirect_calls/` (bộ sinh, `prereg.json` ghi 16/11/2026, 880 truy vấn, 15 bài kiểm thử); phiếu đọc toàn văn [28] | Việc dùng AI ở mã S4 chưa được ghi | [chưa bổ sung] phần AI soạn; cách đã kiểm |

Commit `4a8c32c` (28/11/2026, viết lại README) mang tên tác giả git "Phuong Ngo", đến từ pull request số 1 của tài khoản `ngocvinhvu`. **[chưa bổ sung]** ai là người dùng tên git này.

## Ai kiểm mã của S2 và S3

- Phụ lục A của báo cáo ghi Nguyễn Tiến Luyện là người kiểm tra phần dữ liệu và nhật ký của S2, S3.
- Dấu vết kiểm tra có trong kho: chấm lại toàn bộ nhật ký S3 từ phản hồi gốc, tái hiện 66/66 ô (`Code/analysis/03_cross_study/s3_rescore.py`); 26 bài kiểm thử của S3; phân tích lại ngoại tuyến của S2 (`Code/S2_toolz_real_code/reanalysis_offline/`).
- Kho **không** có biên bản đọc mã S2 hoặc S3 do người thứ hai thực hiện. [chưa bổ sung] nếu đã làm: ai, ngày nào, tệp nào.

## Nhật ký chạy lại của Lâm

Lâm chạy trên máy của mình rồi thêm tệp vào `Evidence/logs/`:

```bash
python Code/analysis/run_all.py | tee Evidence/logs/run_all_Lam.txt
python Evidence/check_evidence.py | tee -a Evidence/logs/run_all_Lam.txt
```

Ghi ở đầu tệp: ngày, máy, hệ điều hành, phiên bản Python, commit (`git rev-parse HEAD`).

## Xác nhận

Mỗi người tự đọc dòng của mình, điền phần còn thiếu, rồi ghi ngày. Nhóm trưởng không ghi thay.

| Thành viên | Đã đọc và đồng ý (ngày) |
|---|---|
| Nguyễn Tiến Luyện | chưa xác nhận |
| Nguyễn Đức Thịnh | chưa xác nhận |
| Nguyễn Ngọc Tuấn | chưa xác nhận |
| Vũ Ngọc Vinh | chưa xác nhận |
| Lattana Aphixay | chưa xác nhận |
| Trần Thanh Lâm | chưa xác nhận |
| Nguyễn Văn Hiếu | chưa xác nhận |
