# Project_IT5440 – Bộ mã đánh giá thực nghiệm (đề tài 5-KH)

Hiện thực phần thực nghiệm của đề cương nghiên cứu (mục II.8–II.10): đo hiệu ứng vị trí trong ngữ cảnh dài khi LLM
suy luận trên mã nguồn (SemTrace, SemTrace-Dep, CRUXEval-O), so các điều kiện ngữ cảnh C0–C4b, kiểm chứng RQ3 và phân tích sai.

## Trạng thái (đọc trước khi dùng)

- **Chưa có kết quả thật nào.** Mã được kiểm thử bằng 48 bài test và một mô hình giả lập (`mock`). Kết quả của mô hình giả lập
  được gắn nhãn `[MOCK]` và không có ý nghĩa khoa học; `analyze` từ chối đọc nhật ký mock nếu không có `--allow-mock`.
- Các client Ollama / OpenAI-compatible / Anthropic chỉ được kiểm thử với máy chủ HTTP giả cục bộ (`tests/test_clients.py`),
  **chưa kiểm thử với dịch vụ thật**. Lần chạy đầu với mô hình thật nên dùng `--limit 5`.
- Đây là bản cài đặt mới theo đặc tả trong đề cương. Mã pilot ngày 11/11 không có trong tài liệu được cung cấp, nên
  hành vi có thể khác pilot (đặc biệt bộ đếm token; xem mục Hiệu chỉnh token).
- Ngưỡng H1–H3 (15/10/5 điểm phần trăm), danh sách mô hình, L, vị trí, cỡ mẫu là đề xuất, nhóm cần chốt (xem `prereg/PREREG.md`).

## Chạy với LM Studio (cấu hình hiện tại)

Các cấu hình `configs/run_*.json` dùng LM Studio qua máy chủ cục bộ tương thích OpenAI (`backend: openai`, `base_url: http://localhost:1234/v1`).
1. Tải mô hình (đã dùng: `qwen2.5-coder-7b-instruct`; Llama: `meta-llama-3.1-8b-instruct` là id dự kiến, cần sửa nếu LM Studio hiển thị id khác).
2. **Khi tải mô hình, đặt Context Length >= `num_ctx` trong cấu hình** (pilot 8192; chạy chính 26624). Mặc định của LM Studio thường là 4096. Chương trình không gửi được giá trị này.
3. Tab Developer → bật máy chủ cục bộ (Start Server), cổng mặc định 1234. LM Studio chỉ giữ một mô hình đang tải: chạy từng mô hình bằng `--model <tag>`, đổi mô hình trong LM Studio giữa hai lần chạy.
4. Chương trình tự dừng và không lưu bản ghi nếu số token thật chạm `num_ctx` hoặc thấp hơn nhiều so với ước lượng (dấu hiệu máy chủ cắt lời nhắc).
5. Dùng Ollama thay thế: đổi `backend` thành `ollama`, `base_url` thành `http://localhost:11434`, `model` thành tên Ollama.

## Yêu cầu

Python >= 3.9, không cần gói ngoài để chạy toàn bộ đường ống. `matplotlib` là tùy chọn (hình). Mô hình cục bộ: Ollama
(`ollama pull qwen2.5-coder:7b`, `ollama pull llama3.1:8b`). Mô hình qua API: đặt khóa vào biến môi trường (tên trong `api_key_env`); khóa không bao giờ ghi vào cấu hình hay nhật ký.

## Cấu trúc

