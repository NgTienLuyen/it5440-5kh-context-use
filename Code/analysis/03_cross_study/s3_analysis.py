import json,sys,csv,collections,math
sys.path.insert(0,'../repos/code-context-benchmark')
from ccbench.analysis.stats import wilson, paired_bootstrap, holm
from math import comb
def mcnemar_exact(b,c):
    n=b+c
    return 1.0 if n==0 else min(1.0,2*sum(comb(n,i) for i in range(min(b,c)+1))/2**n)
import inspect
def load(tag): return [json.loads(l) for l in open(f's3_{tag}.jsonl')]
M={'haiku':load('haiku'),'sonnet':load('sonnet')}
OT={'haiku':load('otrace_haiku'),'sonnet':load('otrace_sonnet')}
def vec(recs,strategy,budget,pred=None):
    d={}
    for r in recs:
        if r['strategy']==strategy and r['budget']==budget and r['repeat']==0:
            d[r['item_id']]=r
    return d
def acc(d,pred=None):
    ids=[i for i in d if (pred is None or pred(d[i]))]
    c=sum(1 for i in ids if d[i]['scores']['correct']); return c,len(ids)
# verify with summary.csv
summ={}
for row in csv.DictReader(open('../../S3_repo_context_strategies/results/combined_v1-20261113/report/summary.csv')):
    b=None if row['budget']=='unbounded' else int(row['budget'])
    summ[(row['model'],row['strategy'],b)]=float(row['accuracy'])
bad=0;tot=0
lab={'haiku':'claude-haiku-5-5','sonnet':'claude-sonnet-5-5'}
cells={}
for m,recs in M.items():
    keys=sorted({(r['strategy'],r['budget']) for r in recs},key=lambda x:(x[0],x[1] or 0))
    for s,b in keys:
        d=vec(recs,s,b); c,n=acc(d); lo,hi=wilson(c,n)
        cells[(m,s,b)]=dict(c=c,n=n,acc=c/n,lo=lo,hi=hi,tok=sum(r['input_tokens'] for r in d.values())/n,cost=sum(r['cost_usd'] or 0 for r in d.values())/n)
        k=(lab[m],s,b)
        if k in summ:
            tot+=1
            if abs(summ[k]-round(c/n,3))>0.0006: bad+=1; print('MISMATCH',k,summ[k],c/n)
print('cells checked',tot,'mismatch',bad)
for m,recs in OT.items():
    d={r['item_id']:r for r in recs}; c,n=acc(d); lo,hi=wilson(c,n)
    cells[(m,'oracle_trace',None)]=dict(c=c,n=n,acc=c/n,lo=lo,hi=hi,tok=sum(r['input_tokens'] for r in d.values())/n,cost=sum(r['cost_usd'] or 0 for r in d.values())/n)
# paired contrasts
def contrast(m,a,b,pred=None,nb=10000,seed=7):
    da=vec(M[m],*a); db=vec(M[m],*b)
    ids=sorted(i for i in da if i in db and (pred is None or pred(da[i])))
    xa=[int(da[i]['scores']['correct']) for i in ids]; xb=[int(db[i]['scores']['correct']) for i in ids]
    b_=sum(1 for x,y in zip(xa,xb) if x and not y); c_=sum(1 for x,y in zip(xa,xb) if y and not x)
    p=mcnemar_exact(b_,c_)
    # paired bootstrap of difference in pp
    import random; rnd=random.Random(seed); n=len(ids); diffs=[]
    for _ in range(nb):
        s=0
        for _ in range(n):
            k=rnd.randrange(n); s+=xa[k]-xb[k]
        diffs.append(100*s/n)
    diffs.sort(); lo,hi=diffs[int(0.025*nb)],diffs[int(0.975*nb)]
    return dict(n=n,a=sum(xa),b=sum(xb),diff=100*(sum(xa)-sum(xb))/n,lo=lo,hi=hi,a_only=b_,b_only=c_,p=p)
