"""Recompute one headline number per study directly from the raw records, by plain counting.

Run from anywhere:  python Evidence/tinh_mot_so.py s4        (or: s1 s2 s3 s5 p duyet; no argument = all)
s1 and s3 read the rescored logs, so run `python Code/analysis/run_all.py` once before them.
duyet needs openpyxl.
"""
import csv
import glob
import json
import os
import sys

CODE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Code')


def read(*patterns):
    files = [f for p in patterns for f in sorted(glob.glob(os.path.join(CODE, p)))]
    if not files:
        sys.exit(f'Không thấy {patterns}. Chạy trước: python Code/analysis/run_all.py')
    return [json.loads(line) for f in files for line in open(f, encoding='utf8')]


def show(label, records, ok=lambda r: r['correct']):
    k, n = sum(bool(ok(r)) for r in records), len(records)
    print(f'  {label:<46}{k}/{n} = {100 * k / n:.1f}%')


def s1():
    print('S1, Qwen2.5-Coder-7B (Bảng XIV bản IEEE, Bảng 5.11 báo cáo)')
    r = read('analysis/02_S1_statistics/rescored/scalar.jsonl')
    show('C0, không nhiễu', [x for x in r if x['cond'] == 'C0'])
    for name, pos in (('đầu', 0), ('giữa', 0.5), ('cuối', 1)):
        show(f'C1, mã cần thiết ở {name}', [x for x in r if x['cond'] == 'C1' and x['pos'] == pos])


def p():
    print('P, Qwen2.5-Coder-7B (Bảng XXVII bản IEEE, Bảng 5.11 báo cáo)')
    r = read('P_replication_ollama/results/qwen2.5-coder_7b_20261111_071717.jsonl')
    for name, cond, pos in (('C0', 'C0', None), ('C1 đầu', 'C1', 0), ('C1 giữa', 'C1', 0.5), ('C1 cuối', 'C1', 1), ('C3', 'C3', None)):
        show(name, [x for x in r if x['cond'] == cond and (pos is None or x['pos'] == pos)])


def s2():
    print('S2, DeepSeek-V4-Flash, 32K (Bảng XVIII bản IEEE)')
    r = read('S2_toolz_real_code/experiments/results/main_ds_32k.jsonl')
    for name, pos in (('đầu', 'start'), ('giữa', 'middle'), ('cuối', 'end')):
        # one record per question: single-function questions use 'start', multi-function ones 'cluster_start'
        multi = {x['item'] for x in r if x['layout'] == 'cluster_' + pos}
        show(f'mã cần thiết ở {name}', [x for x in r if x['layout'] == 'cluster_' + pos
                                         or (x['layout'] == pos and x['item'] not in multi)])


def s3():
    print('S3, 12 câu L4 (Bảng XI bản IEEE, Bảng 5.8 báo cáo)')
    for m in ('haiku', 'sonnet'):
        r = read(f'analysis/03_cross_study/s3_{m}.jsonl')
        t = read(f'analysis/03_cross_study/s3_otrace_{m}.jsonl')
        for name, rows in (('không ngữ cảnh', [x for x in r if x['strategy'] == 'none']),
                           ('chỉ gold viết tay', [x for x in r if x['strategy'] == 'oracle']),
                           ('gold + mã được thực thi', t),
                           ('cả repository', [x for x in r if x['strategy'] == 'full' and x['budget'] is None])):
            show(f'{m}: {name}', [x for x in rows if x['level'] == 'L4' and x['repeat'] == 0], lambda x: x['scores']['correct'])


def s4():
    print('S4-A, 7B 60 mục, 14B 40 mục (Bảng XV bản IEEE, Bảng 5.12 báo cáo); S4-B, C3call (Bảng XIX, 5.15)')
    r = read('S4_scale_ladder_indirect_calls/results/full_20261116_1027/results.jsonl')
    for m in ('qwen2.5-coder:7b', 'qwen2.5-coder:14b'):
        show(f'{m} C0', [x for x in r if x['model'] == m and x['exp'] == 'A' and x['cond'] == 'C0'])
        show(f'{m} C3call: từ chối', [x for x in r if x['model'] == m and x['exp'] == 'B' and x['cond'] == 'C3call'],
             lambda x: x['abstain'])


def s5():
    print('S5, qwen3.5-9B, 16K (Bảng XVI bản IEEE, Bảng 5.13 báo cáo)')
    r = read('S5_fixed_filler_local/pilot/results/q35_16k_*.jsonl')
    for name, cond, pos in (('đầu', 'C1', 0), ('giữa', 'C1', 0.5), ('cuối', 'C1', 1), ('C2 (dồn ra cuối)', 'C2', None)):
        show(name, [x for x in r if x['cond'] == cond and (pos is None or x['pos'] == pos)])


def duyet():
    print('Duyệt bộ chấm S3, vòng 2, 40 bản ghi (báo cáo mục 5.4)')
    from openpyxl import load_workbook
    d = os.path.join(CODE, 'S3_repo_context_strategies', 'audit', 'round2')
    key = {k['code']: k['auto_correct'] == 'True' for k in csv.DictReader(open(os.path.join(d, 'khoa_bo_cham_v2.csv'), encoding='utf8'))}
    v = {}
    for name in ('Thịnh', 'Lâm'):
        rows = list(load_workbook(os.path.join(d, f'S3_audit_v2_{name}_GoogleSheets.xlsx')).worksheets[0].iter_rows(values_only=True))
        head = [str(h or '').strip().lower() for h in rows[0]]
        code, verdict = (next(i for i, h in enumerate(head) if h.startswith(s)) for s in ('mã bản ghi', 'đánh giá'))
        v[name] = {x[code]: str(x[verdict]).strip().lower() == 'đúng' for x in rows[1:] if x[code]}
        print(f'  {name} khớp bộ chấm: {sum(v[name][c] == key[c] for c in key)}/{len(key)}')
    print(f'  hai người khớp nhau: {sum(v["Thịnh"][c] == v["Lâm"][c] for c in key)}/{len(key)}')


ALL = {'s1': s1, 'p': p, 's2': s2, 's3': s3, 's4': s4, 's5': s5, 'duyet': duyet}
if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    for name in sys.argv[1:] or ALL:
        if name not in ALL:
            sys.exit(f'Không có "{name}". Chọn: {" ".join(ALL)}')
        ALL[name]()
