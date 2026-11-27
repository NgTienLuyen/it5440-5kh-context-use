import json,random,sys,collections
from math import comb,sqrt
sys.path.insert(0,'../repos/code-context-benchmark')
from ccbench.analysis.stats import wilson as wil01
def wil(k,n): lo,hi=wil01(k,n); return [100*lo,100*hi]
def mc(b,c):
    n=b+c; return 1.0 if n==0 else min(1.0,2*sum(comb(n,i) for i in range(min(b,c)+1))/2**n)
rnd=random.Random(7)
def boot(vals,fn,nb=10000):
    n=len(vals); res=[]
    for _ in range(nb):
        res.append(fn([vals[rnd.randrange(n)] for _ in range(n)]))
    res.sort(); return res[int(.025*nb)],res[int(.975*nb)]
def signflip(d,nperm=20000):
    obs=abs(sum(d)); n=len(d); cnt=0
    for _ in range(nperm):
        s=sum(x if rnd.random()<.5 else -x for x in d)
        if abs(s)>=obs-1e-12: cnt+=1
    return (cnt+1)/(nperm+1)
out={}
# ---------------- S1 (confirmatory scalar run, rescored)
S=[json.loads(l) for l in open('../02_S1_statistics/rescored/scalar.jsonl')]
R={(r['item_id'],r['cond'],r['pos']):int(bool(r['correct'])) for r in S}
ids=sorted({r['item_id'] for r in S})
def v(c,p): return [R[(i,c,p)] for i in ids]
c0,s,m,e=v('C0',None),v('C1',0),v('C1',0.5),v('C1',1)
n=len(ids)
Di=[ (s[k]+e[k])/2-m[k] for k in range(n)]; Ei=[e[k]-s[k] for k in range(n)]
out['S1']={'n':n,'acc':{'C0':sum(c0),'P0':sum(s),'PM':sum(m),'P1':sum(e)},
 'D':[100*sum(Di)/n,*[100*x for x in boot(Di,lambda z:sum(z)/len(z))]],
 'E':[100*sum(Ei)/n,*[100*x for x in boot(Ei,lambda z:sum(z)/len(z))]],
 'D_p_perm':signflip(Di),'E_p_perm':signflip(Ei)}
ok=[k for k in range(n) if c0[k]]
out['S1']['retention']={nm:[sum(x[k] for k in ok),len(ok)] for nm,x in (('start',s),('middle',m),('end',e))}
out['S1']['retention_ci']={nm:wil(*out['S1']['retention'][nm]) for nm in out['S1']['retention']}
out['S1']['tokens']=3662
# ---------------- S2
RA="../../S2_toolz_real_code/experiments/results/"
items={}
for l in open("../../S2_toolz_real_code/experiments/data/toolz_final_clean_items.jsonl",encoding='utf-8'):
    d=json.loads(l); items[d['id']]=d
files={('DeepSeek',0):"main_ds_0.jsonl",('DeepSeek',4000):"main_ds_4k.jsonl",('DeepSeek',16000):"main_ds_16k.jsonl",('DeepSeek',32000):"main_ds_32k.jsonl",('Qwen',0):"main_qw_0.jsonl",('Qwen',4000):"main_qw_4k.jsonl",('Qwen',16000):"main_qw_16k.jsonl",('Qwen',32000):"main_qw_32k.jsonl"}
D={}
for key,f in files.items():
    recs=[json.loads(l) for l in open(RA+f,encoding='utf-8')]
    if key==('Qwen',16000): recs+=[json.loads(l) for l in open(RA+"main_qw_16k_bf.jsonl",encoding='utf-8')]
    t={}
    for r in recs:
        if r.get('correct') is None: continue
        t[(r['item'],r['layout'])]=int(bool(r['correct']))
    D[key]=t
