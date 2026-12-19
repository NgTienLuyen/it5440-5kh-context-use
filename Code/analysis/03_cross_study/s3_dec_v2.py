"""S3 decomposition, revised after the instructor's review (07/12/2026).

Three changes to the original decomposition (gen_tables.py -> s3_dec.json):
  1. u and g are reported per question level L1-L5, because the items that a strategy happens to cover
     fully differ by strategy and lean towards easy single-file questions.
  2. u is also compared on the COMMON subset: items with sufficient evidence under BOTH BM25 and DGC
     at the same budget, so the two strategies are compared on the same questions.
  3. Availability a is recomputed with the trace-derived gold (all executed units must be in the
     context, as full code) next to the hand-written gold (context_recall = 1).

Fix after the second review (15/12/2026): 20 of the 64 items have no execution trace
(executed_units is empty: all 16 L5 items, whose answers come from an in-memory mutation, plus
3 L3 items and 1 L1 item). The first version required a non-empty trace, so these items were
always counted as insufficient and inflated g. Now:
  - 'trace'   (main): items without a trace fall back to the hand-written gold; n = 64.
  - 'trace_B' (sensitivity): items without a trace are left out; n = 44.
The previous outputs are kept as s3_dec_v2.before_L5fix.json / tab_s3d_v2.before_L5fix.tex.

Input : s3_haiku.jsonl, s3_sonnet.jsonl (from s3_rescore.py), ../../S3_repo_context_strategies/data/items.v1.jsonl
Output: s3_dec_v2.json, tab_s3d_v2.tex (decomposition by gold), tab_s3u_level.tex (u, g by level)
"""
import json, os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ITEMS = {}
for l in open(os.path.join(HERE, '..', '..', 'S3_repo_context_strategies', 'data', 'items.v1.jsonl'), encoding='utf8'):
    it = json.loads(l)
    ITEMS[it['id']] = it
M = {m: [json.loads(l) for l in open(os.path.join(HERE, f's3_{m}.jsonl'), encoding='utf8')] for m in ('haiku', 'sonnet')}
STRATS = ('bm25', 'dgc')
BUDGETS = (2000, 4000, 8000, 16000)
LEVELS = ('L1', 'L2', 'L3', 'L4', 'L5')


def cell(m, s, b):
    return {r['item_id']: r for r in M[m] if r['strategy'] == s and r['budget'] == b and r['repeat'] == 0}


def v_hand(r):
    return r['scores']['context_recall'] >= 1.0


def has_trace(i):
    return bool(ITEMS[i]['executed_units'])


def v_trace(r):
    """Trace-derived gold; items without a trace fall back to the hand-written gold."""
    if not has_trace(r['item_id']):
        return v_hand(r)
    full = set(r['context'].get('full_units') or [])
    return set(ITEMS[r['item_id']]['executed_units']) <= full


def pct(k, n):
    return None if n == 0 else 100.0 * k / n


def ug(d, ids_v, ids_n):
    cu = sum(int(d[i]['scores']['correct']) for i in ids_v)
    cg = sum(int(d[i]['scores']['correct']) for i in ids_n)
    return dict(n_v=len(ids_v), k_u=cu, u=pct(cu, len(ids_v)), n_n=len(ids_n), k_g=cg, g=pct(cg, len(ids_n)))


out = {'by_gold': {}, 'by_level': {}, 'common': {}, 'level_mix': {},
       'no_trace_items': sorted(i for i in ITEMS if not ITEMS[i]['executed_units'])}
for s in STRATS:
    for b in BUDGETS:
        dh = cell('haiku', s, b)  # contexts are deterministic: identical across models
        for gold, fn in (('hand', v_hand), ('trace', v_trace)):
            V = [i for i in dh if fn(dh[i])]
            N = [i for i in dh if i not in V]
            out['by_gold'][f'{s}|{b}|{gold}'] = {m: ug(cell(m, s, b), V, N) for m in M} | {'a': len(V)}
        # sensitivity B: trace gold on the items that have a trace only
        T = [i for i in dh if has_trace(i)]
        V = [i for i in T if v_trace(dh[i])]
        N = [i for i in T if i not in V]
        out['by_gold'][f'{s}|{b}|trace_B'] = {m: ug(cell(m, s, b), V, N) for m in M} | {'a': len(V), 'n': len(T)}
        V = [i for i in dh if v_hand(dh[i])]
        mix = defaultdict(int)
        for i in V:
            mix[ITEMS[i]['level']] += 1
        out['level_mix'][f'{s}|{b}'] = dict(mix)

