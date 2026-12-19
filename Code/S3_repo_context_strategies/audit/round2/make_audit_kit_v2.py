"""Round-2 human audit of the S3 scorer, redesigned after the second review (15/12/2026).

Weaknesses of round 1 that this kit fixes:
  1. Row order alternated scorer verdicts (F, T, F, T ...), so the hidden verdict could be read off
     the row number.  Here every rater gets an independently shuffled order, and record codes are
     random, so neither the order nor the code says anything about the verdict.
  2. Almost no hard cases (19 of 20 'wrong' records were abstentions).  Here at least 22 of the
     40 records come from the 118 records where the model gave a concrete but wrong value
     (distractor confusion, use failure) or where the original parser saw a format error.
  3. Evidence was re-entered by the team lead.  Here each rater fills and submits their OWN file;
     the original files are committed as received, with their SHA-256 recorded by
     tinh_dong_thuan_v2.py.

The scorer's verdict for each record (the answer key) is written OUTSIDE the repository, to
../../../../../audit_round2_private/khoa_bo_cham_v2.csv, so the raters do not see it while rating.
It is committed only after both raters have submitted.

Sample (seed 20261217), drawn without the 40 records of round 1, from the rescored S3 data
used in the paper (analysis/03_cross_study/s3_{haiku,sonnet}.jsonl):
  H_distractor  8  scorer: wrong, the model gave the distractor value
  H_use         10 scorer: wrong, concrete value with sufficient evidence
  H_format      4  original parser: format_error (current verdict from the rescoring)
  M_missing     8  scorer: wrong, missing evidence (mostly abstentions)
  C_correct     10 scorer: correct
Run from this folder: python make_audit_kit_v2.py
"""
import csv, hashlib, json, os, random
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

SEED = 20261217
HERE = os.path.dirname(os.path.abspath(__file__))
S3 = os.path.dirname(os.path.dirname(HERE))
CODE = os.path.dirname(S3)
KEY_DIR = os.path.abspath(os.path.join(CODE, '..', '..', 'audit_round2_private'))
RATERS = ('Nguyễn Đức Thịnh', 'Trần Thanh Lâm')
STRATA = {'H_distractor': 8, 'H_use': 10, 'H_format': 4, 'M_missing': 8, 'C_correct': 10}

items = {}
for l in open(os.path.join(S3, 'data', 'items.v1.jsonl'), encoding='utf8'):
    it = json.loads(l)
    items[it['id']] = it

# rescored verdicts (as in the paper) and raw responses / original classes (from the run logs)
rescored, raw, orig_class = {}, {}, {}
for m in ('haiku', 'sonnet'):
    for l in open(os.path.join(CODE, 'analysis', '03_cross_study', f's3_{m}.jsonl'), encoding='utf8'):
        r = json.loads(l)
        rescored[r['job_key']] = r
for run in ('main_haiku-20261113-184053', 'main_sonnet-20261113-184443'):
    for l in open(os.path.join(S3, 'results', run, 'results.jsonl'), encoding='utf8'):
        r = json.loads(l)
        raw[r['job_key']] = r['raw_response']
        orig_class[r['job_key']] = (r.get('scores') or {}).get('error_class')

round1 = {r['job_key'] for r in csv.DictReader(open(os.path.join(HERE, '..', 'manual_audit_sample_human.csv'), encoding='utf-8-sig'))}


def stratum(k, r):
    s = r['scores']
    if orig_class.get(k) == 'format_error':
        return 'H_format'
    if s['correct']:
        return 'C_correct'
    return {'distractor_confusion': 'H_distractor', 'use_failure': 'H_use', 'missing_evidence': 'M_missing'}.get(s['error_class'])


pool = {s: [] for s in STRATA}
for k in sorted(rescored):
    if k in round1 or k not in raw:
        continue
    st = stratum(k, rescored[k])
    if st:
        pool[st].append(k)

rng = random.Random(SEED)
sample = []
for st, n in STRATA.items():
    assert len(pool[st]) >= n, (st, len(pool[st]))
    for k in rng.sample(pool[st], n):
        sample.append((st, k))