S2ids=sorted({i for (i,l) in D[('DeepSeek',4000)]})
kof={i:items[i]['k_core'] for i in S2ids}
def lay(i,pos): return pos if kof[i]==1 else 'cluster_'+pos
def x(model,L,i,pos): return D[(model,L)][(i,lay(i,pos))]
out['S2']={'n_items':len(S2ids),'oracle':{},'cells':{},'retention':{}}
for model in ('DeepSeek','Qwen'):
    orc={i:D[(model,0)][(i,'oracle')] for i in S2ids}
    out['S2']['oracle'][model]=[sum(orc.values()),len(orc)]
    for L in (4000,16000,32000):
        for pos in ('start','middle','end'):
            c=sum(x(model,L,i,pos) for i in S2ids)
            out['S2']['cells'][f'{model}|{L}|{pos}']=[c,len(S2ids)]
            okk=[i for i in S2ids if orc[i]]
            kk=sum(x(model,L,i,pos) for i in okk)
            out['S2']['retention'][f'{model}|{L}|{pos}']=[kk,len(okk),wil(kk,len(okk))]
# per-item pooled D, E
def per_item(models,lengths,fn):
    vals=[]
    for i in S2ids:
        z=[]
        for md in models:
            for L in lengths:
                z.append(fn(*(x(md,L,i,p) for p in ('start','middle','end'))))
        vals.append(sum(z)/len(z))
    return vals
for name,models in (('all',('DeepSeek','Qwen')),('DeepSeek',('DeepSeek',)),('Qwen',('Qwen',))):
    Dv=per_item(models,(4000,16000,32000),lambda a,b,c:(a+c)/2-b)
    Ev=per_item(models,(4000,16000,32000),lambda a,b,c:c-a)
    Mv=per_item(models,(4000,16000,32000),lambda a,b,c:b-a)
    n2=len(Dv)
    out['S2'][f'pooled_{name}']={'D':[100*sum(Dv)/n2,*[100*q for q in boot(Dv,lambda z:sum(z)/len(z))]],'D_p':signflip(Dv),
       'E':[100*sum(Ev)/n2,*[100*q for q in boot(Ev,lambda z:sum(z)/len(z))]],'E_p':signflip(Ev),
       'M':[100*sum(Mv)/n2,*[100*q for q in boot(Mv,lambda z:sum(z)/len(z))]],'M_p':signflip(Mv)}
    if name=='all': out['S2']['_Dvals']=Dv; out['S2']['_Evals']=Ev
# by length (pooled over models) to show length dependence
for L in (4000,16000,32000):
    Dv=per_item(('DeepSeek','Qwen'),(L,),lambda a,b,c:(a+c)/2-b); Ev=per_item(('DeepSeek','Qwen'),(L,),lambda a,b,c:c-a)
    out['S2'][f'L{L}']={'D':[100*sum(Dv)/80,*[100*q for q in boot(Dv,lambda z:sum(z)/len(z))]],'E':[100*sum(Ev)/80,*[100*q for q in boot(Ev,lambda z:sum(z)/len(z))]]}
# by k (pooled models and lengths)
for k in (1,3):
    sub=[i for i in S2ids if kof[i]==k]
    Dv=[];Ev=[]
    for i in sub:
        d=[];e_=[]
        for md in ('DeepSeek','Qwen'):
            for L in (4000,16000,32000):
                a,b,c=(x(md,L,i,p) for p in ('start','middle','end')); d.append((a+c)/2-b); e_.append(c-a)
        Dv.append(sum(d)/len(d)); Ev.append(sum(e_)/len(e_))
    out['S2'][f'k{k}']={'n':len(sub),'D':[100*sum(Dv)/len(sub),*[100*q for q in boot(Dv,lambda z:sum(z)/len(z))]],'E':[100*sum(Ev)/len(sub),*[100*q for q in boot(Ev,lambda z:sum(z)/len(z))]]}
# unpaired cross-study difference in D and E (S1 minus S2 pooled)
Dv1=Di; Ev1=Ei; Dv2=out['S2']['_Dvals']; Ev2=out['S2']['_Evals']
def diffboot(a,b,nb=10000):
    res=[]
    for _ in range(nb):
        ra=sum(a[rnd.randrange(len(a))] for _ in range(len(a)))/len(a); rb=sum(b[rnd.randrange(len(b))] for _ in range(len(b)))/len(b); res.append(100*(ra-rb))
    res.sort(); return [100*(sum(a)/len(a)-sum(b)/len(b)),res[int(.025*nb)],res[int(.975*nb)]]
