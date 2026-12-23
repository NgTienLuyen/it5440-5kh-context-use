# Mã nguồn LaTeX của các bản bài báo

| Bản PDF trong `Paper_publish/` | Nguồn | Trình biên dịch |
|---|---|---|
| `main_ieee.pdf` (26 trang) | `main.tex`, `refs_khung.bib`, `tables/`, `figures/` | pdflatex |
| `main_conference_ieee.pdf` (12), `appendix_online.pdf` (12) | `conference/main_conf.tex`, `conference/appendix_online.tex` | pdflatex |
| `main_conference_ieee_anon.pdf` (12), `appendix_online_anon.pdf` (12) | `conference/main_conf_anon.tex`, `conference/appendix_online_anon.tex` | pdflatex |
| `main_springer.pdf` (39) | `springer/main.tex`, `springer/refs.bib` | pdflatex |
| `paper_khung_vi.pdf` (25) | `vi/paper_khung_vi.tex`, `vi/refs_khung.bib` | xelatex |

Bản hội nghị dùng chung `tables/`, `figures/` và `refs_khung.bib` với bản IEEE, nên giữ nguyên cấu trúc thư mục.

## Biên dịch

```bash
bash build.sh               # mọi bản
bash build.sh ieee          # hoặc: conference, springer, vi
```

Làm tay cho bản IEEE: `pdflatex main`, `bibtex main`, `pdflatex main` hai lần. Bản hội nghị và phụ lục đọc số mục của nhau (gói `xr`), nên phải chạy `pdflatex` cho cả hai tệp một lần trước khi biên dịch đầy đủ; `build.sh` đã làm sẵn. Bản tiếng Việt cần `xelatex` và phông Times New Roman.

Trên Overleaf: tải lên cả thư mục này, chọn `main.tex` làm tệp chính cho bản IEEE.

## Nguồn của bảng và hình

- Bảng trong `tables/` lấy từ `Code/analysis/`. `tab_s3_l4`, `tab_s3_cross`, `tab_s3_dacc`, `tab_s3_cover` do `03_cross_study/s3_sufficiency.py` sinh ra; `tab_s3d_v2`, `tab_s3u_level` do `s3_dec_v2.py`; các bảng còn lại là bản tiếng Anh của bảng do `gen_tables.py` và `synth_v2.py` sinh ra.
- Hình do `Code/analysis/05_figures_en/make_figs_en.py` vẽ (bản tiếng Việt: `03_cross_study/figs.py`, `04_meta_analysis_S4_S5/synth_v2.py`).

`IEEEtran.cls` và `sn-jnl.cls` là tệp mẫu của IEEE và Springer Nature, giữ giấy phép gốc.

Các bản này chưa nộp ở bất kỳ nơi nào.
