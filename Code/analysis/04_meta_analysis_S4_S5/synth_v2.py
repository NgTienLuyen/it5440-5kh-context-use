# -*- coding: utf-8 -*-
"""Phân tích bổ sung cho bản sửa (v2) của paper khung hai thành phần.

Đọc nhật ký thô của (đường dẫn tính từ project_experiment/):
  S1  S1_semtrace_dep/logs/dev/scalar_qwen7b/qwen7b.jsonl (chấm lại bằng bộ phân tích hiện hành)
  P   P_replication_ollama/results/qwen2.5-coder_7b_20261111_071717.jsonl
  S4  S4_scale_ladder_indirect_calls/results/full_20261116_1027/results.jsonl
  S5  S5_fixed_filler_local/pilot/results/*.jsonl  (D2)
  S3  analysis/03_cross_study/s3.json (số liệu mức ô)
Ghi ra: v2.json, output/tab_s4.tex, output/tab_s4b.tex, output/tab_s5.tex, output/tab_meta.tex, output/figures/f_meta.pdf

Chạy: python analysis/run_all.py (hoặc python analysis/04_meta_analysis_S4_S5/synth_v2.py)
"""
import json, glob, math, random, os, sys, collections
from math import comb

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[os.pardir] * 2))  # project_experiment
OUT = os.path.dirname(__file__)
PAPER = os.path.join(OUT, 'output')  # tab_*.tex, figures/f_meta.pdf
sys.path.insert(0, os.path.join(ROOT, 'S1_semtrace_dep', 'src'))
B_ITERS, SEED = 10000, 7


def mcnemar(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    c = (p + z * z / 2 / n) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n)
    return (100 * (c - h), 100 * (c + h))


def boot_mean(vals, seed=SEED):
    rng = random.Random(seed)
    n = len(vals)
    ms = sorted(sum(vals[rng.randrange(n)] for _ in range(n)) / n for _ in range(B_ITERS))
    return 100 * ms[int(0.025 * B_ITERS)], 100 * ms[int(0.975 * B_ITERS) - 1]


def profile(items):
    """items: list of dict pos->bool (keys 's','m','e'). Trả E, D, SE và bootstrap CI."""
    n = len(items)
    e = [int(it['e']) - int(it['s']) for it in items]
    d = [(int(it['s']) + int(it['e'])) / 2 - int(it['m']) for it in items]
    def se(v):
        m = sum(v) / n
        return 100 * math.sqrt(sum((x - m) ** 2 for x in v) / (n - 1) / n)
    bs = sum(1 for it in items if it['s'] and not it['e'])
    be = sum(1 for it in items if it['e'] and not it['s'])
    return {'n': n, 'acc': {k: sum(it[k] for it in items) for k in 'sme'},
            'E': 100 * sum(e) / n, 'E_se': se(e), 'E_ci': boot_mean(e),
            'D': 100 * sum(d) / n, 'D_se': se(d), 'D_ci': boot_mean(d, SEED + 1),
            'start_only': bs, 'end_only': be, 'p_E': mcnemar(bs, be)}


def dersimonian_laird(est, se):
    w = [1 / s ** 2 for s in se]
    fe = sum(wi * x for wi, x in zip(w, est)) / sum(w)
    q = sum(wi * (x - fe) ** 2 for wi, x in zip(w, est))
    k = len(est)
    c = sum(w) - sum(wi ** 2 for wi in w) / sum(w)
    tau2 = max(0.0, (q - (k - 1)) / c) if c > 0 else 0.0
    wr = [1 / (s ** 2 + tau2) for s in se]
    re = sum(wi * x for wi, x in zip(wr, est)) / sum(wr)
    se_re = math.sqrt(1 / sum(wr))
    i2 = max(0.0, (q - (k - 1)) / q) * 100 if q > 0 else 0.0
    # p của Q (chi-square, k-1 bậc tự do) bằng chuỗi gamma không đầy đủ
    def chi2_sf(x, df):
        a = df / 2.0; x2 = x / 2.0
        if x2 <= 0: return 1.0
        s, t, i = 0.0, 1.0 / a, 0
        while t > 1e-15 and i < 1000:
            s += t; i += 1; t *= x2 / (a + i)
        lower = s * math.exp(-x2 + a * math.log(x2) - math.lgamma(a))
        return max(0.0, 1 - lower)
    z = re / se_re
    p_re = math.erfc(abs(z) / math.sqrt(2))
    return {'fe': fe, 'fe_se': math.sqrt(1 / sum(w)), 're': re, 're_se': se_re,
            're_ci': (re - 1.96 * se_re, re + 1.96 * se_re), 'p_re': p_re,
            'Q': q, 'p_Q': chi2_sf(q, k - 1), 'I2': i2, 'tau2': tau2, 'k': k}


