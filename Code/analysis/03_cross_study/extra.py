import json,sys,random
sys.path.insert(0,'../repos/code-context-benchmark')
from ccbench.analysis.stats import wilson
def load(t): return [json.loads(l) for l in open(f's3_{t}.jsonl')]
M={'haiku':load('haiku'),'sonnet':load('sonnet')}; OT={'haiku':load('otrace_haiku'),'sonnet':load('otrace_sonnet')}
def vec(m,s,b): return {r['item_id']:r for r in M[m] if r['strategy']==s and r['budget']==b and r['repeat']==0}
rnd=random.Random(7); out={}
items=json.load(open('../../S3_repo_context_strategies/data/items.v1.jsonl')) if False else None
for m in M:
    orc=vec(m,'oracle',None); ot={r['item_id']:r for r in OT[m]}
    L45=[i for i in orc if orc[i]['level'] in('L4','L5')]
    out[f'{m}|L45_n']=len(L45)
    out[f'{m}|gold_err']=sum(1 for i in L45 if not orc[i]['scores']['correct'])
    out[f'{m}|trace_err']=sum(1 for i in L45 if not ot[i]['scores']['correct'])
    # H1b interaction: (dgc2k-full2k) - (dgc16k - fullunb)
    d2=vec(m,'dgc',2000); f2=vec(m,'full',2000); d16=vec(m,'dgc',16000); fu=vec(m,'full',None)
    ids=sorted(d2); z=[(int(d2[i]['scores']['correct'])-int(f2[i]['scores']['correct']))-(int(d16[i]['scores']['correct'])-int(fu[i]['scores']['correct'])) for i in ids]
    est=100*sum(z)/len(z); bs=sorted(100*sum(z[rnd.randrange(len(z))] for _ in z)/len(z) for _ in range(10000))
    out[f'{m}|H1b']=[est,bs[250],bs[9750]]
    # ablation without expansion: recall
    for s in ('dgc','dgc_no_expansion','dgc_no_ranking'):
        d=vec(m,s,4000); out[f'{m}|recall4k|{s}']=100*sum(r['scores']['context_recall'] for r in d.values())/64
    # distractor confusion BM25 vs DGC on lookalike items (all budgets)
    for s in ('bm25','dgc'):
        c=0;n=0
        for B in (2000,4000,8000,16000):
            for r in vec(m,s,B).values():
                if r['lookalike']: n+=1; c+=int(bool(r['scores'].get('distractor_match')))
        out[f'{m}|dc|{s}']=[c,n]
    # H3b McNemar on lookalike items per item any-budget? per (item,budget)
    b=c=0
    for B in (2000,4000,8000,16000):
        vb=vec(m,'bm25',B); vd=vec(m,'dgc',B)
        for i in vb:
            if vb[i]['lookalike']:
                x=bool(vb[i]['scores'].get('distractor_match')); y=bool(vd[i]['scores'].get('distractor_match'))
                b+= x and not y; c+= y and not x
    out[f'{m}|H3b']=[b,c]
    # no_dispatch effect on indirect items at 4K,8K
    for B in (4000,8000):
        a=vec(m,'dgc',B); n_=vec(m,'dgc_no_dispatch',B); ids=[i for i in a if a[i]['indirect']]
        out[f'{m}|nodisp_indirect|{B}']=[100*(sum(int(a[i]['scores']['correct']) for i in ids)-sum(int(n_[i]['scores']['correct']) for i in ids))/len(ids),len(ids)]
json.dump(out,open('extra.json','w'),indent=1); print(json.dumps(out,indent=0))