out['cross']={'D_S1_minus_S2':diffboot(Dv1,Dv2),'E_S1_minus_S2':diffboot(Ev1,Ev2)}
del out['S2']['_Dvals'],out['S2']['_Evals']
# ---------------- S3 additions
S3=json.load(open('s3.json'))
def load3(tag): return [json.loads(l) for l in open(f's3_{tag}.jsonl')]
M3={'haiku':load3('haiku'),'sonnet':load3('sonnet')}; OT={'haiku':load3('otrace_haiku'),'sonnet':load3('otrace_sonnet')}
def vec(m,s,b): return {r['item_id']:r for r in M3[m] if r['strategy']==s and r['budget']==b and r['repeat']==0}
rec={}
for m in M3:
    ot={r['item_id']:int(r['scores']['correct']) for r in OT[m]}
    okk=[i for i in ot if ot[i]]
    orc=vec(m,'oracle',None); okk_g=[i for i in orc if orc[i]['scores']['correct']]
    for s in ('full','fixed','bm25','dgc'):
        for B in (2000,4000,8000,16000):
            d=vec(m,s,B); kk=sum(1 for i in okk if d[i]['scores']['correct'])
            rec[f'{m}|{s}|{B}']=[kk,len(okk),wil(kk,len(okk))]
    d=vec(m,'full',None); kk=sum(1 for i in okk if d[i]['scores']['correct']); rec[f'{m}|full|None']=[kk,len(okk),wil(kk,len(okk))]
    rec[f'{m}|ref_n']=len(okk); rec[f'{m}|gold_ref_n']=len(okk_g)
out['S3_retention']=rec
# recall contrasts DGC-BM25
rc={}
for m in M3:
    for B in (2000,4000,8000,16000):
        a=vec(m,'dgc',B); b=vec(m,'bm25',B); ids3=sorted(a)
        dv=[a[i]['scores']['context_recall']-b[i]['scores']['context_recall'] for i in ids3]
        rc[f'{m}|{B}']=[100*sum(dv)/len(dv),*[100*q for q in boot(dv,lambda z:sum(z)/len(z),5000)],sum(a[i]['scores']['context_recall'] for i in ids3)/64*100,sum(b[i]['scores']['context_recall'] for i in ids3)/64*100]
out['S3_recall_contrast']=rc
# scatter: cell-level accuracy vs recall
sc=[]
for m in M3:
    keys=sorted({(r['strategy'],r['budget']) for r in M3[m]},key=lambda z:(z[0],z[1] or 0))
    for s,b in keys:
        d=vec(m,s,b); sc.append(dict(model=m,strategy=s,budget=b,acc=sum(int(r['scores']['correct']) for r in d.values())/len(d),recall=sum(r['scores']['context_recall'] for r in d.values())/len(d)))
out['S3_scatter']=sc
import statistics
xs=[p['recall'] for p in sc]; ys=[p['acc'] for p in sc]
mx,my=statistics.mean(xs),statistics.mean(ys)
r=sum((a-mx)*(b-my) for a,b in zip(xs,ys))/sqrt(sum((a-mx)**2 for a in xs)*sum((b-my)**2 for b in ys))
out['S3_scatter_r']=r
json.dump(out,open('cross.json','w'),indent=1)
print(json.dumps({k:out[k] for k in ('S1','cross')},indent=0)[:1800]); 
for k in ('pooled_all','pooled_DeepSeek','pooled_Qwen','L4000','L16000','L32000','k1','k3'): print(k,{a:([round(z,2) for z in b] if isinstance(b,list) else round(b,3)) for a,b in out['S2'][k].items()})
print('retention S2',{k:(v[0],v[1]) for k,v in out['S2']['retention'].items()})
print('retention S3',{k:(v[0],v[1]) if isinstance(v,list) else v for k,v in rec.items()})
print('recall contrast',{k:[round(z,1) for z in v] for k,v in rc.items()}); print('r',r, len(sc))