def jl(path):
    with open(path, encoding='utf8') as f:
        return [json.loads(l) for l in f if l.strip()]


R = {}

# ---------------- S1 (chấm lại) ----------------
from it5440.run.parser import extract_answer, grade_output
s1 = collections.defaultdict(dict)
for r in jl(os.path.join(ROOT, 'S1_semtrace_dep/logs/dev/scalar_qwen7b/qwen7b.jsonl')):
    p, _ = extract_answer(r['raw'])
    g = bool(grade_output(p, r['answer']))
    key = 'c0' if r['cond'] == 'C0' else {0: 's', 0.5: 'm', 1: 'e'}[r['pos']]
    s1[r['item_id']][key] = g
R['S1'] = profile(list(s1.values()))

# ---------------- P ----------------
pp = collections.defaultdict(dict)
pcap = collections.Counter()
for r in jl(os.path.join(ROOT, 'P_replication_ollama/results/qwen2.5-coder_7b_20261111_071717.jsonl')):
    key = r['cond'] if r['cond'] != 'C1' else {0.0: 's', 0.5: 'm', 1.0: 'e'}[r['pos']]
    pp[r['i']][key] = bool(r['correct'])
R['P'] = profile(list(pp.values()))

# ---------------- S4 (M4, thang quy mô) ----------------
s4raw = jl(os.path.join(ROOT, 'S4_scale_ladder_indirect_calls/results/full_20261116_1027/results.jsonl'))
s4 = collections.defaultdict(lambda: collections.defaultdict(dict))
s4meta = collections.defaultdict(lambda: collections.Counter())
for r in s4raw:
    s4[(r['model'], r['exp'])][r['item']][r['cond']] = r
S4 = {}
posmap = {'C1@0.0': 's', 'C1@0.5': 'm', 'C1@1.0': 'e'}
for m in ['qwen2.5-coder:3b', 'qwen2.5-coder:7b', 'qwen2.5-coder:14b']:
    its = s4[(m, 'A')]
    ids40 = [i for i in its if i < 40]
    def acc(cond, ids):
        return sum(its[i][cond]['correct'] for i in ids)
    def cap(cond, ids):
        return sum(its[i][cond]['hit_cap'] for i in ids)
    def abst(cond, ids):
        return sum(its[i][cond]['abstain'] for i in ids)
    ids = sorted(its)
    prof = profile([{posmap[c]: its[i][c]['correct'] for c in posmap} for i in ids]) if m != 'qwen2.5-coder:3b' else None
    c0ok = [i for i in ids if its[i]['C0']['correct']]
    S4[m] = {'n': len(ids), 'n40': len(ids40),
             'acc40': {c: acc(c, ids40) for c in ['C0'] + list(posmap)},
             'acc': {c: acc(c, ids) for c in ['C0'] + list(posmap)},
             'cap': {c: cap(c, ids) for c in ['C0'] + list(posmap)},
             'abst': {c: abst(c, ids) for c in ['C0'] + list(posmap)},
             'R': {c: [sum(its[i][c]['correct'] for i in c0ok), len(c0ok)] for c in posmap},
             'profile': prof}
