import json,sys,os,collections
sys.path.insert(0,'../../S3_repo_context_strategies')
from ccbench.dataset.build import load
from ccbench.eval.scoring import score, SCORER_VERSION
items={i['id']:i for i in load()}
print('scorer',SCORER_VERSION,'items',len(items))
R='../../S3_repo_context_strategies/results/'
for d,tag in [('main_haiku-20261113-184053','haiku'),('main_sonnet-20261113-184443','sonnet'),('oracle_trace_haiku-20261113-202029','otrace_haiku'),('oracle_trace_sonnet-20261113-205901','otrace_sonnet'),('repeat_haiku-20261113-201949','repeat_haiku')]:
    out=open(f's3_{tag}.jsonl','w'); seen={}; n=0; dup=0
    for l in open(R+d+'/results.jsonl'):
        r=json.loads(l)
        if r.get('status')!='ok': continue
        r['scores']=score(items[r['item_id']],r['raw_response'],r['context'])
        k=(r['item_id'],r['strategy'],r['budget'],r['repeat'])
        if k in seen: dup+=1
        seen[k]=r
    for r in seen.values():
        r.pop('raw_response',None); out.write(json.dumps(r)+'\n'); n+=1
    print(tag,'records',n,'dups dropped',dup)
