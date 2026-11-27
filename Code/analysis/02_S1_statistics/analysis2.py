import json,re,glob,random,collections
from math import comb,sqrt
import numpy as np
from scipy import stats
LOG='rescored/%s.jsonl'
DAT='../../S1_semtrace_dep/data/dev/%s.jsonl'
items={}
for f in ('d2_scalar','d2_night'):
    for l in open(DAT%f):
        x=json.loads(l); items[(f,x['item_id'])]=x
def load(n): return [json.loads(l) for l in open(LOG%n)]
sc=load('scalar'); ni=load('night')
def mcn(b,c):
    n=b+c
    if n==0: return 1.0
    k=min(b,c); return min(1.0,2*sum(comb(n,i) for i in range(k+1))/2**n)
def wil(k,n,z=1.96):
    p=k/n; d=1+z*z/n; c=(p+z*z/2/n)/d; h=z*sqrt(p*(1-p)/n+z*z/4/n/n)/d; return [100*(c-h),100*(c+h)]
R={}
# ---- scalar matrix
M=collections.defaultdict(dict)
for r in sc:
    key='C0' if r['cond']=='C0' else 'P%s'%r['pos']
    M[r['item_id']][key]=r
ids=sorted(M); n=len(ids); print('n',n)
cor={k:np.array([int(M[i][k]['correct']) for i in ids]) for k in ['C0','P0','P0.5','P1']}
# Cochran Q (3 positions)
X=np.vstack([cor['P0'],cor['P0.5'],cor['P1']]).T
k=3; T=X.sum(0); L=X.sum(1); N=X.sum()
Q=(k-1)*(k*np.sum(T**2)-N**2)/(k*N-np.sum(L**2)); p=1-stats.chi2.cdf(Q,k-1)
# permutation version: permute labels within item
rng=np.random.default_rng(7); cnt=0; B=20000
for _ in range(B):
    Xp=np.array([rng.permutation(row) for row in X]); Tp=Xp.sum(0)
    q=(k-1)*(k*np.sum(Tp**2)-N**2)/(k*N-np.sum(L**2))
    cnt+= q>=Q-1e-12
R['cochranQ']={'Q':float(Q),'df':2,'p_chi2':float(p),'p_perm':(cnt+1)/(B+1)}
# conditional retention
sol=cor['C0']==1; ns=int(sol.sum())
R['retention']={p_:{'k':int(cor[p_][sol].sum()),'n':ns,'wilson':wil(int(cor[p_][sol].sum()),ns)} for p_ in ['P0','P0.5','P1']}
R['retention_tests']={'P0_vs_PM':[int(((cor['P0']==1)&(cor['P0.5']==0))[sol].sum()),int(((cor['P0']==0)&(cor['P0.5']==1))[sol].sum())],
 'P1_vs_PM':[int(((cor['P1']==1)&(cor['P0.5']==0))[sol].sum()),int(((cor['P1']==0)&(cor['P0.5']==1))[sol].sum())]}
for key,(b,c) in R['retention_tests'].items(): R['retention_tests'][key]=[b,c,mcn(b,c)]
# among C0-wrong ("recovery")
uns=~sol
R['recovery']={p_:{'k':int(cor[p_][uns].sum()),'n':int(uns.sum())} for p_ in ['P0','P0.5','P1']}
# bootstrap CI for retention diff (P0-PM) among solvable
idx=np.where(sol)[0]; diffs=[]
for _ in range(10000):
    s=rng.choice(idx,len(idx)); diffs.append(100*(cor['P0'][s].mean()-cor['P0.5'][s].mean()))
R['retention_diff_P0_PM']={'est':100*(cor['P0'][sol].mean()-cor['P0.5'][sol].mean()),'ci':[float(np.percentile(diffs,2.5)),float(np.percentile(diffs,97.5))]}
# ---- mechanism (scalar)
def last_answer_split(raw):
    i=raw.rfind('ANSWER'); return (raw[:i] if i>=0 else raw)
def contains(raw,ans):
    a=str(ans); pat=(r'(?<![\d\-])'+re.escape(a)+r'(?!\d)') if not a.startswith('-') else (r'(?<!\d)'+re.escape(a)+r'(?!\d)')
    return re.search(pat,raw) is not None