# u, g by level, pooled over the four budgets (hand gold, as in the paper)
for s in STRATS:
    for m in M:
        for L in LEVELS:
            kv = nv = kg = ng = 0
            for b in BUDGETS:
                d = cell(m, s, b)
                for i, r in d.items():
                    if ITEMS[i]['level'] != L:
                        continue
                    if v_hand(r):
                        nv += 1; kv += int(r['scores']['correct'])
                    else:
                        ng += 1; kg += int(r['scores']['correct'])
            out['by_level'][f'{s}|{m}|{L}'] = dict(n_v=nv, k_u=kv, u=pct(kv, nv), n_n=ng, k_g=kg, g=pct(kg, ng))

# common subset: sufficient evidence under both BM25 and DGC at the same budget
for b in BUDGETS:
    hb, hd = cell('haiku', 'bm25', b), cell('haiku', 'dgc', b)
    C = [i for i in hb if v_hand(hb[i]) and i in hd and v_hand(hd[i])]
    rec = {'n': len(C), 'levels': {L: sum(ITEMS[i]['level'] == L for i in C) for L in LEVELS}}
    for m in M:
        for s in STRATS:
            d = cell(m, s, b)
            k = sum(int(d[i]['scores']['correct']) for i in C)
            rec[f'{m}|{s}'] = dict(k=k, u=pct(k, len(C)))
    out['common'][str(b)] = rec
# common subset restricted to multi-step questions (L3-L5), pooled over budgets
pool = {f'{m}|{s}': [0, 0] for m in M for s in STRATS}
for b in BUDGETS:
    hb, hd = cell('haiku', 'bm25', b), cell('haiku', 'dgc', b)
    C = [i for i in hb if v_hand(hb[i]) and i in hd and v_hand(hd[i]) and ITEMS[i]['level'] in ('L3', 'L4', 'L5')]
    for m in M:
        for s in STRATS:
            d = cell(m, s, b)
            pool[f'{m}|{s}'][0] += sum(int(d[i]['scores']['correct']) for i in C)
            pool[f'{m}|{s}'][1] += len(C)
out['common_L3_L5_pooled'] = {k: dict(k=v[0], n=v[1], u=pct(*v)) for k, v in pool.items()}

json.dump(out, open(os.path.join(HERE, 's3_dec_v2.json'), 'w', encoding='utf8'), indent=1)


def f0(x):
    return '--' if x is None else f'{x:.0f}'


# table: decomposition with hand vs trace gold
t = ['\\begin{tabular*}{\\linewidth}{@{\\extracolsep{\\fill}}llrrrrrrr@{}}\\toprule',
     ' & & \\multicolumn{3}{c}{Hand-written gold} & \\multicolumn{4}{c@{}}{Trace-derived gold} \\\\\\cmidrule(lr){3-5}\\cmidrule(l){6-9}',
     'Strategy & $B$ & $a$ & $u_H$ & $u_S$ & $a$ & $u_H$ & $u_S$ & $g_H$ \\\\\\midrule']
for s, lab in (('bm25', 'BM25'), ('dgc', 'DGC')):
    for j, b in enumerate(BUDGETS):
        h = out['by_gold'][f'{s}|{b}|hand']; tr = out['by_gold'][f'{s}|{b}|trace']
        t.append(f"{lab if j == 0 else ''} & {b // 1000}K & {h['a']}/64 & {f0(h['haiku']['u'])} & {f0(h['sonnet']['u'])} & "
                 f"{tr['a']}/64 & {f0(tr['haiku']['u'])} & {f0(tr['sonnet']['u'])} & {f0(tr['haiku']['g'])} \\\\")
    if s == 'bm25':
        t.append('\\midrule')
t.append('\\bottomrule\\end{tabular*}')
open(os.path.join(HERE, 'tab_s3d_v2.tex'), 'w', encoding='utf8').write('\n'.join(t) + '\n')

# table: u and g by level (pooled over budgets, hand gold)
t = ['\\begin{tabular*}{\\linewidth}{@{\\extracolsep{\\fill}}lrrrrrrrr@{}}\\toprule',
     ' & \\multicolumn{4}{c}{BM25} & \\multicolumn{4}{c@{}}{DGC} \\\\\\cmidrule(lr){2-5}\\cmidrule(l){6-9}',
     'Level & $n_V$ & $u_H$ & $u_S$ & $g_H$ & $n_V$ & $u_H$ & $u_S$ & $g_H$ \\\\\\midrule']
for L in LEVELS:
    row = [L]
    for s in STRATS:
        h = out['by_level'][f'{s}|haiku|{L}']; so = out['by_level'][f'{s}|sonnet|{L}']
        row += [str(h['n_v']), f0(h['u']), f0(so['u']), f0(h['g'])]
    t.append(' & '.join(row) + ' \\\\')
t.append('\\bottomrule\\end{tabular*}')
open(os.path.join(HERE, 'tab_s3u_level.tex'), 'w', encoding='utf8').write('\n'.join(t) + '\n')
print('written s3_dec_v2.json, tab_s3d_v2.tex, tab_s3u_level.tex')