# H2: 14B - 7B điểm trung bình có nhiễu trên 40 mục chung
d = []
for i in range(40):
    a7 = sum(s4[('qwen2.5-coder:7b', 'A')][i][c]['correct'] for c in posmap) / 3
    a14 = sum(s4[('qwen2.5-coder:14b', 'A')][i][c]['correct'] for c in posmap) / 3
    d.append(a14 - a7)
S4['H2_diff'] = 100 * sum(d) / len(d)
S4['H2_ci'] = boot_mean(d)
# Exp B
EB = {}
for m in ['qwen2.5-coder:7b', 'qwen2.5-coder:14b']:
    its = s4[(m, 'B')]
    ids = sorted(its)
    def cnt(cond, f):
        return sum(f(its[i][cond]) for i in ids)
    flips = sum(its[i]['C0']['correct'] != its[i]['C3ref']['correct'] for i in ids)
    EB[m] = {'n': len(ids),
             'acc': {c: cnt(c, lambda r: r['correct']) for c in ['C0', 'C3ref', 'C3call', 'C1@0.5']},
             'abstain_C3call': cnt('C3call', lambda r: r['abstain']),
             'cap_C3call': cnt('C3call', lambda r: r['hit_cap']),
             'wrong_answer_C3call': cnt('C3call', lambda r: (not r['abstain']) and r['parsed'] and not r['correct']),
             'flip_C0_C3ref': flips}
S4['B'] = EB
R['S4_7B'] = S4['qwen2.5-coder:7b']['profile']
R['S4_14B'] = S4['qwen2.5-coder:14b']['profile']

# ---------------- S5 (ruby, D2 độn cố định) ----------------
S5 = {}
for tag, model in [('q25c', 'qwen2.5-coder:7b'), ('q35', 'qwen3.5:9b')]:
    for L in ['4k', '16k']:
        dd = collections.defaultdict(dict)
        for f in sorted(glob.glob(os.path.join(ROOT, f'S5_fixed_filler_local/pilot/results/{tag}_{L}_seed*.jsonl'))):
            seed = os.path.basename(f).split('seed')[1][0]
            for r in jl(f):
                key = r['cond'] if r['cond'] != 'C1' else {0.0: 's', 0.5: 'm', 1.0: 'e'}[r['pos']]
                dd[(seed, r['i'])][key] = r
        ids = sorted(dd)
        prof = profile([{k: bool(dd[i][k]['correct']) for k in 'sme'} for i in ids])
        c0ok = [i for i in ids if dd[i]['C0']['correct']]
        fh = sum(len({dd[i][k]['filler_hash'] for k in 'sme'}) == 1 for i in ids)
        S5[f'{tag}_{L}'] = {
            'model': model, 'L': L, 'n': len(ids),
            'acc': {k: sum(bool(dd[i][k]['correct']) for i in ids) for k in ['C0', 's', 'm', 'e', 'C2', 'C3']},
            'cap': {k: sum(dd[i][k]['output_tokens'] >= 2048 for i in ids) for k in ['C0', 's', 'm', 'e', 'C2', 'C3']},
            'R': {k: [sum(bool(dd[i][k]['correct']) for i in c0ok), len(c0ok)] for k in 'sme'},
            'mid_vs_start': [sum(dd[i]['s']['correct'] and not dd[i]['m']['correct'] for i in ids),
                             sum(dd[i]['m']['correct'] and not dd[i]['s']['correct'] for i in ids)],
            'mid_vs_end': [sum(dd[i]['e']['correct'] and not dd[i]['m']['correct'] for i in ids),
                           sum(dd[i]['m']['correct'] and not dd[i]['e']['correct'] for i in ids)],
            'filler_hash_same': fh, 'profile': prof,
            'prompt_tokens': [min(dd[i]['m']['prompt_tokens'] for i in ids), max(dd[i]['m']['prompt_tokens'] for i in ids)]}
        for k in ('mid_vs_start', 'mid_vs_end'):
            S5[f'{tag}_{L}'][k].append(mcnemar(*S5[f'{tag}_{L}'][k][:2]))
