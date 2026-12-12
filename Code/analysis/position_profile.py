"""Position profile (E, D, R) of one model from one or more result files.

    python analysis/position_profile.py results1.jsonl [results2.jsonl ...]

Input: JSONL as written by S5_fixed_filler_local/pilot/pilot.py or P_replication_ollama/pilot.py,
one record per (item, condition) with fields i, cond (C0, C1, C2, C3), pos (0.0, 0.5, 1.0 for C1)
and correct. Several files are pooled (item keys are prefixed with the file name).

Typical use: run pilot.py on your own Ollama model with about 50 items, e.g.
    python S5_fixed_filler_local/pilot/pilot.py --model <name> --n 50 --tokens 4000 --cot \
        --k 5 --depth 2 --max-out 2048 --conds C0,C1 --seed 3
(50 items x 4 conditions = 200 calls; add C2,C3 for 300), then pass the result file here.

Reports accuracy per condition, E = end - start, D = (start + end)/2 - mid in percentage points
with paired bootstrap 95% CI over items, R (accuracy at each position among items solved under C0),
and exact McNemar tests for start-mid, end-mid, start-end. Standard library only.
"""
import json
import math
import os
import random
import sys
from collections import defaultdict

POS = {0.0: 'start', 0.5: 'mid', 1.0: 'end'}


def load(paths):
    items = defaultdict(dict)
    for p in paths:
        tag = os.path.basename(p)
        with open(p, encoding='utf-8') as f:
            for line in f:
                if not line.strip():
                    continue
                r = json.loads(line)
                k = r['cond'] if r['cond'] != 'C1' else POS[round(float(r['pos']), 1)]
                items[(tag, r['i'])][k] = 1 if r['correct'] in (True, 'True', 'true', 1) else 0
    return items


def mcnemar(b, c):
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def ci(vals, B=10000, seed=7):
    rnd, n, m = random.Random(seed), len(vals), []
    for _ in range(B):
        m.append(sum(vals[rnd.randrange(n)] for _ in range(n)) / n)
    m.sort()
    return m[int(0.025 * B)], m[int(0.975 * B) - 1]


def main(paths):
    items = load(paths)
    full = [i for i, v in items.items() if all(k in v for k in ('start', 'mid', 'end'))]
    if not full:
        sys.exit('no item has all three positions (start, mid, end)')
    n = len(full)
    print(f'items with all three positions: {n}')
    for k in ('C0', 'start', 'mid', 'end', 'C2', 'C3'):
        have = [i for i in full if k in items[i]]
        if have:
            print(f'  {k:<6} {100 * sum(items[i][k] for i in have) / len(have):5.1f}%  ({sum(items[i][k] for i in have)}/{len(have)})')
    e = [100 * (items[i]['end'] - items[i]['start']) for i in full]
    d = [100 * ((items[i]['start'] + items[i]['end']) / 2 - items[i]['mid']) for i in full]
    for name, v in (('E = end - start', e), ('D = (start+end)/2 - mid', d)):
        lo, hi = ci(v)
        print(f'{name:<24} {sum(v) / n:+6.1f} pp  [95% CI {lo:+.1f}; {hi:+.1f}]')
    c0 = [i for i in full if items[i].get('C0') == 1]
    if c0:
        print('R (among C0-correct, n=%d): ' % len(c0) + ', '.join(
            f'{k} {100 * sum(items[i][k] for i in c0) / len(c0):.1f}%' for k in ('start', 'mid', 'end')))
    for a, b in (('start', 'mid'), ('end', 'mid'), ('start', 'end')):
        x = sum(items[i][a] and not items[i][b] for i in full)
        y = sum(items[i][b] and not items[i][a] for i in full)
        print(f'McNemar {a}-{b}: {x}:{y}, exact p = {mcnemar(x, y):.4f}')


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
