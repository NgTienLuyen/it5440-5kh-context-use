"""Build blind human-audit workbooks for the S3 scorer (40 sampled records).

Each rater gets the same 40 records in the same order, WITHOUT the scorer's verdict, and marks
Đúng / Sai. tinh_dong_thuan.py then compares the two raters and the scorer.
Run from this folder: python make_audit_kit.py
"""
import csv, json, os
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

HERE = os.path.dirname(os.path.abspath(__file__))
S3 = os.path.dirname(HERE)
SAMPLE = os.path.join(S3, 'results', 'combined_v1-20261113', 'report', 'manual_audit_sample.csv')
items = {}
for l in open(os.path.join(S3, 'data', 'items.v1.jsonl'), encoding='utf8'):
    it = json.loads(l)
    items[it['id']] = it
rows = list(csv.DictReader(open(SAMPLE, encoding='utf8')))

HEAD = ['STT', 'Mã câu', 'Mức', 'Câu hỏi', 'Loại đáp án', 'Đáp án đúng (lấy bằng thực thi)', 'Quy tắc chấm (rubric)',
        'Đáp án mô hình trích ra', 'Toàn văn câu trả lời của mô hình', 'ĐÁNH GIÁ (Đúng / Sai)', 'Ghi chú']
WID = [5, 9, 6, 45, 10, 22, 35, 22, 60, 16, 25]


def workbook(rater):
    wb = Workbook()
    ws = wb.active
    ws.title = 'Duyet'
    ws.append(HEAD)
    for c in ws[1]:
        c.font = Font(bold=True)
        c.fill = PatternFill('solid', fgColor='DDEBF7')
        c.alignment = Alignment(wrap_text=True, vertical='center')
    for i, r in enumerate(rows, 1):
        it = items[r['item_id']]
        ws.append([i, r['item_id'], it['level'], it['question'], it['answer_type'], json.dumps(it['answer'], ensure_ascii=False)
                   if not isinstance(it['answer'], str) else it['answer'], it.get('rubric', ''), r['pred_answer'], r['raw_response'], '', ''])
    for j, w in enumerate(WID, 1):
        ws.column_dimensions[ws.cell(1, j).column_letter].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical='top')
        row[9].fill = PatternFill('solid', fgColor='FFF2CC')
    dv = DataValidation(type='list', formula1='"Đúng,Sai"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f'J2:J{len(rows) + 1}')
    ws.freeze_panes = 'D2'
    info = wb.create_sheet('Thong tin')
    info.append(['Người duyệt', rater])
    info.append(['Hướng dẫn', 'Xem HuongDan_Duyet.md. Duyệt độc lập, không trao đổi kết quả với người duyệt kia trước khi nộp.'])
    wb.save(os.path.join(HERE, f'S3_audit_{rater.split()[-1]}.xlsx'))


for name in ('Nguyễn Đức Thịnh', 'Trần Thanh Lâm'):
    workbook(name)
print('written', len(rows), 'records x 2 raters')
