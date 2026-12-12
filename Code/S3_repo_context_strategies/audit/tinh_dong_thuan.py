"""Agreement between the two human raters and the S3 scorer (s2).

Run after both workbooks are filled: python tinh_dong_thuan.py
If the workbooks are blank, verdicts are read from ket_qua_nhap_lai.csv (re-entered by the
team lead from the raters' original sheets, kept outside the repo); the source is recorded in the output.
Writes audit_result.json and fills human_verdict in a copy of the sample (manual_audit_sample_human.csv).
"""
import csv, json, os
from openpyxl import load_workbook

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE = os.path.join(os.path.dirname(HERE), 'results', 'combined_v1-20261113', 'report', 'manual_audit_sample.csv')
rows = list(csv.DictReader(open(SAMPLE, encoding='utf8')))


def read(path):
    ws = load_workbook(path)['Duyet']
    out = []
    for r in ws.iter_rows(min_row=2, values_only=True):
        v = (r[9] or '').strip().lower()
        out.append({'đúng': True, 'dung': True, 'sai': False}.get(v))
    return out


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


t, l = read(os.path.join(HERE, 'S3_audit_Thịnh.xlsx')), read(os.path.join(HERE, 'S3_audit_Lâm.xlsx'))
source = 'S3_audit_Thịnh.xlsx, S3_audit_Lâm.xlsx'
_wb = load_workbook(os.path.join(HERE, 'S3_audit_Thịnh.xlsx'))
if 'NguonDuLieu' in _wb.sheetnames:
    source += ' (nhóm trưởng nhập lại từ phiếu gốc của hai người duyệt, lưu ngoài kho; xem sheet NguonDuLieu)'
if all(x is None for x in t + l):
    m = {'đúng': True, 'dung': True, 'sai': False}
    with open(os.path.join(HERE, 'ket_qua_nhap_lai.csv'), encoding='utf8') as f:
        rec = list(csv.DictReader(line for line in f if not line.startswith('#')))
    assert [r['item_id'] for r in rec] == [r['item_id'] for r in rows], 'ket_qua_nhap_lai.csv lệch thứ tự mẫu'
    t = [m.get(r['thinh'].strip().lower()) for r in rec]
    l = [m.get(r['lam'].strip().lower()) for r in rec]
    source = 'ket_qua_nhap_lai.csv (nhóm trưởng nhập lại từ phiếu gốc của hai người duyệt, lưu ngoài kho)'
missing = [i + 1 for i, (x, y) in enumerate(zip(t, l)) if x is None or y is None]
if missing:
    raise SystemExit(f'Chưa điền đủ: dòng {missing}')
auto = [r['auto_correct'] == 'True' for r in rows]
n = len(rows)
agree = lambda a, b: sum(x == y for x, y in zip(a, b))
consensus = [x if x == y else None for x, y in zip(t, l)]
res = {
    'source': source,
    'n': n,
    'rater_vs_rater': {'agree': agree(t, l), 'kappa': round(kappa(t, l), 3)},
    'thinh_vs_scorer': {'agree': agree(t, auto), 'kappa': round(kappa(t, auto), 3)},
    'lam_vs_scorer': {'agree': agree(l, auto), 'kappa': round(kappa(l, auto), 3)},
    'disagreements_between_raters': [i + 1 for i, c in enumerate(consensus) if c is None],
    'scorer_errors_on_consensus': [i + 1 for i, (c, a) in enumerate(zip(consensus, auto)) if c is not None and c != a],
}
json.dump(res, open(os.path.join(HERE, 'audit_result.json'), 'w', encoding='utf8'), indent=1, ensure_ascii=False)
with open(os.path.join(HERE, 'manual_audit_sample_human.csv'), 'w', encoding='utf8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    for r, x, y in zip(rows, t, l):
        r = dict(r)
        r['human_verdict'] = 'correct' if x and y else 'incorrect' if (x is False and y is False) else 'disagree'
        r['human_note'] = f'Thịnh: {"Đúng" if x else "Sai"}; Lâm: {"Đúng" if y else "Sai"}'
        w.writerow(r)
print(json.dumps(res, ensure_ascii=False, indent=1))
