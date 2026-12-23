"""S3: which definition of "sufficient evidence" is right, and what follows for a, u and g.

Written after the instructor's third review (23/12/2026). All analyses here are post hoc and use the
existing logs only (no model calls).

  1. l4_conditions : the 12 multi-hop data-flow items (L4) under four reference conditions. If the
                     hand-written gold were sufficient, the gold oracle would be answered as well as
                     the trace oracle and the full repository. It is not (4/12 and 5/12 vs 12/12).
  2. cross         : cross table hand-written gold x trace-derived gold on the 44 items that have an
                     execution trace, two strategies (BM25, DGC), four budgets = 352 pairs.
  3. dacc          : accuracy difference between two strategies split into the parts due to a, u, g.
                     Acc = a u + (1-a) g; the part of one factor is its marginal effect averaged over
                     the 3! orders in which the three factors can be switched (Shapley value), so the
                     three parts add up exactly to the difference. In closed form, with bars for the
                     mean of the two strategies: D_a = (a2-a1)(u_bar - g_bar), D_u = a_bar (u2-u1),
                     D_g = (1 - a_bar)(g2-g1). If a strategy has no sufficient
                     item at a budget (truncation at 2K), its u is undefined and takes the value of
                     the other strategy, i.e. the u part is 0 there.
  4. coverage      : accuracy by the share of hand-written gold units present in full (V is binary and
                     hides partial evidence).
  5. gold_check    : the hand-written gold of an item is called adequate when BOTH models answer
                     correctly from the gold oracle. Uses the outcome of the evaluated models, so it is
                     a post hoc check and not a definition of sufficiency.

Input : s3_haiku.jsonl, s3_sonnet.jsonl, s3_otrace_haiku.jsonl, s3_otrace_sonnet.jsonl (s3_rescore.py),
        ../../S3_repo_context_strategies/data/items.v1.jsonl
Output: s3_sufficiency.json; tab_s3_l4.tex, tab_s3_cross.tex, tab_s3_dacc.tex, tab_s3_cover.tex
        and the same tables with Vietnamese labels (tab_*_vi.tex)
"""
import json
import os
from collections import Counter
from itertools import permutations

HERE = os.path.dirname(os.path.abspath(__file__))
STRATS = ('bm25', 'dgc')
BUDGETS = (2000, 4000, 8000, 16000)
MODELS = ('haiku', 'sonnet')


def read(path):
    with open(path, encoding='utf8') as f:
        return [json.loads(l) for l in f]


ITEMS = {i['id']: i for i in read(os.path.join(HERE, '..', '..', 'S3_repo_context_strategies', 'data', 'items.v1.jsonl'))}
REC = {m: {(r['strategy'], r['budget'], r['item_id']): r
           for r in read(os.path.join(HERE, f's3_{m}.jsonl')) if r['repeat'] == 0} for m in MODELS}
OTR = {m: {r['item_id']: r for r in read(os.path.join(HERE, f's3_otrace_{m}.jsonl'))} for m in MODELS}


def ok(r):
    return int(r['scores']['correct'])


def hand(r):
    return r['scores']['context_recall'] >= 1.0


def missing(r):
    """Executed units that are not in the context as full code."""
    return set(ITEMS[r['item_id']]['executed_units']) - set(r['context'].get('full_units') or [])


def pct(k, n):
    return None if n == 0 else 100.0 * k / n


def mean(x):
    return sum(x) / len(x)


out = {}
L4 = [i for i in ITEMS if ITEMS[i]['level'] == 'L4']
TRACED = [i for i in ITEMS if ITEMS[i]['executed_units']]

# 1. L4 under four reference conditions ---------------------------------------------------------------
conds = {}
for name, get in (('none', lambda m, i: REC[m]['none', None, i]), ('oracle', lambda m, i: REC[m]['oracle', None, i]),
                  ('oracle_trace', lambda m, i: OTR[m][i]), ('full', lambda m, i: REC[m]['full', None, i])):
    ctx = [get('haiku', i)['context'] for i in L4]
    conds[name] = {'n': len(L4), 'mean_full_units_in_context': mean([len(c.get('full_units') or []) for c in ctx]),
                   'mean_ctx_tokens': mean([c['context_est_tokens'] for c in ctx])}
    for m in MODELS:
        conds[name][m] = sum(ok(get(m, i)) for i in L4)