out={'cells':{f'{m}|{s}|{b}':v for (m,s,b),v in cells.items()}}
C={}
fam=[]
for m in M:
    for B in (2000,4000,8000,16000):
        for nm,a,b in [('bm25-trunc',('bm25',B),('full',B)),('dgc-trunc',('dgc',B),('full',B)),('dgc-bm25',('dgc',B),('bm25',B)),('bm25ng-bm25',('bm25_namegraph',B),('bm25',B)),('bm25-fixed',('bm25',B),('fixed',B))]:
            C[f'{m}|{nm}|{B}']=contrast(m,a,b)
    for B in (4000,8000):
        for ab in ('dgc_no_ranking','dgc_no_expansion','dgc_no_dispatch','dgc_no_reverse','dgc_no_skeleton'):
            C[f'{m}|dgc-{ab}|{B}']=contrast(m,('dgc',B),(ab,B))
    C[f'{m}|full_unb-bm25|16000']=contrast(m,('full',None),('bm25',16000))
    C[f'{m}|full_unb-dgc|16000']=contrast(m,('full',None),('dgc',16000))
    C[f'{m}|oracle-none|None']=contrast(m,('oracle',None),('none',None))
    C[f'{m}|full_unb-oracle|None']=contrast(m,('full',None),('oracle',None))
    # H1a: DGC-BM25 at 2K on L3-L5
    C[f'{m}|H1a_dgc-bm25_L3L5|2000']=contrast(m,('dgc',2000),('bm25',2000),pred=lambda r:r['level'] in('L3','L4','L5'))
out['contrasts']=C
# Holm over the 16 selection-vs-truncation contrasts
keys=[k for k in C if ('bm25-trunc' in k or 'dgc-trunc' in k)]
adj=holm({k:C[k]['p'] for k in keys})
for k in keys: C[k]['holm']=adj[k]
# by level at 4K
lv={}
for m in M:
    for s,b in [('none',None),('oracle',None),('full',4000),('bm25',4000),('dgc',4000),('full',None),('bm25',16000),('dgc',16000)]:
        d=vec(M[m],s,b); 
        for L in ('L1','L2','L3','L4','L5'):
            c,n=acc(d,pred=lambda r:r['level']==L); lv[f'{m}|{s}|{b}|{L}']=(c,n)
out['by_level']=lv
# evidence sufficiency
ev={}
for m in M:
    for s in ('bm25','dgc'):
        suf=[0,0];ins=[0,0]; ecls=collections.Counter()
        for B in (2000,4000,8000,16000):
            for r in vec(M[m],s,B).values():
                cr=r['scores']['context_recall']; tgt=suf if cr>=1.0 else ins
                tgt[1]+=1; tgt[0]+=int(r['scores']['correct'])
                ecls[r['scores']['error_class']]+=1
        ev[f'{m}|{s}']=dict(suf=suf,ins=ins,ecls=dict(ecls))
out['evidence']=ev
# context recall vs budget
cr={}
for m in M:
    for s in ('bm25','dgc','full','fixed'):
        for B in (2000,4000,8000,16000):
            d=vec(M[m],s,B); cr[f'{m}|{s}|{B}']=sum(r['scores']['context_recall'] for r in d.values())/len(d)
out['context_recall']=cr
# repeats / flip
rep=load('repeat_haiku'); g=collections.defaultdict(dict)
for r in rep+[r for r in M['haiku'] if r['strategy'] in('bm25','dgc') and r['repeat']==0]:
    g[(r['item_id'],r['strategy'],r['budget'])][r['repeat']]=int(r['scores']['correct'])
flip=[len(set(v.values()))>1 for v in g.values() if len(v)>1]
out['flip']=dict(n=len(flip),flips=sum(flip),rate=sum(flip)/max(1,len(flip)),repeats=sorted({r['repeat'] for r in rep}))
# gold oracle error by level (L4-L5) for H2b
json.dump(out,open('s3.json','w'),indent=1,default=str)
for k in ['haiku|bm25-trunc|4000','sonnet|bm25-trunc|4000','haiku|dgc-bm25|4000','haiku|H1a_dgc-bm25_L3L5|2000','haiku|dgc-dgc_no_ranking|4000','haiku|full_unb-bm25|16000','haiku|dgc-dgc_no_expansion|4000','sonnet|dgc-dgc_no_expansion|4000']:
    print(k,{a:(round(b,3) if isinstance(b,float) else b) for a,b in C[k].items()})
print(out['evidence']); print(out['flip'])
