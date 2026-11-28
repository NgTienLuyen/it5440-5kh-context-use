# it5440-5kh-context-use

Kho của nhóm KHMT 2 cho tiểu luận học phần **IT5440 – Nguyên lý và kỹ thuật phân tích chương trình**, học kỳ 2026.1, Đại học Bách khoa Hà Nội. Đề tài 5-KH: *Mô hình ngôn ngữ lớn cho hiểu mã nguồn và phân tích chương trình*.

**Đo lường việc sử dụng ngữ cảnh của mô hình ngôn ngữ lớn trên mã nguồn bằng một giao thức có kiểm soát và bằng chứng lặp lại**
(*Measuring Context Use in Code LLMs with a Controlled Protocol and Replicated Evidence*)

## Cấu trúc

| Thư mục | Nội dung |
|---|---|
| [`Code/`](Code) | Mã nguồn, dữ liệu, nhật ký thô và phân tích của năm nghiên cứu S1–S5 và lần chạy lặp P. Xem [`Code/README.md`](Code/README.md) |
| [`Paper_references/`](Paper_references) | Tài liệu tham khảo (PDF) nhóm đã sử dụng |
| [`Paper_publish/`](Paper_publish) | Bài báo: bản tiếng Anh theo mẫu IEEE (`main_ieee.pdf`) và Springer Nature (`main_springer.pdf`), bản tiếng Việt (`paper_khung_vi.pdf`) |
| [`Report/`](Report) | Báo cáo tiểu luận cuối kỳ (`BaoCaoTieuLuan_5KH_KHMT2_final.docx`) |
| [`Slide/`](Slide) | Slide báo cáo tiến độ lần 1 và lần 2 |

## Tái lập nhanh

```bash
cd Code
python analysis/run_all.py      # tái lập số liệu, bảng và hình của bài báo từ nhật ký thô (không gọi mô hình)
```

## Thành viên

Nguyễn Tiến Luyện (trưởng nhóm), Nguyễn Đức Thịnh, Nguyễn Ngọc Tuấn, Vũ Ngọc Vinh, Lattana Aphixay, Trần Thanh Lâm, Nguyễn Văn Hiếu.

Giảng viên hướng dẫn: PGS. TS. Huỳnh Quyết Thắng.