out['l4_conditions'] = conds

# all question--budget pairs of L4 that are sufficient under the hand-written gold
pairs = []
for s in STRATS:
    for b in BUDGETS:
        for i in L4:
            r = REC['haiku'][s, b, i]
            if hand(r):
                pairs.append({'strategy': s, 'budget': b, 'item': i, 'executed': len(ITEMS[i]['executed_units']),
                              'missing': len(missing(r)),
                              'correct': {m: ok(REC[m][s, b, i]) for m in MODELS},
                              'correct_gold_oracle': {m: ok(REC[m]['oracle', None, i]) for m in MODELS}})
out['l4_hand_sufficient_pairs'] = pairs

# 2. cross table -------------------------------------------------------------------------------------
CELLS = ('both', 'hand_only', 'trace_only', 'neither')


def cross(ids):
    t = {c: {'n': 0, 'haiku': 0, 'sonnet': 0} for c in CELLS}
    for s in STRATS:
        for b in BUDGETS:
            for i in ids:
                r = REC['haiku'][s, b, i]  # contexts are deterministic: identical across models
                h, tr = hand(r), not missing(r)
                c = 'both' if h and tr else 'hand_only' if h else 'trace_only' if tr else 'neither'
                t[c]['n'] += 1
                for m in MODELS:
                    t[c][m] += ok(REC[m][s, b, i])
    return t


out['cross'] = {'all': cross(TRACED), 'L1-L3': cross([i for i in TRACED if ITEMS[i]['level'] in ('L1', 'L2', 'L3')]),
                'n_items': len(TRACED), 'items_by_level': dict(Counter(ITEMS[i]['level'] for i in TRACED))}
for L in ('L1', 'L2', 'L3', 'L4'):
    out['cross'][L] = cross([i for i in TRACED if ITEMS[i]['level'] == L])


# 3. accuracy difference split into a, u, g ------------------------------------------------------------
def v_trace(r):
    """Trace-derived gold; items without a trace fall back to the hand-written gold (as in s3_dec_v2)."""
    return not missing(r) if ITEMS[r['item_id']]['executed_units'] else hand(r)


def aug(m, s, b, v):
    R = [REC[m][s, b, i] for i in ITEMS]
    V = [r for r in R if v(r)]
    N = [r for r in R if not v(r)]
    return [len(V) / len(R), mean([ok(r) for r in V]) if V else None, mean([ok(r) for r in N]) if N else None]


def acc(x):
    return x[0] * x[1] + (1 - x[0]) * x[2]


def split(p, q):
    p, q = list(p), list(q)
    for j in (1, 2):  # an undefined u or g takes the other strategy's value
        p[j] = q[j] if p[j] is None else p[j]
        q[j] = p[j] if q[j] is None else q[j]
    part = [0.0, 0.0, 0.0]
    for order in permutations(range(3)):
        x = p[:]
        for j in order:
            y = x[:]
            y[j] = q[j]
            part[j] += acc(y) - acc(x)
            x = y
    part = [v / 6 for v in part]
    a_, u_, g_ = ((p[j] + q[j]) / 2 for j in range(3))
    closed = ((q[0] - p[0]) * (u_ - g_), a_ * (q[1] - p[1]), (1 - a_) * (q[2] - p[2]))
    assert max(abs(x - y) for x, y in zip(part, closed)) < 1e-12
    return [100 * v for v in part], 100 * (acc(q) - acc(p))


