"""How often does an S3 response contain several JSON answer objects with different answers
(the model corrects itself), and how would accuracy change if the LAST object were scored
instead of the first?  Found by the round-2 scorer audit (R2-301, R2-782).

Uses the same records and de-duplication as s3_rescore.py (last record per item/strategy/budget/repeat,
status ok) and the same answer matcher.  Writes s3_selfcorrect.json.  Run from this folder.
"""
import json, sys, os, collections
sys.path.insert(0, '../../S3_repo_context_strategies')
from ccbench.dataset.build import load
from ccbench.eval.scoring import answer_matches
from ccbench.eval.parse import FENCE

items = {i['id']: i for i in load()}
R = '../../S3_repo_context_strategies/results/'
RUNS = [('main_haiku-20261113-184053', 'haiku'), ('main_sonnet-20261113-184443', 'sonnet'),
        ('oracle_trace_haiku-20261113-202029', 'otrace_haiku'), ('oracle_trace_sonnet-20261113-205901', 'otrace_sonnet'),
        ('repeat_haiku-20261113-201949', 'repeat_haiku')]


def all_objects(text):
    """Every top-level JSON object with an 'answer' key, in order of appearance."""
    out, i = [], 0
    dec = json.JSONDecoder()
    while True:
        i = text.find('{', i)
        if i == -1:
            return out
        try:
            obj, end = dec.raw_decode(text, i)
        except ValueError:
            i += 1
            continue
        if isinstance(obj, dict) and 'answer' in obj:
            out.append(obj)
        i = end


def ok(item, pred):
    try:
        return answer_matches(item['answer_type'], pred, item['answer'])[0]
    except Exception:
        return False


res = {}
for d, tag in RUNS:
    seen = {}
    for l in open(R + d + '/results.jsonl', encoding='utf8'):
        r = json.loads(l)
        if r.get('status') != 'ok':
            continue
        seen[(r['item_id'], r['strategy'], r['budget'], r['repeat'])] = r
    n = len(seen); multi = 0; differ = 0; flips = collections.Counter(); ex = []
    for k, r in seen.items():
        objs = all_objects(r['raw_response'] or '')
        if len(objs) < 2:
            continue
        multi += 1
        first, last = objs[0].get('answer'), objs[-1].get('answer')
        if json.dumps(first, sort_keys=True) == json.dumps(last, sort_keys=True):
            continue
        differ += 1
        it = items[r['item_id']]
        a, b = ok(it, first), ok(it, last)
        flips[f'{"T" if a else "F"}->{"T" if b else "F"}'] += 1
        ex.append(dict(item=r['item_id'], strategy=r['strategy'], budget=r['budget'], repeat=r['repeat'],
                       first=first, last=last, gold=it['answer'], first_correct=a, last_correct=b,
                       scored_correct=r['scores']['correct'] if r.get('scores') else None))
    res[tag] = dict(records=n, multi_object=multi, different_answers=differ, flips=dict(flips),
                    net_change_if_last=flips['F->T'] - flips['T->F'], examples=ex)
    print(f'{tag:14s} records={n:4d} multi={multi:3d} differ={differ:3d} flips={dict(flips)}')
json.dump(res, open('s3_selfcorrect.json', 'w', encoding='utf8'), indent=1, ensure_ascii=False, default=str)


# ---- S3-H2a (Sonnet) re-run: score first object (as reported) vs last object -------------------
from ccbench.analysis.aggregate import _unpaired_boot
prereg = json.load(open('../../S3_repo_context_strategies/configs/prereg.json', encoding='utf8'))
fixed = {(e['item'], e['strategy'], e['budget'], e['repeat']) for e in res['sonnet']['examples'] if e['last_correct']}
recs = [json.loads(l) for l in open('s3_sonnet.jsonl', encoding='utf8')]
h2a = {}
for mode in ('first_object', 'last_object'):
    def y(r):
        if mode == 'last_object' and (r['item_id'], r['strategy'], r['budget'], r['repeat']) in fixed:
            return 1.0
        return 1.0 if r['scores']['correct'] else 0.0
    g = {s: [y(r) for r in recs if r['strategy'] == s and r['budget'] is not None and r['scores']['context_recall'] >= 1.0]
         for s in ('dgc', 'bm25')}
    d, lo, hi = _unpaired_boot(g['dgc'], g['bm25'], alpha=0.10)
    m = prereg['h2a_margin']
    h2a[mode] = dict(n_dgc=len(g['dgc']), n_bm25=len(g['bm25']), acc_dgc=sum(g['dgc']) / len(g['dgc']),
                     acc_bm25=sum(g['bm25']) / len(g['bm25']), diff=d, ci90=[lo, hi], margin=m,
                     equivalent=bool(lo > -m and hi < m))
    print('H2a sonnet', mode, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in h2a[mode].items()})
res['H2a_sonnet'] = h2a
json.dump(res, open('s3_selfcorrect.json', 'w', encoding='utf8'), indent=1, ensure_ascii=False, default=str)
