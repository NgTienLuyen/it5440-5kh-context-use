import sys,json,random,re
sys.path.insert(0,'pilot')
import pilot_mod as P
rows=[json.loads(l) for l in open('../../P_replication_ollama/results/qwen2.5-coder_7b_20261111_071717.jsonl')]
rng=random.Random(2)
n=50; positions=[0.0,0.5,1.0]
info=[]; mism=[]
for i in range(n):
    item=P.make_item(rng,3,2,2,False)
    ctxs={}
    for pos in positions:
        # capture pool composition by wrapping distractors
        comp=[]
        orig=P.distractors
        def wrap(r,count,frac_similar=0.5,orig=orig):
            out=orig(r,count,frac_similar); comp.extend(out); return out
        P.distractors=wrap
        ctx=P.build_contexts(item,rng,2000,pos)
        P.distractors=orig
        sim=sum(1 for d in comp if re.search(r'if \w+ > \d+',d))
        ctxs[pos]=dict(ctx=ctx,ndist=len(comp),nsim=sim,c3exact=item['c3_exact'],names=[re.match(r'def (\w+)',d).group(1) for d in comp])
    info.append(dict(i=i,target=item['target'],x=item['x'],y=item['y'],needed_names=item['needed_names'],ctxs=ctxs))
# check regeneration against logged rows
ok=0;bad=0
for r in rows:
    it=info[r['i']]
    if it['target']==r['target'] and it['x']==r['x'] and it['y']==r['expected']: ok+=1
    else: bad+=1
print('regen match',ok,'mismatch',bad,'rows',len(rows))
# true answers under Python semantics per context
def run(code,target,x):
    ns={}
    try:
        exec(code,ns); return ns[target](x)
    except Exception as e: return ('ERR',str(e))
res=[]
for it in info:
    for pos in positions:
        c=it['ctxs'][pos]['ctx']
        for cond,key in (('C1','C1'),('C2','C2'),('C3','C3'),('C0','C0')):
            if cond!='C1' and pos!=0.0: continue
            code=c[key]
            tv=run(code,it['target'],it['x'])
            res.append(dict(i=it['i'],cond=cond,pos=pos,true=tv,expected=it['y'],match=(tv==it['y'])))
bad=[r for r in res if not r['match']]
print('contexts whose Python-semantics answer != stored:',len(bad),bad)
json.dump(dict(info=[dict(i=it['i'],target=it['target'],x=it['x'],y=it['y'],comp={str(p):dict(ndist=it['ctxs'][p]['ndist'],nsim=it['ctxs'][p]['nsim'],c3exact=it['ctxs'][p]['c3exact'],ntok=len(it['ctxs'][p]['ctx']['C1'])//4,
  dupnames=len(it['ctxs'][p]['names'])-len(set(it['ctxs'][p]['names']))) for p in positions}) for it in info],ctxcheck=res),open('pilot/regen.json','w'))