```
run.py                     điểm vào: python run.py <lệnh>
configs/                   cấu hình dữ liệu (data_*.json), lần chạy (run_*.json), hạt giống (seeds.json), kiểm chứng (verify_*.json)
prereg/                    hypotheses.json (ngưỡng, K1–K5b), PREREG.md, FROZEN.json (sau khi freeze)
data/reference/           số liệu cơ sở Bảng 1 của [2] để kiểm tra tái hiện
data/external/            cruxeval.jsonl (tải bằng fetch-crux)
data/{dev,test}/          dữ liệu sinh ra (không đưa vào git; sinh lại được từ hạt giống)
logs/{split}/{run}/       nhật ký JSONL thêm dòng, chạy tiếp được
results/{split}/{run}/    CSV, report.md, verdicts.json, figs/
src/it5440/gen/           bộ sinh D1 (SemTrace), D2 (SemTrace-Dep), D3 (CRUXEval), trình thông dịch AST độc lập
src/it5440/context/       C0–C4b, đồ thị gọi hàm, truy xuất nhúng
src/it5440/run/           lời nhắc, bộ phân tích đáp án, client, mô hình giả lập, bộ chạy
src/it5440/verify/        RQ3: V_exec, V_judge, V_sc
src/it5440/analysis/      thống kê, chỉ số A/D/Δ_rel, giả thuyết, phân tích sai, báo cáo
tests/                    48 bài test (python -m unittest discover -s tests -t .)
```

## Trình tự chạy khuyến nghị

Chạy trong thư mục dự án. Mọi bước dưới đây tương ứng II.9.1.

```
python run.py selfcheck --ollama http://localhost:11434     # môi trường, sandbox, Ollama
python -m unittest discover -s tests -t .                   # tất cả phải qua
python run.py fetch-crux                                    # CRUXEval (cần mạng; hoặc tự đặt tệp vào data/external/)

# 0) Thử đường ống bằng mô hình giả lập (vài giây)
python run.py gen-all --group smoke --split dev
python run.py run --run configs/run_smoke_mock.json
python run.py analyze --run configs/run_smoke_mock.json --hyp prereg/hypotheses_smoke.json --allow-mock

# 1) Pilot trên tập dev, mô hình thật
python run.py gen-all --group pilot --split dev
python run.py plan --run configs/run_pilot_lmstudio.json      # ước lượng token, kiểm tra num_ctx, không gọi mô hình
python run.py run  --run configs/run_pilot_lmstudio.json --limit 20
python run.py calibrate --run configs/run_pilot_lmstudio.json --apply   # hiệu chỉnh token_scale từ số token thật
python run.py run  --run configs/run_pilot_lmstudio.json

# 2) Tái hiện cơ sở của [2] (dung sai 10 điểm phần trăm)
python run.py gen-all --group replication --split dev
python run.py run --run configs/run_replication.json
python run.py replicate

# 3) Chốt ngưỡng, đóng băng, chạy tập kiểm tra
python run.py gen-all --group main --split test
python run.py plan --run configs/run_main_p0.json
python run.py freeze --note "chốt 2026-xx-xx"
python run.py run     --run configs/run_main_p0.json
python run.py verify  --verify configs/verify_main.json
python run.py analyze --run configs/run_main_p0.json

# 4) Mở rộng P1 (C3r, C4b, bố cục liền khối, ...)
python run.py gen-all --group p1 --split test
python run.py run --run configs/run_p1_extensions.json
```

Lệnh `run` chạy tiếp được: truy vấn đã có trong nhật ký bị bỏ qua. Dùng `--model <tag>` để chạy từng mô hình.
`python run.py power` in bảng cỡ mẫu (tái hiện 385/167/160 của đề cương).

## Điểm cần cân nhắc khi diễn giải

1. **Hiệu chỉnh token (bắt buộc trước khi chạy chính).** Bộ đếm mặc định là ước lượng theo ký tự. Pilot cũ ghi nhận bộ đếm
   thấp hơn thực tế ≈1,85 lần, nghĩa là ngữ cảnh "16k" có thể thực tế dài hơn nhiều và bị Ollama cắt im lặng nếu `num_ctx` nhỏ.
   Dùng `calibrate --apply` trên số `prompt_eval_count` thật. `plan` và `run` kiểm tra lời nhắc dài nhất cộng `max_out` so với `num_ctx`.