out['dacc'] = {}
for gold, v in (('hand', hand), ('trace', v_trace)):
    for x, y in (('full', 'bm25'), ('full', 'dgc'), ('bm25', 'dgc')):
        for m in MODELS:
            per = {b: split(aug(m, x, b, v), aug(m, y, b, v)) for b in BUDGETS}
            for part, d in per.values():
                assert abs(sum(part) - d) < 1e-9
            avg = [mean([per[b][0][j] for b in BUDGETS]) for j in range(3)]
            out['dacc'][f'{gold}|{x}->{y}|{m}'] = {
                'dacc': mean([per[b][1] for b in BUDGETS]), 'a': avg[0], 'u': avg[1], 'g': avg[2],
                'by_budget': {b: dict(zip('aug', per[b][0]), dacc=per[b][1]) for b in BUDGETS}}

# why g differs: accuracy of both strategies on the pairs that only DGC covers fully, and on those neither covers
comp = {}
for name, cond in (('dgc_only', lambda hb, hd: hd and not hb), ('bm25_only', lambda hb, hd: hb and not hd),
                   ('neither', lambda hb, hd: not hb and not hd), ('both', lambda hb, hd: hb and hd)):
    sel = [(b, i) for b in BUDGETS for i in ITEMS if cond(hand(REC['haiku']['bm25', b, i]), hand(REC['haiku']['dgc', b, i]))]
    comp[name] = {'n': len(sel), **{f'{m}|{s}': sum(ok(REC[m][s, b, i]) for b, i in sel) for m in MODELS for s in STRATS}}
out['coverage_overlap'] = comp

# 4. accuracy by covered share of the hand-written gold ------------------------------------------------
BINS = ('0', '<50', '50-<100', '100')
cov = {c: {'n': 0, 'haiku': 0, 'sonnet': 0} for c in BINS}
for s in STRATS:
    for b in BUDGETS:
        for i in ITEMS:
            x = REC['haiku'][s, b, i]['scores']['context_recall']
            c = '0' if x == 0 else '<50' if x < 0.5 else '50-<100' if x < 1 else '100'
            cov[c]['n'] += 1
            for m in MODELS:
                cov[c][m] += ok(REC[m][s, b, i])
out['coverage'] = cov
out['errors'] = {m: {'all': sum(cov[c]['n'] - cov[c][m] for c in BINS),
                     'gold_incomplete': sum(cov[c]['n'] - cov[c][m] for c in BINS[:3])} for m in MODELS}

# 5. post hoc check of the hand-written gold -----------------------------------------------------------
good = [i for i in ITEMS if all(ok(REC[m]['oracle', None, i]) for m in MODELS)]
chk = {'adequate_items': len(good), 'other_items_by_level': dict(Counter(ITEMS[i]['level'] for i in ITEMS if i not in good))}
for name, ids in (('adequate', good), ('other', [i for i in ITEMS if i not in good])):
    R = [REC[m][s, b, i] for m in MODELS for s in STRATS for b in BUDGETS for i in ids if hand(REC[m][s, b, i])]
    chk[name] = {'k': sum(map(ok, R)), 'n': len(R)}
out['gold_check'] = chk

with open(os.path.join(HERE, 's3_sufficiency.json'), 'w', encoding='utf8', newline='\n') as f:
    json.dump(out, f, indent=1)


# tables -----------------------------------------------------------------------------------------------
def sgn(x, vi):
    t = f'{abs(x):.1f}'
    if vi:
        t = t.replace('.', '{,}')
    return ('$+$' if float(f'{x:.1f}') > 0 else '$-$' if float(f'{x:.1f}') < 0 else '') + t


def num(x, vi):
    return f'{x:,.0f}'.replace(',', '.' if vi else '\\,')


def write(name, lines):
    with open(os.path.join(HERE, name), 'w', encoding='utf8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')


def share(d, m):
    return f"{d[m]} ({100 * d[m] / d['n']:.0f})" if d['n'] else '0'