# độ dài: qwen3.5 vị trí giữa 4k -> 16k
def mid_len(tag):
    a = {}
    for L in ['4k', '16k']:
        for f in sorted(glob.glob(os.path.join(ROOT, f'S5_fixed_filler_local/pilot/results/{tag}_{L}_seed*.jsonl'))):
            seed = os.path.basename(f).split('seed')[1][0]
            for r in jl(f):
                if r['cond'] == 'C1' and r['pos'] == 0.5:
                    a.setdefault((seed, r['i']), {})[L] = bool(r['correct'])
    worse = sum(v['4k'] and not v['16k'] for v in a.values())
    better = sum(v['16k'] and not v['4k'] for v in a.values())
    return [worse, better, mcnemar(worse, better)]
S5['q35_mid_4k_to_16k'] = mid_len('q35')
R['S5_7B_4k'] = S5['q25c_4k']['profile']
R['S5_7B_16k'] = S5['q25c_16k']['profile']
R['S5_q35_4k'] = S5['q35_4k']['profile']
R['S5_q35_16k'] = S5['q35_16k']['profile']

# ---------------- Gộp E, D cho họ Qwen2.5-Coder (CoT, nhiễu cùng cấu trúc) ----------------
fam = ['S1', 'P', 'S4_7B', 'S4_14B', 'S5_7B_4k']
META = {
    'E': dersimonian_laird([R[k]['E'] for k in fam], [R[k]['E_se'] for k in fam]),
    'D': dersimonian_laird([R[k]['D'] for k in fam], [R[k]['D_se'] for k in fam]),
    'E_7B_only': dersimonian_laird([R[k]['E'] for k in fam if k != 'S4_14B'], [R[k]['E_se'] for k in fam if k != 'S4_14B']),
    'runs': fam,
}
# Sensitivity of pooled D (added after the 07/12/2026 review): the analysis WITH P is the primary one;
# dropping P and leave-one-out are sensitivity analyses. P's negative D is not attributed to V1 here,
# because the distractor-pool composition of P does not differ by position (03_cross_study/pilot/regen.json).
META['D_without_P'] = dersimonian_laird([R[k]['D'] for k in fam if k != 'P'], [R[k]['D_se'] for k in fam if k != 'P'])
META['D_leave_one_out'] = {k: dersimonian_laird([R[j]['D'] for j in fam if j != k], [R[j]['D_se'] for j in fam if j != k]) for k in fam}

# ---------------- S3: tương quan mức ô không gồm ô tham chiếu ----------------
s3 = json.load(open(os.path.join(ROOT, 'analysis/03_cross_study/s3.json'), encoding='utf8'))
S3R = {}
for m in ['haiku', 'sonnet']:
    xs, ys = [], []
    for k, v in s3['context_recall'].items():
        if k.startswith(m + '|'):
            xs.append(v); ys.append(s3['cells'][k]['acc'])
    n = len(xs); mx = sum(xs) / n; my = sum(ys) / n
    r = sum((a - mx) * (b - my) for a, b in zip(xs, ys)) / math.sqrt(sum((a - mx) ** 2 for a in xs) * sum((b - my) ** 2 for b in ys))
    S3R[m] = {'n_cells': n, 'r': r}
    # loại thêm chiến lược cắt đầu (E2) và tệp cố định (E3): chỉ BM25 + DGC
    xs2 = [s3['context_recall'][k] for k in s3['context_recall'] if k.startswith(m + '|') and k.split('|')[1] in ('bm25', 'dgc')]
    ys2 = [s3['cells'][k]['acc'] for k in s3['context_recall'] if k.startswith(m + '|') and k.split('|')[1] in ('bm25', 'dgc')]
    n2 = len(xs2); mx = sum(xs2) / n2; my = sum(ys2) / n2
    S3R[m]['r_bm25_dgc'] = sum((a - mx) * (b - my) for a, b in zip(xs2, ys2)) / math.sqrt(sum((a - mx) ** 2 for a in xs2) * sum((b - my) ** 2 for b in ys2))
    S3R[m]['n_bm25_dgc'] = n2