2. **Ngân sách.** `plan` ước lượng ≈58,4 triệu token đầu vào mỗi mô hình ở P0 (đề cương: ≈53,2 triệu). Chênh lệch chủ yếu do lời nhắc
   truy xuất hàm có khóa từng dòng dài ≈23k token ở L=16000 (đề cương giả định ≈10k trung bình), và do C0/C3 được chạy ở cả hai L (đề cương tính một lần). Chưa tính token đầu ra.
   Với MacBook M2 Pro 16 GB (pilot: 230–280 giây/mục ở L=3500 với CoT), lưới đầy đủ không khả thi chạy cục bộ; cần giảm n, giảm L, bỏ ô hoặc dùng API. Thời gian ở L=16000 chưa được đo.
3. **Mô hình nhỏ có thể không cho thấy dạng chữ U.** Pilot cũ với qwen2.5-coder:7b không thấy hiệu ứng vị trí rõ; C3 ≈ C0 ≫ C1 và C2 ≈ C1.
   H1 có thể bị bác bỏ hoặc không kết luận được với mô hình nhỏ; đó là kết quả hợp lệ, không phải lỗi của mã.
4. **C3 là mức trần.** Trên mã sinh tự động, phân tích tĩnh gần như hoàn hảo; kết quả C3 không khái quát sang mã thực (rủi ro R4).
   Biến thể C3r và mục lời gọi gián tiếp (bảng điều phối) kiểm tra giới hạn này.
5. **Bộ nhúng `hashing` chỉ dùng để chạy offline và kiểm thử.** C4a/C4b với nó không đại diện cho truy xuất nhúng thực. Cho kết quả chính, đặt
   `embedder` thành Ollama hoặc OpenAI-compatible trong cấu hình chạy (có bộ nhớ đệm SQLite).
6. **Sandbox không phải ranh giới bảo mật.** `sandbox.py` dùng tiến trình con có giới hạn tài nguyên và chặn socket nhưng chạy mã trong cùng hệ điều hành.
   Mã chạy là mã sinh bởi bộ sinh của dự án (D1/D2) và mã CRUXEval; không dùng cho mã không tin cậy.
7. **Hai bộ đánh giá độc lập.** Đáp án của D1/D2/D3 được kiểm bằng thực thi và bằng trình thông dịch AST riêng; mục không khớp bị loại và ghi trong `*.dropped.jsonl`.
8. **Câu trả lời bị cắt/lặp** được tính là sai và báo cáo riêng (`truncated_rate`, `parse_fail_rate`); xem trước khi kết luận về hiệu ứng vị trí, vì cắt cụt có thể phụ thuộc vị trí.
9. **Bản quyền CRUXEval.** Nguồn: facebookresearch/cruxeval; nhóm tự xác nhận giấy phép trước khi phân phối lại tệp dữ liệu.
10. Cỡ mẫu (n) và độ rộng khoảng tin cậy xem `cells.csv`; nhiều ô có n nhỏ, đặc biệt ở các vị trí/độ dài ít mục.

## Ánh xạ với đề cương

| Đề cương | Mã |
|---|---|
| II.8.2 SemTrace, SemTrace-Dep | `gen/d1_semtrace.py`, `gen/d2_dep.py` |
| II.8.3 D3 | `gen/d3_crux.py` |
| II.8.4 / Bảng 12 C0–C4b | `context/conditions.py`, `callgraph.py`, `retrieval.py` |
| II.8.5 lời nhắc, chấm điểm | `run/prompts.py`, `run/parser.py` |
| II.8.6 thống kê | `analysis/stats.py`, `metrics.py` |
| II.8.7 RQ3 | `verify/rq3.py` |
| II.8.8 lưới và ngân sách | `configs/run_main_p0.json`, `plan` |
| II.9.2 đóng băng | `freeze.py`, `prereg/` |
| II.11.1 tái hiện | `replicate`, `data/reference/storek_table1.json` |
| H1–H3, K1–K5b | `prereg/hypotheses.json`, `analysis/hypotheses.py` |

## Sai khác so với đề cương (kết quả đối chiếu ngày 12/11/2026)

