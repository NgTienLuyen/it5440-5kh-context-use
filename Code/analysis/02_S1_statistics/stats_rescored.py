import json, random, sys
from math import comb, sqrt
B='rescored/'
def load(n): return [json.loads(l) for l in open(B+n+'.jsonl',encoding='utf-8')]
def mc(b,c):
    m=b+c
    if m==0: return 1.0
    k=min(b,c); return min(1.0,2*sum(comb(m,i) for i in range(k+1))/2**m)
def wil(k,n,z=1.96):
    p=k/n; c=(p+z*z/2/n)/(1+z*z/n); h=z*sqrt(p*(1-p)/n+z*z/4/n/n)/(1+z*z/n); return [100*(c-h),100*(c+h)]
def L(x):
    try:
        v=json.loads(x) if isinstance(x,str) else x
        return v if isinstance(v,list) else None
    except Exception: return None
out={}
# ---- meta
S=load('scalar'); N=load('night'); P=load('pilot'); C=load('calib')
r=S[0]; out['meta']={k:r.get(k) for k in ('model','model_version','backend','params','prompt_version','git','cfg_hash')}
out['meta']['ts_first']=min(x['ts'] for x in S); out['meta']['ts_last']=max(x['ts'] for x in S)
# ---- pilot
agg={}
for r in P:
    k=r['cond'] if r['cond']!='C1' else f"C1@{r['pos']}"
    a=agg.setdefault(k,[0,0,0,0.0,0]); a[0]+=1;a[1]+=bool(r['correct']);a[2]+=bool(r['truncated']);a[3]+=r['latency_s'];a[4]+=r['completion_tokens']
out['pilot']={k:{'n':a[0],'correct':a[1],'trunc':a[2],'lat':a[3]/a[0],'compl':a[4]/a[0]} for k,a in agg.items()}
# ---- calib
agg={}
for r in C:
    a=agg.setdefault(r['task_name'],[0,0,0.0]); a[0]+=1;a[1]+=bool(r['correct']);a[2]+=r['latency_s']
out['calib']={k:{'n':a[0],'correct':a[1],'lat':a[2]/a[0],'wilson':wil(a[1],a[0])} for k,a in agg.items()}
# ---- generic paired
def mk(recs):
    R={(r['item_id'],r['cond'],r['pos']):r for r in recs}; ids=sorted({r['item_id'] for r in recs}); return R,ids
def pair(f,ids,a,b):
    x=sum(1 for i in ids if f(i,*a) and not f(i,*b)); y=sum(1 for i in ids if (not f(i,*a)) and f(i,*b)); return {'a_only':x,'b_only':y,'p':mc(x,y)}
C0=('C0',None);C3=('C3',None);P0=('C1',0);PM=('C1',0.5);P1=('C1',1)
# ---- night (list answer)
R,ids=mk(N)
ex=lambda i,c,p: bool(R[(i,c,p)]['correct'])
def el(i,c,p,j):
    r=R[(i,c,p)];g=L(r['answer']);q=L(r['parsed']); return bool(q and len(q)==len(g) and q[j]==g[j])
n=len(ids)
out['night']={'n':n,'exact':{f'{c}@{p}':sum(ex(i,c,p) for i in ids) for c,p in [C0,C3,P0,PM,P1]},
 'elem':{f'{c}@{p}':[sum(el(i,c,p,j) for i in ids) for j in range(3)] for c,p in [C0,C3,P0,PM,P1]},
 'lat':{c:sum(r['latency_s'] for r in N if r['cond']==c)/sum(1 for r in N if r['cond']==c) for c in ('C0','C1','C3')},
 'exact_pairs':{'C0_vs_C3':pair(ex,ids,C0,C3),'C0_vs_P0':pair(ex,ids,C0,P0),'C0_vs_PM':pair(ex,ids,C0,PM),'C0_vs_P1':pair(ex,ids,C0,P1)},
 'last_pairs':{k:pair(lambda i,c,p: el(i,c,p,2),ids,*v) for k,v in {'C0_vs_C3':(C0,C3),'C0_vs_P0':(C0,P0),'C0_vs_PM':(C0,PM),'C0_vs_P1':(C0,P1),'P0_vs_PM':(P0,PM),'P0_vs_P1':(P0,P1),'PM_vs_P1':(PM,P1)}.items()},
 'v0_wrong_pm':None}