json.dump({'profiles': R, 'S4': S4, 'S5': S5, 'meta': META, 'S3_r': S3R},
          open(os.path.join(OUT, 'v2.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1, default=str)

# ---------------- Bảng LaTeX ----------------
def f1(x):
    return ('%.1f' % x).replace('.', ',').replace('-', '−')
def pct(k, n):
    return f1(100 * k / n)
def pf(p):
    if p < 1e-4: return '$<10^{-4}$'
    if p < 0.001: return ('%.4f' % p).replace('.', ',')
    return ('%.3f' % p).replace('.', ',')

# tab_s4
L = [r'\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}lrrrrrr@{}}\toprule',
     r'Mô hình & $n$ & C0 & Đầu & Giữa & Cuối & $E$ [KTC 95\%] \\\midrule']
for m, lab in [('qwen2.5-coder:3b', '3B'), ('qwen2.5-coder:7b', '7B'), ('qwen2.5-coder:14b', '14B')]:
    s = S4[m]; n = s['n']; a = s['acc']
    E = '--' if s['profile'] is None else f"{f1(s['profile']['E'])} [{f1(s['profile']['E_ci'][0])}; {f1(s['profile']['E_ci'][1])}]"
    L.append(f"Qwen2.5-Coder-{lab} & {n} & {pct(a['C0'],n)} & {pct(a['C1@0.0'],n)} & {pct(a['C1@0.5'],n)} & {pct(a['C1@1.0'],n)} & {E} \\\\")
L.append(r'\bottomrule\end{tabular*}')
open(os.path.join(PAPER, 'tab_s4.tex'), 'w', encoding='utf8').write('\n'.join(L) + '\n')

# tab_s4b: thí nghiệm B (lời gọi gián tiếp), tách riêng để cột không lẫn với thí nghiệm A
L = [r'\begin{tabular}{@{}lrrrrrrrr@{}}\toprule',
     r' & & \multicolumn{4}{c}{Độ chính xác (\%)} & \multicolumn{3}{c@{}}{Phản hồi ở C3call} \\\cmidrule(lr){3-6}\cmidrule(l){7-9}',
     r'Mô hình & $n$ & C0 & C3ref & C3call & C1 giữa & Từ chối & Đoán sai & Không đáp án \\\midrule']
for m, lab in [('qwen2.5-coder:7b', '7B'), ('qwen2.5-coder:14b', '14B')]:
    b = S4['B'][m]; n = b['n']; a = b['acc']
    no_ans = n - a['C3call'] - b['abstain_C3call'] - b['wrong_answer_C3call']
    L.append(f"Qwen2.5-Coder-{lab} & {n} & {pct(a['C0'],n)} & {pct(a['C3ref'],n)} & {pct(a['C3call'],n)} & {pct(a['C1@0.5'],n)} & {b['abstain_C3call']} & {b['wrong_answer_C3call']} & {no_ans} \\\\")
L.append(r'\bottomrule\end{tabular}')
open(os.path.join(PAPER, 'tab_s4b.tex'), 'w', encoding='utf8').write('\n'.join(L) + '\n')

# tab_s5
L = [r'\begin{tabular}{@{}llrrrrrrr@{}}\toprule',
     r'Mô hình & $L$ & C0 & Đầu & Giữa & Cuối & C2 & C3 & $D$ [KTC 95\%] \\\midrule']
for key, lab in [('q35_4k', 'qwen3.5-9B'), ('q35_16k', ''), ('q25c_4k', 'Qwen2.5-Coder-7B'), ('q25c_16k', '')]:
    s = S5[key]; n = s['n']; a = s['acc']; pr = s['profile']
    L.append(f"{lab} & {s['L'].upper()} & {pct(a['C0'],n)} & {pct(a['s'],n)} & {pct(a['m'],n)} & {pct(a['e'],n)} & {pct(a['C2'],n)} & {pct(a['C3'],n)} & {f1(pr['D'])} [{f1(pr['D_ci'][0])}; {f1(pr['D_ci'][1])}] \\\\")
    if key == 'q35_16k':
        L.append(r'\midrule')
L.append(r'\bottomrule\end{tabular}')
open(os.path.join(PAPER, 'tab_s5.tex'), 'w', encoding='utf8').write('\n'.join(L) + '\n')

# tab_meta
names = {'S1': 'S1 (7B, RTX A2000)', 'P': 'P (7B, M2 Pro)', 'S4_7B': 'S4 (7B, M4 Pro)', 'S4_14B': 'S4 (14B, M4 Pro)',
         'S5_7B_4k': 'S5 (7B, M2 Pro, 4K)', 'S5_7B_16k': 'S5 (7B, 16K; sàn)', 'S5_q35_4k': 'S5 (qwen3.5-9B, 4K)', 'S5_q35_16k': 'S5 (qwen3.5-9B, 16K)'}
L = [r'\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}lrrrr@{}}\toprule',
     r'Lần chạy & $n$ & đầu:cuối & $E$ [KTC 95\%] & $D$ [KTC 95\%] \\\midrule',
     r'\multicolumn{5}{@{}l}{\textit{Họ Qwen2.5-Coder, suy luận từng bước, nhiễu cùng cấu trúc}} \\']
for k in fam:
    p = R[k]
    L.append(f"{names[k]} & {p['n']} & {p['start_only']}:{p['end_only']} & {f1(p['E'])} [{f1(p['E_ci'][0])}; {f1(p['E_ci'][1])}] & {f1(p['D'])} [{f1(p['D_ci'][0])}; {f1(p['D_ci'][1])}] \\\\")
me, md = META['E'], META['D']
L.append(r'\midrule')
L.append(f"Gộp hiệu ứng ngẫu nhiên (5 lần chạy) & 260 & & {f1(me['re'])} [{f1(me['re_ci'][0])}; {f1(me['re_ci'][1])}] & {f1(md['re'])} [{f1(md['re_ci'][0])}; {f1(md['re_ci'][1])}] \\\\")
L.append(f"\\quad $Q$ ($p$); $I^2$ & & & {f1(me['Q'])} ({pf(me['p_Q'])}); {me['I2']:.0f}\\% & {f1(md['Q'])} ({pf(md['p_Q'])}); {md['I2']:.0f}\\% \\\\")
L.append(r'\midrule')
L.append(r'\multicolumn{5}{@{}l}{\textit{Mô hình khác, cùng giao thức hoặc mã thật}} \\')
for k in ['S5_q35_4k', 'S5_q35_16k']:
    p = R[k]
    L.append(f"{names[k]} & {p['n']} & {p['start_only']}:{p['end_only']} & {f1(p['E'])} [{f1(p['E_ci'][0])}; {f1(p['E_ci'][1])}] & {f1(p['D'])} [{f1(p['D_ci'][0])}; {f1(p['D_ci'][1])}] \\\\")
L.append(r"S2 gộp (DeepSeek-V4-Flash, Qwen3.6-27B; toolz) & 80 & & +6,0 [1,3; 10,8] & 0,3 [−3,0; 3,5] \\")
L.append(r'\bottomrule\end{tabular*}')
open(os.path.join(PAPER, 'tab_meta.tex'), 'w', encoding='utf8').write('\n'.join(L) + '\n')

# ---------------- Hình rừng (forest plot) ----------------
try:
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    B_, O_, G_, GR, INK, SUB = '#2a78d6', '#eb6834', '#1baf7a', '#8a8a85', '#0b0b0b', '#52514e'
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 7.5, 'axes.edgecolor': '#c9c8c3', 'axes.labelcolor': SUB,
                         'xtick.color': SUB, 'ytick.color': SUB, 'axes.spines.top': False, 'axes.spines.right': False,
                         'axes.titlesize': 8, 'axes.titleweight': 'bold', 'axes.titlecolor': INK, 'pdf.fonttype': 42})
    rows = [(names[k], R[k]['E'], R[k]['E_ci'], B_) for k in fam]
    rows.append(('Gộp Qwen2.5-Coder (HUN)', me['re'], me['re_ci'], INK))
    rows += [(names[k], R[k]['E'], R[k]['E_ci'], G_) for k in ['S5_q35_4k', 'S5_q35_16k']]
    rows.append(('S2 gộp (27B, V4-Flash; toolz)', 6.0, (1.3, 10.8), O_))
    rowsD = [(names[k], R[k]['D'], R[k]['D_ci'], B_) for k in fam]
    rowsD.append(('Gộp Qwen2.5-Coder (HUN)', md['re'], md['re_ci'], INK))
    rowsD += [(names[k], R[k]['D'], R[k]['D_ci'], G_) for k in ['S5_q35_4k', 'S5_q35_16k']]
    rowsD.append(('S2 gộp (27B, V4-Flash; toolz)', 0.3, (-3.0, 3.5), O_))
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.9), dpi=300, sharey=True)
    for ax, rr, title, lab in ((axs[0], rows, '(a) E = cuối − đầu (đ.p.t.)', 'E'), (axs[1], rowsD, '(b) D = TB(đầu, cuối) − giữa (đ.p.t.)', 'D')):
        for j, (nm, v, ci, c) in enumerate(rr):
            y = len(rr) - 1 - j
            ax.errorbar(v, y, xerr=[[v - ci[0]], [ci[1] - v]], fmt='D' if 'Gộp' in nm else 'o', color=c, ms=4 if 'Gộp' in nm else 3.2, lw=1, capsize=1.5)
        ax.axvline(0, color=GR, lw=0.7, ls='--')
        ax.set_yticks(range(len(rr))); ax.set_yticklabels([r[0] for r in rr][::-1])
        ax.set_title(title, loc='left'); ax.xaxis.grid(True, color='#e6e5e1', lw=0.6); ax.set_axisbelow(True); ax.tick_params(length=0)
    plt.tight_layout(w_pad=1.5)
    plt.savefig(os.path.join(PAPER, 'figures', 'f_meta.pdf')); plt.close()