for vi in (False, True):
    suf = '_vi' if vi else ''
    T = (lambda e, v: v) if vi else (lambda e, v: e)
    t = ['\\begin{tabular*}{\\linewidth}{@{\\extracolsep{\\fill}}lrrr@{}}\\toprule',
         T('Context', 'Ngữ cảnh') + ' & Token & Haiku & Sonnet \\\\\\midrule']
    for k, lab in (('none', T('None', 'Không có')), ('oracle', T('Hand-written gold only', 'Chỉ gold viết tay')),
                   ('oracle_trace', T('Gold plus executed units', 'Gold và mã được thực thi')),
                   ('full', T('Full repository', 'Cả repository'))):
        c = conds[k]
        t.append(f"{lab} & {num(c['mean_ctx_tokens'], vi)} & {c['haiku']}/12 & {c['sonnet']}/12 \\\\")
    write(f'tab_s3_l4{suf}.tex', t + ['\\bottomrule\\end{tabular*}'])

    t = ['\\begin{tabular*}{\\linewidth}{@{\\extracolsep{\\fill}}llrrrrrr@{}}\\toprule',
         ' & & \\multicolumn{3}{c}{L1--L3} & \\multicolumn{3}{c@{}}{L4} \\\\\\cmidrule(lr){3-5}\\cmidrule(l){6-8}',
         T('Hand & Trace', 'Viết tay & Vết') + ' & $n$ & $H$ & $S$ & $n$ & $H$ & $S$ \\\\\\midrule']
    yes, no = T('suff.', 'đủ'), T('insuff.', 'thiếu')
    for c, lab in (('both', f'{yes} & {yes}'), ('hand_only', f'{yes} & {no}'), ('trace_only', f'{no} & {yes}'), ('neither', f'{no} & {no}')):
        A, B = out['cross']['L1-L3'][c], out['cross']['L4'][c]
        t.append(f"{lab} & {A['n']} & {share(A, 'haiku')} & {share(A, 'sonnet')} & {B['n']} & {share(B, 'haiku')} & {share(B, 'sonnet')} \\\\")
    write(f'tab_s3_cross{suf}.tex', t + ['\\bottomrule\\end{tabular*}'])

    t = ['\\begin{tabular*}{\\linewidth}{@{\\extracolsep{\\fill}}llrrrr@{}}\\toprule',
         T('Change', 'Thay đổi') + ' & ' + T('Model', 'Mô hình') + ' & $\\Delta$Acc & $a$ & $u$ & $g$ \\\\\\midrule']
    for x, y, lab in (('full', 'bm25', T('Trunc.\\ $\\to$ BM25', 'Cắt $\\to$ BM25')), ('full', 'dgc', T('Trunc.\\ $\\to$ DGC', 'Cắt $\\to$ DGC')),
                      ('bm25', 'dgc', 'BM25 $\\to$ DGC')):
        for j, m in enumerate(MODELS):
            d = out['dacc'][f'hand|{x}->{y}|{m}']
            t.append(f"{lab if j == 0 else ''} & {m.capitalize()} & {sgn(d['dacc'], vi)} & {sgn(d['a'], vi)} & {sgn(d['u'], vi)} & {sgn(d['g'], vi)} \\\\")
    write(f'tab_s3_dacc{suf}.tex', t + ['\\bottomrule\\end{tabular*}'])

    t = ['\\begin{tabular*}{\\linewidth}{@{\\extracolsep{\\fill}}lrrr@{}}\\toprule',
         T('Gold units in context', 'Tỷ lệ gold có trong ngữ cảnh') + ' & $n$ & Haiku & Sonnet \\\\\\midrule']
    for c, lab in (('0', '0\\%'), ('<50', T('above 0, below 50\\%', 'trên 0, dưới 50\\%')), ('50-<100', T('50\\% to below 100\\%', '50\\% đến dưới 100\\%')), ('100', '100\\%')):
        d = cov[c]
        t.append(f"{lab} & {d['n']} & {share(d, 'haiku')} & {share(d, 'sonnet')} \\\\")
    write(f'tab_s3_cover{suf}.tex', t + ['\\bottomrule\\end{tabular*}'])

print('written s3_sufficiency.json and tab_s3_{l4,cross,dacc,cover}{,_vi}.tex')