Đã khớp đề cương: định nghĩa C0–C4b; chỉ số Acc, A, D, Δ_rel, Cov, độ tinh khiết; n=200 mỗi ô; bootstrap 10.000 lần, McNemar chính xác, Holm; cỡ mẫu 385/167/160;
tập dev/test với hạt giống riêng và đóng băng; câu hỏi lặp trước và sau mã; D1 3 và 4 chữ số + truy xuất hàm; D2 với k∈{3,5}, d∈{1,2}, m=3 (luân phiên cân bằng 4 tổ hợp);
đáp án kiểm chéo bằng thực thi và trình thông dịch AST; RQ3 (V_exec thử lại tối đa 2 lần, V_judge, V_sc k=5); phân tích sai bằng chương trình phản thực; kiểm tra tái hiện dung sai 10 điểm phần trăm; nhật ký JSONL.

Khác hoặc chưa cài đặt (nhóm cần biết trước khi báo cáo):

| # | Nội dung | Đề cương | Dự án hiện tại | Ghi chú |
|---|---|---|---|---|
| 1 | Chế độ trả lời | P0: trả về literal, không suy luận; suy luận từng bước là P1 | `mode: cot` trong `run_main_p0.json` | Lý do: pilot 7B đạt 0% ở chế độ direct (hiệu ứng sàn). Đổi `mode` thành `direct` để bám đề cương; kết quả hai chế độ không so sánh trực tiếp được. |
| 2 | Hàm D2 | m phép cộng/trừ hằng số | thêm nhánh chẵn/lẻ (`branch: true`) | Phụ lục A của đề cương nêu rủi ro mô hình rút gọn đại số; nhánh làm giảm rủi ro này nhưng là thay đổi so với đặc tả. Đặt `branch: false` để bám sát. |
| 3 | Hàm gây nhiễu | hàm Python tổng quát (như CodeSearchNet ở [2]) | ≈30 mẫu hàm tự viết trong `utils_lib.py` + hàm cấu trúc giống | Tránh vấn đề giấy phép, nhưng phân bố khác [2]; ảnh hưởng đến so sánh với Bảng 1 của [2] chưa biết. |
| 4 | D3 (CRUXEval) | P1 | chuyển sang `run_p1_extensions.json` | Dữ liệu sinh cùng nhóm `main`. |
| 5 | Họ Holm | K1–K5 cho từng mô hình | 6 phép (K5a, K5b) trong từng (mô hình, L) | Bảo thủ hơn về số phép, nhưng chia theo L nên họ nhỏ hơn họ theo mô hình. |
| 6 | K2 | "C1 so với C2 (rải rác)" | C2 − C1 tại vị trí giữa | Vị trí không được nêu rõ trong đề cương. |
| 7 | Chạy lặp tính không tất định | ≥2 lần trên tập con (mô hình thương mại) | **chưa cài đặt** | Có thể chạy tay với `run_name` khác và `--limit`; không có lệnh so sánh. |
| 8 | RQ3 ngân sách token cân bằng | ba bộ kiểm chứng ở ngân sách cân bằng | không ép cân bằng; báo cáo `tokens_mean`, `calls_mean` | Độ phủ gắn nhãn chỉ có dưới dạng false_accept / false_reject. |
| 9 | Phân tích sai | bỏ hàm phụ thuộc hoặc thay hằng số | skip_call, drop_line, flip_sign, branch_swap | Không có biến thể thay hằng số trực tiếp. |
| 10 | Bộ đếm token | bộ mã hóa của từng mô hình | ước lượng theo ký tự, hiệu chỉnh bằng số token thật | Chưa dùng tokenizer riêng từng mô hình. |
| 11 | Công cụ | YAML, NetworkX, pandas, SciPy, statsmodels, Tree-sitter | JSON, chỉ thư viện chuẩn | Thống kê tự cài và đối chiếu bằng test với p-value pilot; D4 (JavaScript, P2) chưa làm. |
| 12 | Phân rã RQ2 | (C2−C1)/(C3−C1) | đã thêm vào báo cáo (`rq2_decomposition.csv`) | Chỉ báo cáo khi mẫu số ≥ 5 điểm phần trăm. |
