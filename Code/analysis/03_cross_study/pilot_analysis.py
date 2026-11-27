import json,random,sys,re,statistics as st
from math import comb,sqrt
exec(open('cross_analysis.py').read().split('out={}')[0])   # helpers: wil, mc, boot, signflip, rnd
out={}
def load(f): return [json.loads(l) for l in open(f)]
rows=load('../../P_replication_ollama/results/qwen2.5-coder_7b_20261111_071717.jsonl')
rg=json.load(open('pilot/regen.json'))
N=50
def key(r): return 'C1@%s'%r['pos'] if r['cond']=='C1' else r['cond']
T={}
for r in rows: T[(r['i'],key(r))]=r
conds=['C0','C1@0.0','C1@0.5','C1@1.0','C2','C3']
V={c:[int(bool(T[(i,c)]['correct'])) for i in range(N)] for c in conds}
out['n']=N
out['acc']={c:[sum(V[c]),N,wil(sum(V[c]),N)] for c in conds}
def pair(a,b,idx=None):
    idx=idx if idx is not None else range(N)
    x=sum(1 for i in idx if V[a][i] and not V[b][i]); y=sum(1 for i in idx if V[b][i] and not V[a][i]); return [x,y,mc(x,y)]
out['pairs']={f'{a}|{b}':pair(a,b) for a,b in [('C1@0.0','C1@0.5'),('C1@1.0','C1@0.5'),('C1@0.0','C1@1.0'),('C2','C1@0.5'),('C3','C1@0.5'),('C0','C1@0.5'),('C0','C1@0.0'),('C0','C1@1.0'),('C3','C0'),('C2','C1@1.0'),('C0','C2')]}
s,m,e=V['C1@0.0'],V['C1@0.5'],V['C1@1.0']
Di=[(s[k]+e[k])/2-m[k] for k in range(N)]; Ei=[e[k]-s[k] for k in range(N)]
Pi=None
def prof(ids):
    n=len(ids); Dd=[Di[k] for k in ids]; Ed=[Ei[k] for k in ids]
    return {'D':[100*sum(Dd)/n,*[100*x for x in boot(Dd,lambda z:sum(z)/len(z))]],'E':[100*sum(Ed)/n,*[100*x for x in boot(Ed,lambda z:sum(z)/len(z))]],
            'D_p':signflip(Dd),'E_p':signflip(Ed),'Pi':100*(max(sum(s),sum(m),sum(e))-min(sum(s),sum(m),sum(e)))/N if n==N else None}
out['profile']=prof(list(range(N)))
# noise effect mean over C1 positions
nz=[V['C0'][k]-(s[k]+m[k]+e[k])/3 for k in range(N)]
out['noise']=[100*sum(nz)/N,*[100*x for x in boot(nz,lambda z:sum(z)/len(z))]]
# retention
ok=[k for k in range(N) if V['C0'][k]]
out['retention']={c:[sum(V[c][k] for k in ok),len(ok),wil(sum(V[c][k] for k in ok),len(ok))] for c in conds if c!='C0'}
# sensitivity: exclude item 39
idx=[k for k in range(N) if k!=39]
out['sens39']={'n':len(idx),'acc':{c:[sum(V[c][k] for k in idx),len(idx)] for c in conds},
  'pairs':{f'{a}|{b}':pair(a,b,idx) for a,b in [('C1@0.0','C1@0.5'),('C1@1.0','C1@0.5'),('C1@0.0','C1@1.0'),('C3','C1@0.5')]}}
out['sens39']['profile']=prof(idx)
# unparsed / cap
unp={c:sum(1 for i in range(N) if T[(i,c)]['pred']=='None') for c in conds}
cap={c:sum(1 for i in range(N) if (T[(i,c)]['output_tokens'] or 0)>=2048) for c in conds}
out['unparsed']=unp; out['cap']=cap
out['unparsed_total']=sum(unp.values()); out['cap_total']=sum(cap.values())
# unparsed that contain the expected literal in raw
resc=0
for r in rows:
    if r['pred']=='None' and repr(r['expected']) in r['raw']: resc+=1
out['unparsed_with_expected_in_raw']=resc
# accuracy among parsed
out['acc_parsed']={c:[sum(V[c][i] for i in range(N) if T[(i,c)]['pred']!='None'),sum(1 for i in range(N) if T[(i,c)]['pred']!='None')] for c in conds}
# composition by position
comp={}
for p in ('0.0','0.5','1.0'):
    nd=[rg['info'][i]['comp'][p]['ndist'] for i in range(N)]; ns=[rg['info'][i]['comp'][p]['nsim'] for i in range(N)]; nt=[rg['info'][i]['comp'][p]['ntok'] for i in range(N)]
    comp[p]={'ndist':st.mean(nd),'nsim':st.mean(ns),'ntok':st.mean(nt),'nsim_sd':st.pstdev(ns)}
