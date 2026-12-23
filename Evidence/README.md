# Bảng bằng chứng

Bảng này nối từng khẳng định của bài báo và báo cáo với bảng/hình, dữ liệu nguồn và chương trình sinh ra số liệu, kể cả các giả thuyết **không** được ủng hộ.

**Kiểm tra nhanh các con số trong bảng:**

```bash
python Code/analysis/run_all.py       # sinh lại các tệp kết quả từ nhật ký thô, không gọi mô hình
python Evidence/check_evidence.py     # so các con số chính trích dưới đây với các tệp kết quả
python Evidence/tinh_mot_so.py s4     # đếm lại một con số thẳng từ bản ghi (s1, p, s2, s3, s4, s5, duyet)
```

**Trạng thái**

- **Đã kiểm chứng**: số liệu sinh lại được từ nhật ký thô, và giả thuyết được ghi trước khi chạy hoặc lặp lại qua nhiều lần chạy độc lập.
- **Thăm dò**: số liệu sinh lại được, nhưng phân tích không ghi trước (thăm dò hoặc post hoc) và chưa có lần chạy xác nhận.
- **Chưa tái lập được / không được ủng hộ**: giả thuyết đã nêu nhưng dữ liệu không ủng hộ, hoặc kết quả đổi khi bỏ một lần chạy.
- **Dự kiến**: chưa chạy.

"Đã kiểm chứng" không có nghĩa là đúng ngoài phạm vi đã đo: mã Python, ngữ cảnh đến 32K token, mỗi ô chạy một lần, mô hình mở đều thuộc dòng Qwen.

Nhãn phân tích: GT = ghi trước, TD = thăm dò, PH = post hoc. Số bảng IEEE theo `Paper_publish/main_ieee.pdf`, số bảng BC theo báo cáo trong `Report/`. Đường dẫn dữ liệu và chương trình tính từ `Code/`; `A/` là `Code/analysis/`.