except Exception as ex:  # hình là tùy chọn
    print('Không vẽ được hình:', ex)

print(json.dumps({'meta_E': META['E'], 'meta_D': META['D'], 'E_7B_only': META['E_7B_only'],
                  'profiles': {k: {x: R[k][x] for x in ('n', 'E', 'E_ci', 'D', 'D_ci', 'start_only', 'end_only', 'p_E', 'acc')} for k in R},
                  'S4_H2': [S4['H2_diff'], S4['H2_ci']], 'S4_R': {m: S4[m]['R'] for m in ['qwen2.5-coder:7b', 'qwen2.5-coder:14b']},
                  'S4_cap': {m: S4[m]['cap'] for m in ['qwen2.5-coder:7b', 'qwen2.5-coder:14b']},
                  'S4_B': S4['B'], 'S5_R': {k: S5[k]['R'] for k in ['q25c_4k', 'q35_4k', 'q35_16k']},
                  'S5_cap': {k: S5[k]['cap'] for k in ['q25c_4k', 'q25c_16k', 'q35_16k']},
                  'S5_mid': {k: [S5[k]['mid_vs_start'], S5[k]['mid_vs_end']] for k in ['q35_16k', 'q25c_4k']},
                  'q35_mid_len': S5['q35_mid_4k_to_16k'], 'S3_r': S3R}, ensure_ascii=False, indent=1, default=str))