mech=collections.defaultdict(collections.Counter)
dist_names=collections.defaultdict(list)
for r in sc:
    key='C0' if r['cond']=='C0' else 'P%s'%r['pos']
    it=items[('d2_scalar',r['item_id'])]; reason=last_answer_split(r['raw'])
    need=[x['name'] for x in it['necessary']]
    pool=[x['name'] for x in it['pool']]
    mentions_pool=any(nm in reason for nm in pool)
    mentions_need=sum(nm in reason for nm in need)
    dist_names[key].append(mentions_pool)
    if r['correct']: cat='đúng'
    elif contains(reason,it['answer']): cat='giá trị đúng có trong lập luận nhưng ANSWER sai'
    elif mentions_need<len(need): cat='bỏ sót hàm cần thiết trong lập luận'
    else: cat='gọi đủ hàm, tính hoặc ghép sai'
    mech[key][cat]+=1
R['mech']={k:dict(v) for k,v in mech.items()}
R['pool_mention']={k:[int(sum(v)),len(v)] for k,v in dist_names.items()}
# tokens
tok={}
for key in ['C0','P0','P0.5','P1']:
    rs=[M[i][key] for i in ids]
    tok[key]={'c_all':float(np.mean([r['completion_tokens'] for r in rs])),
      'c_ok':float(np.mean([r['completion_tokens'] for r in rs if r['correct']] or [0])),'c_bad':float(np.mean([r['completion_tokens'] for r in rs if not r['correct']] or [0]))}
R['tok']=tok
# ---- test-retest (night): C0 vs C3, exact list and per element
NI=collections.defaultdict(dict)
for r in ni:
    NI[r['item_id']][(r['cond'],r['pos'])]=r
nid=sorted(NI)
def pe(r,j):
    return None
a=np.array([int(NI[i][('C0',None)]['correct']) for i in nid]); b=np.array([int(NI[i][('C3',None)]['correct']) for i in nid])
po=(a==b).mean(); pe_=a.mean()*b.mean()+(1-a.mean())*(1-b.mean()); kappa=(po-pe_)/(1-pe_)
R['retest']={'n':len(nid),'agree':float(po),'flips':int((a!=b).sum()),'kappa':float(kappa),'ac_C0':int(a.sum()),'ac_C3':int(b.sum())}
# retention in night (list exact is low) -> use v2 element
def v2ok(r):
    p=r.get('parsed'); ans=r.get('answer')
    try:
        pl=json.loads(p) if isinstance(p,str) else p
    except Exception:
        try: pl=eval(p,{},{})
        except Exception: pl=None
    al=ans
    if isinstance(al,str):
        try: al=json.loads(al)
        except Exception: al=None
    if isinstance(pl,(list,tuple)) and isinstance(al,(list,tuple)) and len(pl)==len(al): return int(pl[-1]==al[-1])
    return 0
nv={k:np.array([v2ok(NI[i][k]) for i in nid]) for k in [('C0',None),('C1',0),('C1',0.5),('C1',1)]}
print({k:int(v.sum()) for k,v in nv.items()})
solN=nv[('C0',None)]==1
R['retention_night_v2']={str(k[1]):{'k':int(nv[k][solN].sum()),'n':int(solN.sum())} for k in nv if k[0]=='C1'}
# pooled over both runs
pk={}
for key,kk in [('P0',('C1',0)),('P0.5',('C1',0.5)),('P1',('C1',1))]:
    kpool=int(cor[key][sol].sum())+int(nv[kk][solN].sum()); npool=int(sol.sum())+int(solN.sum()); pk[key]={'k':kpool,'n':npool,'wilson':wil(kpool,npool)}
R['retention_pooled']=pk
# ---- MDE: paired exact McNemar, n=60, alpha=0.025 (Holm for 2), power 0.8, total discordance q
def power(n,b_p,c_p,alpha=0.025,sims=4000,rng=np.random.default_rng(1)):
    rej=0
    for _ in range(sims):
        u=rng.multinomial(n,[b_p,c_p,1-b_p-c_p]); b,c=u[0],u[1]
        rej+= mcn(int(b),int(c))<alpha
    return rej/sims
mde={}
for q in (0.15,0.25,0.35):
    for d in np.arange(0.05,q+0.001,0.025):
        if power(60,(q+d)/2,max(0.0,(q-d)/2))>=0.8: mde[q]=float(d); break
R['mde']=mde
print(json.dumps(R,indent=1,ensure_ascii=False))
json.dump(R,open('analysis2.json','w'),ensure_ascii=False,indent=1)