out['composition']=comp
# do the decoy pools differ across positions within an item? (same item, different pools) -> mean |nsim diff|
dif=[abs(rg['info'][i]['comp']['0.0']['nsim']-rg['info'][i]['comp']['1.0']['nsim']) for i in range(N)]
out['nsim_absdiff_start_end']=st.mean(dif)
# correlation of correctness with nsim and ndist (pooled over positions)
xs=[];ys=[];zs=[]
for i in range(N):
    for p,c in (('0.0','C1@0.0'),('0.5','C1@0.5'),('1.0','C1@1.0')):
        xs.append(rg['info'][i]['comp'][p]['nsim']); zs.append(rg['info'][i]['comp'][p]['ndist']); ys.append(V[c][i])
def corr(a,b):
    ma,mb=st.mean(a),st.mean(b); return sum((x-ma)*(y-mb) for x,y in zip(a,b))/sqrt(sum((x-ma)**2 for x in a)*sum((y-mb)**2 for y in b))
out['corr_nsim_correct']=corr(xs,ys); out['corr_ndist_correct']=corr(zs,ys)
# generic-only vs similar-heavy: accuracy by nsim tercile pooled
srt=sorted(zip(xs,ys)); k=len(srt)//3
out['acc_by_nsim_tercile']=[sum(y for _,y in srt[a:b])/(b-a) for a,b in ((0,k),(k,2*k),(2*k,len(srt)))]
out['c3_exact']=sum(1 for i in range(N) for p in ('0.0','0.5','1.0') if rg['info'][i]['comp'][p]['c3exact'])
# tokens measured
for c in conds:
    pt=[T[(i,c)]['prompt_tokens'] for i in range(N)]
    out.setdefault('prompt_tokens',{})[c]=[st.mean(pt),min(pt),max(pt)]
ot=[r['output_tokens'] for r in rows]; out['output_tokens_mean']=st.mean(ot)
# S1 comparable (stage 2) and meta-analysis of D and E
S=[json.loads(l) for l in open('../02_S1_statistics/rescored/scalar.jsonl')]
R1={(r['item_id'],r['cond'],r['pos']):int(bool(r['correct'])) for r in S}
ids=sorted({r['item_id'] for r in S})
vv=lambda c,p:[R1[(i,c,p)] for i in ids]
s1s,s1m,s1e=vv('C1',0),vv('C1',0.5),vv('C1',1); n1=len(ids)
D1=[(s1s[k]+s1e[k])/2-s1m[k] for k in range(n1)]; E1=[s1e[k]-s1s[k] for k in range(n1)]
def se(vals): 
    n=len(vals); mu=sum(vals)/n; return 100*sqrt(sum((x-mu)**2 for x in vals)/(n-1)/n)
def meta(a,b):
    # a,b: lists of per-item values for two runs; fixed-effect inverse variance
    ea,eb=100*sum(a)/len(a),100*sum(b)/len(b); sa,sb=se(a),se(b)
    wa,wb=1/sa**2,1/sb**2; mu=(wa*ea+wb*eb)/(wa+wb); sm=sqrt(1/(wa+wb))
    Q=wa*(ea-mu)**2+wb*(eb-mu)**2
    from math import erf
    # chi2 1 df p
    import math
    pQ=math.erfc(math.sqrt(Q/2))
    I2=max(0,(Q-1)/Q)*100 if Q>0 else 0
    # bootstrap CI (independent resampling of each run, weights fixed)
    res=[]
    for _ in range(10000):
        ra=[a[rnd.randrange(len(a))] for _ in a]; rb=[b[rnd.randrange(len(b))] for _ in b]
        res.append((wa*100*sum(ra)/len(ra)+wb*100*sum(rb)/len(rb))/(wa+wb))
    res.sort()
    return {'S1':ea,'P':eb,'pooled':mu,'ci':[res[250],res[9750]],'se':sm,'Q':Q,'pQ':pQ,'I2':I2,'wS1':wa/(wa+wb)}
out['meta']={'E':meta(E1,Ei),'D':meta(D1,Di)}
# 7B pooled vs S2 pooled (from cross.json)
X=json.load(open('cross.json'))

# 7B pooled vs S2 pooled (normal approximation from per-item standard errors)
ns={}
code=open('cross_analysis.py').read().split('# unpaired cross-study')[0]
exec(code,ns)
Ev2=ns['per_item'](('DeepSeek','Qwen'),(4000,16000,32000),lambda a,b,c:c-a)
Dv2=ns['per_item'](('DeepSeek','Qwen'),(4000,16000,32000),lambda a,b,c:(a+c)/2-b)
import math
def zp(z): return math.erfc(abs(z)/math.sqrt(2))
for met,v2 in (('E',Ev2),('D',Dv2)):
    m_=out['meta'][met]; e2=100*sum(v2)/len(v2); s2=se(v2)
    d=m_['pooled']-e2; sd=math.sqrt(m_['se']**2+s2**2)
    m_['S2']=e2; m_['se_S2']=s2; m_['diff_7B_S2']=d; m_['diff_ci']=[d-1.96*sd,d+1.96*sd]; m_['diff_p']=zp(d/sd); m_['pooled_p']=zp(m_['pooled']/m_['se'])
json.dump(out,open('pilot.json','w'),indent=1,default=float)
print(json.dumps(out,indent=1,default=float)[:6000])
