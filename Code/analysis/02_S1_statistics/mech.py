import json,re,collections,random
import numpy as np
exec(open('analysis2.py').read().split("# ---- scalar matrix")[0])
def steps(it):
    ns={}
    for nd in it['necessary']:
        if nd['name']!=it['target']: exec(nd['src'],ns)
    tsrc=[nd['src'] for nd in it['necessary'] if nd['name']==it['target']]
    if not tsrc: raise RuntimeError('no target src in necessary: '+str([ (n['name'],n['kind']) for n in it['necessary']]))
    src=tsrc[0]; lines=src.rstrip('\n').split('\n'); last=lines[-1]
    m=re.match(r'\s*return (v\d+)$',last); assert m,last
    nv=int(m.group(1)[1:])+1
    lines[-1]='    return ['+', '.join(f'v{i}' for i in range(nv))+']'
    exec('\n'.join(lines),ns)
    arg=eval(it['call_args']) if isinstance(it['call_args'],str) else it['call_args']
    vs=ns[it['target']](arg)
    assert vs[-1]==int(it['answer']), (vs,it['answer'])
    return vs
def has(reason,v):
    a=str(v); pat=(r'(?<![\d\-])'+re.escape(a)+r'(?!\d)') if not a.startswith('-') else (r'(?<!\d)'+re.escape(a)+r'(?!\d)')
    return re.search(pat,reason) is not None
cnt=collections.defaultdict(collections.Counter)
for r in sc:
    key='C0' if r['cond']=='C0' else 'P%s'%r['pos']
    it=items[('d2_scalar',r['item_id'])]; vs=steps(it)
    i=r['raw'].rfind('ANSWER'); reason=r['raw'][:i] if i>=0 else r['raw']
    if r['correct']: cat='correct'
    else:
        cat='all'  # all intermediate values appear but final wrong
        for j,v in enumerate(vs[:-1]):
            if not has(reason,v): cat=f'v{j}'; break
        else:
            cat='final_wrong_all_steps_present'
        if cat=='final_wrong_all_steps_present' and not has(reason,vs[-1]): cat='v%d'%(len(vs)-1)
    cnt[key][cat]+=1
for k,v in cnt.items(): print(k,dict(v))
json.dump({k:dict(v) for k,v in cnt.items()},open('mech_steps.json','w'),indent=1)
