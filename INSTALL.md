# Cài đặt

## Phân tích lại số liệu (không cần mô hình, không cần GPU)

- Python 3.9 trở lên. Phần lớn chương trình chỉ dùng thư viện chuẩn.
- `numpy`, `scipy`, `matplotlib`: cần cho 5 trong 18 bước của `run_all.py` (kiểm định bổ sung của S1 và vẽ hình). Thiếu chúng, các bước đó được bỏ qua, các bước còn lại vẫn chạy.
- `openpyxl`: chỉ cần cho script tính đồng thuận của hai người duyệt S3.

```bash
git clone https://github.com/NgTienLuyen/it5440-5kh-context-use.git
cd it5440-5kh-context-use
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install numpy scipy matplotlib openpyxl
```

Trên Windows, đặt `PYTHONUTF8=1` trước khi chạy kiểm thử (PowerShell: `$env:PYTHONUTF8 = "1"`). Trên Ubuntu, lệnh có thể là `python3`; nếu `venv` báo thiếu, cài gói `python3-venv`.

## Chạy lại thực nghiệm có gọi mô hình

| Nghiên cứu | Cần có |
|---|---|
| S1 | LM Studio hoặc Ollama, Qwen2.5-Coder-7B-Instruct Q4_K_M, GPU 4 GB trở lên |
| P, S5 | Ollama; `qwen2.5-coder:7b`, `qwen3.5:9b`; máy đã dùng: MacBook M2 Pro 16 GB |
| S4 | Ollama; `qwen2.5-coder:3b`, `:7b`, `:14b`; máy đã dùng: MacBook M4 Pro 48 GB |
| S2 | API tương thích OpenAI (`LLM_BASE_URL`, `LLM_API_KEY`); `toolz==1.0.0` nếu dựng lại dữ liệu |
| S3 | Claude Code CLI đã đăng nhập, hoặc khóa API trong `.env` theo `.env.example` |

Kho không chứa khóa API nào. S2 đã chạy qua máy chủ riêng của một doanh nghiệp, không công bố tên, nên không dùng lại được đúng endpoint đó.

## Biên dịch bài báo

TeX Live hoặc MiKTeX có `pdflatex`, `xelatex`, `bibtex`. Xem [`Paper_publish/latex/README.md`](Paper_publish/latex/README.md).