rng.shuffle(sample)
codes = rng.sample(range(100, 1000), len(sample))  # random 3-digit codes, unrelated to stratum
recs = []
for (st, k), c in zip(sample, codes):
    r = rescored[k]
    it = items[r['item_id']]
    recs.append(dict(code=f'R2-{c}', job_key=k, stratum=st, model=r['model_id'], item_id=r['item_id'], level=it['level'],
                     strategy=r['strategy'], budget=r['budget'], auto_correct=bool(r['scores']['correct']),
                     auto_error_class=r['scores']['error_class'], pred_answer=r['scores']['pred_answer'],
                     question=it['question'], answer_type=it['answer_type'],
                     answer=it['answer'] if isinstance(it['answer'], str) else json.dumps(it['answer'], ensure_ascii=False),
                     rubric=it.get('rubric', ''), raw_response=raw[k]))

HEAD = ['STT', 'Mã bản ghi', 'Mã câu', 'Mức', 'Câu hỏi', 'Loại đáp án', 'Đáp án đúng (lấy bằng thực thi)', 'Quy tắc chấm (rubric)',
        'Đáp án mô hình trích ra', 'Toàn văn câu trả lời của mô hình', 'ĐÁNH GIÁ (Đúng / Sai)', 'Mức chắc chắn (Chắc / Phân vân)', 'Ghi chú']
WID = [5, 10, 9, 6, 45, 10, 22, 35, 22, 60, 16, 16, 30]


def workbook(rater, order_seed):
    order = recs[:]
    random.Random(order_seed).shuffle(order)
    wb = Workbook()
    ws = wb.active
    ws.title = 'Duyet'
    ws.append(HEAD)
    for c in ws[1]:
        c.font = Font(bold=True)
        c.fill = PatternFill('solid', fgColor='DDEBF7')
        c.alignment = Alignment(wrap_text=True, vertical='center')
    for i, r in enumerate(order, 1):
        pred = r['pred_answer']
        ws.append([i, r['code'], r['item_id'], r['level'], r['question'], r['answer_type'], r['answer'], r['rubric'],
                   'null' if pred is None else (pred if isinstance(pred, str) else json.dumps(pred, ensure_ascii=False)),
                   r['raw_response'], '', '', ''])
    for j, w in enumerate(WID, 1):
        ws.column_dimensions[ws.cell(1, j).column_letter].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical='top')
        row[10].fill = PatternFill('solid', fgColor='FFF2CC')
        row[11].fill = PatternFill('solid', fgColor='FFF2CC')
    n = len(order) + 1
    dv = DataValidation(type='list', formula1='"Đúng,Sai"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f'K2:K{n}')
    dv2 = DataValidation(type='list', formula1='"Chắc,Phân vân"', allow_blank=True)
    ws.add_data_validation(dv2)
    dv2.add(f'L2:L{n}')
    ws.freeze_panes = 'E2'
    info = wb.create_sheet('Thong tin')
    info.append(['Người duyệt', rater])
    info.append(['Vòng', '2 (bộ phiếu tạo ngày 17/12/2026, hạt giống ' + str(SEED) + ')'])
    info.append(['Hướng dẫn', 'Xem HuongDan_Duyet_vong2.md. Duyệt một mình; không xem file của người kia, không tra kết quả bộ chấm.'])
    info.append(['Xác nhận của người duyệt (tự gõ họ tên)', ''])
    info.append(['Ngày hoàn thành (tự gõ)', ''])
    for c in ('A', 'B'):
        info.column_dimensions[c].width = 45
    path = os.path.join(HERE, f'S3_audit_v2_{rater.split()[-1]}.xlsx')
    wb.save(path)
    return path


for i, name in enumerate(RATERS):
    workbook(name, SEED + 1 + i)

os.makedirs(KEY_DIR, exist_ok=True)
key_path = os.path.join(KEY_DIR, 'khoa_bo_cham_v2.csv')
with open(key_path, 'w', encoding='utf8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['code', 'job_key', 'stratum', 'model', 'item_id', 'level', 'strategy', 'budget', 'auto_correct', 'auto_error_class', 'pred_answer'])
    w.writeheader()
    for r in recs:
        w.writerow({k: r[k] for k in w.fieldnames})
# public manifest: which records are in the sample, without verdicts or strata
with open(os.path.join(HERE, 'mau_vong2.csv'), 'w', encoding='utf8', newline='') as f:
    w = csv.writer(f)
    w.writerow(['code', 'job_key'])
    for r in sorted(recs, key=lambda r: r['code']):
        w.writerow([r['code'], r['job_key']])
print('pool sizes:', {s: len(v) for s, v in pool.items()})
print('written', len(recs), 'records x', len(RATERS), 'raters; key:', key_path)
print('key sha256:', hashlib.sha256(open(key_path, 'rb').read()).hexdigest())