# v0 analysis
wrong=0;corr_in_text=0;names=0
items={json.loads(l)['item_id']:json.loads(l) for l in open('../../S1_semtrace_dep/logs/dev/night_qwen7b/qwen7b.jsonl',encoding='utf-8')} if False else {}
for r in N:
    if r['cond']=='C1' and r['pos']==0.5:
        g=L(r['answer']);q=L(r['parsed'])
        if q and len(q)==3 and q[0]!=g[0]:
            wrong+=1; corr_in_text+= str(g[0]) in r['raw']
out['night']['v0_wrong_pm']={'wrong':wrong,'correct_value_in_reasoning':corr_in_text}
# ---- scalar
R,ids=mk(S); n=len(ids)
ex=lambda i,c,p: bool(R[(i,c,p)]['correct'])
cells={'C0':C0,'C1@0':P0,'C1@0.5':PM,'C1@1':P1}
out['scalar']={'n':n,'parse_fail':sum(not r['parse_ok'] for r in S),'trunc':sum(bool(r['truncated']) for r in S),
 'cells':{k:{'correct':sum(ex(i,*v) for i in ids),'wilson':wil(sum(ex(i,*v) for i in ids),n)} for k,v in cells.items()},
 'lat':{k:sum(R[(i,*v)]['latency_s'] for i in ids)/n for k,v in cells.items()},
 'compl':{k:sum(R[(i,*v)]['completion_tokens'] for i in ids)/n for k,v in cells.items()},
 'prompt_tokens':{k:sum(R[(i,*v)]['prompt_tokens_real'] for i in ids)/n for k,v in cells.items()},
 'pairs':{k:pair(ex,ids,*v) for k,v in {'P0_vs_PM':(P0,PM),'P1_vs_PM':(P1,PM),'P0_vs_P1':(P0,P1),'C0_vs_P0':(C0,P0),'C0_vs_PM':(C0,PM),'C0_vs_P1':(C0,P1)}.items()}}
x0,xm,x1=[[1 if R[(i,)+p]['correct'] else 0 for i in ids] for p in (P0,PM,P1)]
A=[((a+c)/2-b) for a,b,c in zip(x0,xm,x1)]
random.seed(7); bs=sorted(sum(random.choice(A) for _ in A)/n*100 for _ in range(10000))
out['scalar']['A']={'est':sum(A)/n*100,'lo':bs[250],'hi':bs[9750]}
# max-min amplitude
accs=[sum(x)/n*100 for x in (x0,xm,x1)]; out['scalar']['amp']=max(accs)-min(accs)
s=[i for i in ids if ex(i,*C0)]; w=[i for i in ids if not ex(i,*C0)]
out['scalar']['cond_C0correct']={'n':len(s),'p0':sum(ex(i,*P0) for i in s),'pm':sum(ex(i,*PM) for i in s),'p1':sum(ex(i,*P1) for i in s)}
out['scalar']['cond_C0wrong']={'n':len(w),'p0':sum(ex(i,*P0) for i in w),'pm':sum(ex(i,*PM) for i in w),'p1':sum(ex(i,*P1) for i in w)}
# C1 pooled across positions
out['scalar']['C1_pooled']=sum(x0)+sum(xm)+sum(x1)
# bootstrap for D relative to rel change vs max
mx=max(accs); out['scalar']['rel_mid_vs_max']=(accs[1]-mx)/mx*100
# Holm
p1=out['scalar']['pairs']['P0_vs_PM']['p']; p2=out['scalar']['pairs']['P1_vs_PM']['p']
ps=sorted([(p1,'P0_vs_PM'),(p2,'P1_vs_PM')]); holm={ps[0][1]:min(1,ps[0][0]*2),ps[1][1]:min(1,max(ps[0][0]*2,ps[1][0]))}
out['scalar']['holm']=holm
# time
out['scalar']['total_hours']=sum(r['latency_s'] for r in S)/3600
json.dump(out,open('stats_rescored.json','w'),ensure_ascii=False,indent=1,default=float)
print(json.dumps(out['scalar'],ensure_ascii=False,indent=1,default=float)[:3000])
print(json.dumps(out['night'],ensure_ascii=False,indent=1,default=float)[:2500])
print(out['meta'])
print(json.dumps(out['pilot'])); print(json.dumps(out['calib']))