| STT | Khẳng định khoa học | Bảng/hình trong bài | Dữ liệu nguồn | Chương trình tái lập | Trạng thái kiểm chứng |
|---|---|---|---|---|---|
| E1 | S1: thêm ≈3,7K token nhiễu cùng cấu trúc, Qwen2.5-Coder-7B giảm từ 29/60 (C0) còn 16, 5, 8 (đầu, giữa, cuối); đầu hơn giữa 13:2, p = 0,0074, Holm 0,015 (GT, S1-H1) | IEEE XIV, XXVI; BC 5.11 | `S1_semtrace_dep/logs/dev/scalar_qwen7b/` | `A/02_S1_statistics/rescore_all.py`, `stats_rescored.py` | Đã kiểm chứng |
| E2 | S1: cuối khác giữa: 6:3, p = 0,51 (GT, S1-H2) | IEEE XX, XXVI | như E1 | như E1 | **Không được ủng hộ** ở n = 60 |
| E3 | P: đầu hơn cuối 13:4, p = 0,049; thu gọn C3 đạt 37/50, ngang C0 34/50 (TD). C3 trùng tập cần thiết nên là cận trên | IEEE Hình 6, XXVII, XXVIII; BC 5.11 | `P_replication_ollama/results/` | `A/03_cross_study/pilot_analysis.py` | Thăm dò; C3 lặp lại ở S5 (31/50) |
| E4 | Dồn mã cần thiết ra cuối (C2) khôi phục mô hình 7B: P 13/50 (p = 0,65 so với C1 giữa); S5 0/50 ở 4K và 16K (TD, P-3) | IEEE XX, XVI; BC 5.13 | `P_replication_ollama/results/`, `S5_fixed_filler_local/pilot/results/q25c_*` | `pilot_analysis.py`; `A/04_meta_analysis_S4_S5/synth_v2.py` | **Không được ủng hộ**, lặp lại ở hai lần chạy |
| E5 | S4: khi có nhiễu, 14B hơn 7B +42,5 đ.p.t. [30,8; 54,2] trên 40 mục chung (GT, S4-H2) | IEEE XV; BC 5.12 | `S4_scale_ladder_indirect_calls/results/full_20261116_1027/` | `synth_v2.py` | Đã kiểm chứng (một lần chạy) |
| E6 | S4-B: khi thiếu bằng chứng (a = 0), 14B từ chối 24/40 và đoán sai 12; 7B từ chối 5 và đoán sai 23. C3ref hơn C3call: 23:0 và 10:0 (GT, S4-H4; đúng theo cấu tạo) | IEEE XIX; BC 5.15 | như E5 | `synth_v2.py` | Đã kiểm chứng (một lần chạy) |
| E7 | Tín hiệu từ chối đủ để định tuyến truy xuất: 14B đạt 15/40 so với 23/40 khi luôn đủ bằng chứng; 7B 1/40 so với 10/40 (PH, mô phỏng) | IEEE XX; BC mục 5.2.5 | như E5 | `S4_…/analysis/self_route_sim.py` | **Không được ủng hộ**; mô phỏng trên nhật ký sẵn có |
| E8 | Họ Qwen2.5-Coder ưu ái mã ở đầu: E gộp = −18,2 [−24,1; −12,2], I² = 0%, năm lần chạy; 14B vẫn E = −27,5, nên không đổi chiều theo quy mô trong họ này (PH) | IEEE XVII, Hình 4; BC 5.14, Hình 5.2 | S1, P, S4, S5 | `synth_v2.py` | Đã kiểm chứng qua năm lần chạy; phép gộp là post hoc. Đặc tính của họ mô hình: chưa kết luận |
| E9 | Mức giữa thấp ở Qwen2.5-Coder: D gộp = +9,3 [3,3; 15,3], I² = 45% (PH). Bỏ P: +11,8; bỏ một lần chạy khác: cận dưới từ −1,0 đến +1,5 | IEEE XVII, Hình 4; BC 5.14 | S1, P, S4, S5 | `synth_v2.py` (khóa `D_leave_one_out`) | **Chưa vững**: phụ thuộc lần chạy được gộp |
| E10 | S5: qwen3.5-9B có dạng chữ U ở 16K: 49, 39, 49/50; C2 đưa về 49/50 (TD). Mức giữa giảm từ 4K sang 16K 10:3, p = 0,09 | IEEE XVI; BC 5.13 | `S5_fixed_filler_local/pilot/results/q35_*` | `synth_v2.py` | Thăm dò; thay đổi theo độ dài chưa đủ ý nghĩa |
| E11 | S2: hai mô hình lớn trên mã thật không có mức giữa thấp đến 32K: D = +0,3 [−3,0; 3,5]; ưu thế cuối E = +6,0 [1,3; 10,8] (PH) | IEEE XVIII, Hình 5; BC 5.14 | `S2_toolz_real_code/experiments/results/main_*` | `A/03_cross_study/cross_analysis.py` | Thăm dò |
| E12 | S3: cùng ngân sách, chọn lọc có xếp hạng (BM25, DGC) hơn cắt đầu ngữ cảnh 33–50 đ.p.t. ở mọi ngân sách, hai mô hình; Holm p < 10⁻⁴ (GT) | IEEE VII, Hình 2, XXIII; BC 5.4, Hình 5.1 | `S3_repo_context_strategies/results/main_*` | `A/03_cross_study/s3_rescore.py`, `s3_analysis.py` | Đã kiểm chứng (một repository) |
| E13 | S3-H1a: DGC hơn BM25 ít nhất 10 đ.p.t. ở 2K, câu L3–L5: Haiku +14,6 (Holm 0,20), Sonnet −2,4 (GT) | IEEE XX | như E12 | `extra.py`; Holm trong `S3_…/results/combined_v1-20261113/report/summary.json` | **Không được ủng hộ** sau hiệu chỉnh |
| E14 | S3-H2a: DGC và BM25 tương đương (±5 đ.p.t.) khi đủ gold: 132/141 so với 97/101 (Haiku), 133/141 so với 100/101 (Sonnet) (GT). Trên tập câu chung, u = 92–100% (PH) | IEEE XX, VIII; BC 5.5 | như E12 | `s3_analysis.py`, `s3_dec_v2.py` | **Không đạt** tương đương; u trên tập chung: thăm dò |
| E15 | Gold viết tay **chưa đủ** ở L4: không ngữ cảnh 0 và 0/12; chỉ gold 4 và 5/12; gold + mã được thực thi 12 và 12/12; cả repository 12 và 12/12 (Haiku, Sonnet). Vì vậy 11/28 và 9/28 lỗi của oracle gold ở L4–L5 (S3-H2b, GT) chủ yếu là lỗi của gold (PH) | IEEE XI; BC 5.8 | `S3_…/results/main_*`, `oracle_trace_*` | `A/03_cross_study/s3_sufficiency.py` | Thăm dò; gold L4 chưa dựng lại |
| E16 | Hai định nghĩa đủ bằng chứng (viết tay × vết) trên 352 cặp: 108 / 70 / 3 / 171. 70 cặp chỉ đủ theo viết tay: L1–L3 63 cặp, đúng 59 và 63; L4 7 cặp, đúng 2 và 3 (PH) | IEEE XII; BC 5.9 | như E15 | `s3_sufficiency.py` | Thăm dò |
| E17 | BM25 và DGC gần bằng nhau vì lý do khác nhau: từ BM25 sang DGC, a góp +9,5, g góp −8,3 (Haiku, tổng 0,0); +7,6 và −10,9 (Sonnet, tổng −5,5) (PH) | IEEE X; BC 5.7 | như E12 | `s3_sufficiency.py` | Thăm dò |
| E18 | Độ chính xác phụ thuộc tỷ lệ gold có mặt: 0%: 4 và 11/25; dưới 50%: 17 và 28/87; 50% đến dưới 100%: 72 và 90/158; 100%: 229 và 233/242 (PH) | IEEE XIII; BC 5.10 | như E12 | `s3_sufficiency.py` | Thăm dò |
| E19 | S3-H3a: bỏ cạnh dispatch giảm ít nhất 10 đ.p.t. ở câu gián tiếp: 0,0 (Haiku), −2,5 (Sonnet) (GT). S3-H3b: BM25 nhầm hàm giống nhau nhiều hơn DGC: 3 so với 0, Holm 1,0 (GT) | IEEE XX, XXIV | như E12 | `extra.py`, `s3_analysis.py` | H3a **không được ủng hộ**; H3b không kết luận được |
| E20 | Xếp hạng là thành phần quyết định của DGC: bỏ xếp hạng ở 4K giảm 39,1 (Haiku) và 28,1 đ.p.t. (Sonnet) (TD) | IEEE XXIV; BC mục 5.2.2 | như E12 | `s3_analysis.py` | Thăm dò |
| E21 | Bộ chấm S3: hai người duyệt đồng ý 39/40 (κ = 0,95), với bộ chấm 38/40 và 37/40; bộ chấm sai 2 bản ghi có câu trả lời tự sửa | BC mục 5.4 | `S3_…/audit/round2/` | `S3_…/audit/round2/tinh_dong_thuan_v2.py`; `A/03_cross_study/s3_selfcorrect.py` | Đã kiểm chứng trên 40 bản ghi; phiếu vẫn để lộ đáp án trích ra |
| E22 | Hiệu lực đo đủ lớn để đổi kết luận: sửa bộ phân tích đưa C0 của S1 từ 16 lên 29/60 (V2); chỉ đổi thứ tự khối làm 9/40 và 12/40 mục đổi kết quả (V8) | IEEE VI; BC 5.3 | nhật ký S1, S4 | `A/02_S1_statistics/rescore_all.py`, `synth_v2.py` | Đã kiểm chứng |
| E23 | Với gold L4 dựng lại, u ở L4 cao như các mức khác | – | chưa có | chưa có ([`Research/`](../Research), NC1) | Dự kiến |
| E24 | Ưu thế vị trí đầu là đặc tính của họ Qwen2.5-Coder | – | chưa có | chưa có (NC2) | Dự kiến |
| E25 | Kết quả then chốt giữ nguyên khi lặp ba lần mỗi ô | – | chưa có | chưa có (NC3) | Dự kiến |

`S4_…` là `S4_scale_ladder_indirect_calls`, `S3_…` là `S3_repo_context_strategies`. Danh sách đầy đủ các giả thuyết: Bảng XX của bản IEEE.

## Nhật ký chạy lại

Thư mục [`logs/`](logs) lưu nhật ký các lần chạy lại `run_all.py`, kiểm thử và `tinh_dong_thuan_v2.py`; mỗi tệp ghi ngày, máy, phiên bản Python và người chạy. Hai tệp ngày 23/12/2026 do Claude Code chạy trên máy của nhóm trưởng (Ubuntu và Windows). Nhật ký do Trần Thanh Lâm tự chạy: chưa có.
