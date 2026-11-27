import json,sys
from math import comb
sys.path.insert(0,'../repos/code-context-benchmark')
from ccbench.analysis.stats import wilson as w01
X=json.load(open('cross.json')); S3=json.load(open('s3.json')); S1=json.load(open('../02_S1_statistics/stats_rescored.json')); EX=json.load(open('extra.json'))
def c(x,d=1): return f'{x:.{d}f}'.replace('.',',').replace('-','−')
def sg(x,d=1): return ('+' if x>0 else ('−' if x<0 else '±'))+c(abs(x),d)
def mcn(b,cc):
    n=b+cc; return 1.0 if n==0 else min(1.0,2*sum(comb(n,i) for i in range(min(b,cc)+1))/2**n)
def pv(p):
    if p<0.0001: return '$<10^{-4}$'
    if p<0.001: return c(p,4)
    if p<0.01: return c(p,4)
    return c(p,3)
def wl(k,n): lo,hi=w01(k,n); return f'[{c(100*lo,0)}; {c(100*hi,0)}]'
def W(path,txt): open(path,'w',encoding='utf-8').write(txt)
# ---- S1 table
s=S1['scalar']; n=60
rows=[('C0 (chỉ mã cần thiết)','C0',401),('C1, mã ở đầu ($p=0$)','C1@0',3662),('C1, mã ở giữa ($p=0{,}5$)','C1@0.5',3662),('C1, mã ở cuối ($p=1$)','C1@1',3662)]
t='\\begin{tabular}{@{}lrrrr@{}}\\toprule\nĐiều kiện & Đúng & Tỷ lệ (\\%) & KTC 95\\% & Token vào \\\\\\midrule\n'
for lab,k,tok in rows:
    cc=s['cells'][k]['correct']; t+=f"{lab} & {cc}/60 & {c(100*cc/60,1)} & [{c(s['cells'][k]['wilson'][0],0)}; {c(s['cells'][k]['wilson'][1],0)}] & {tok:,} \\\\\n".replace(',',' ') if False else f"{lab} & {cc}/60 & {c(100*cc/60,1)} & [{c(s['cells'][k]['wilson'][0],0)}; {c(s['cells'][k]['wilson'][1],0)}] & {tok} \\\\\n"
t+='\\bottomrule\\end{tabular}\n'; W('tab_s1.tex',t)
P=s['pairs']; H=s['holm']
t='\\begin{tabular}{@{}lrrrl@{}}\\toprule\nSo sánh ghép cặp & Chỉ vế trái & Chỉ vế phải & $p$ & Ghi chú \\\\\\midrule\n'
for lab,k,note in (('Đầu so với giữa','P0_vs_PM',f"Holm {c(H['P0_vs_PM'],3)}; ghi trước"),('Cuối so với giữa','P1_vs_PM',f"Holm {c(H['P1_vs_PM'],2)}; ghi trước"),('Đầu so với cuối','P0_vs_P1','thăm dò'),('C0 so với C1 đầu','C0_vs_P0','thăm dò'),('C0 so với C1 giữa','C0_vs_PM','thăm dò'),('C0 so với C1 cuối','C0_vs_P1','thăm dò')):
    d=P[k]; t+=f"{lab} & {d['a_only']} & {d['b_only']} & {pv(d['p'])} & {note} \\\\\n"
t+='\\bottomrule\\end{tabular}\n'; W('tab_s1c.tex',t)
# ---- S2 table
RA="../../S2_toolz_real_code/experiments/results/"
items={}
for l in open("../../S2_toolz_real_code/experiments/data/toolz_final_clean_items.jsonl",encoding='utf-8'):
    d=json.loads(l); items[d['id']]=d
files={('DeepSeek',0):"main_ds_0.jsonl",('DeepSeek',4000):"main_ds_4k.jsonl",('DeepSeek',16000):"main_ds_16k.jsonl",('DeepSeek',32000):"main_ds_32k.jsonl",('Qwen',0):"main_qw_0.jsonl",('Qwen',4000):"main_qw_4k.jsonl",('Qwen',16000):"main_qw_16k.jsonl",('Qwen',32000):"main_qw_32k.jsonl"}
D={}
for key,f in files.items():
    recs=[json.loads(l) for l in open(RA+f,encoding='utf-8')]
    if key==('Qwen',16000): recs+=[json.loads(l) for l in open(RA+"main_qw_16k_bf.jsonl",encoding='utf-8')]
    D[key]={(r['item'],r['layout']):int(bool(r['correct'])) for r in recs if r.get('correct') is not None}
ids=sorted({i for (i,l) in D[('DeepSeek',4000)]}); kof={i:items[i]['k_core'] for i in ids}
def lay(i,p): return p if kof[i]==1 else 'cluster_'+p
def xx(m,L,i,p): return D[(m,L)][(i,lay(i,p))]
t='\\begin{tabular}{@{}llrrrrrrr@{}}\\toprule\nMô hình & $L$ & Oracle & Đầu & Giữa & Cuối & $E$ & $p_{E}$ & $p_{\\text{đ-g}}$ \\\\\\midrule\n'
S2res={}
for mname,lab in (('DeepSeek','DeepSeek-V4-Flash'),('Qwen','Qwen3.6-27B')):
    oc=X['S2']['oracle'][mname]
    for j,L in enumerate((4000,16000,32000)):
        a={p:sum(xx(mname,L,i,p) for i in ids) for p in ('start','middle','end')}
        b_=sum(1 for i in ids if xx(mname,L,i,'end') and not xx(mname,L,i,'start')); c_=sum(1 for i in ids if xx(mname,L,i,'start') and not xx(mname,L,i,'end'))
        b2=sum(1 for i in ids if xx(mname,L,i,'start') and not xx(mname,L,i,'middle')); c2=sum(1 for i in ids if xx(mname,L,i,'middle') and not xx(mname,L,i,'start'))
        S2res[(mname,L)]=dict(a=a,pE=mcn(b_,c_),pSM=mcn(b2,c2))
        t+=f"{lab if j==0 else ''} & {L//1000}K & {c(100*oc[0]/oc[1],1) if j==0 else ''} & {c(100*a['start']/80,1)} & {c(100*a['middle']/80,1)} & {c(100*a['end']/80,1)} & {sg(100*(a['end']-a['start'])/80,1)} & {c(mcn(b_,c_),2)} & {c(mcn(b2,c2),2)} \\\\\n"
    t+='\\midrule\n' if mname=='DeepSeek' else ''
P2=X['S2']['pooled_all']
t+=f"\\midrule\nGộp 12 ô & & & & & & {sg(P2['E'][0],1)} & {c(P2['E_p'],3)} & \\\\\n"
t+='\\bottomrule\\end{tabular}\n'; W('tab_s2.tex',t)
# ---- S3 accuracy table (wide)
cl=S3['cells']
def acc(m,s,b): v=cl[f'{m}|{s}|{b}']; return v['acc']*100
t='\\begin{tabular}{@{}lrrrrrrrr@{}}\\toprule\n & \\multicolumn{4}{c}{Claude Haiku 5.5} & \\multicolumn{4}{c}{Claude Sonnet 5.5} \\\\\\cmidrule(lr){2-5}\\cmidrule(l){6-9}\nChiến lược & 2K & 4K & 8K & 16K & 2K & 4K & 8K & 16K \\\\\\midrule\n'
names=[('full','Cả repo, cắt đầu (E2)'),('fixed','Tệp cố định (E3)'),('bm25','BM25 (E4)'),('bm25_namegraph','BM25 + đồ thị tên (E4b)'),('dgc','DGC (E5)')]
for s_,lab in names:
    best={}
    for m in ('haiku','sonnet'):
        pass
    row=[]
    for m in ('haiku','sonnet'):
        for b in (2000,4000,8000,16000):
            row.append(acc(m,s_,b))
    t+=lab+' & '+' & '.join(c(v,1) for v in row)+' \\\\\n'
t+='\\midrule\n'
for s_,lab in (('none','E1 Không ngữ cảnh'),('oracle','E0 Oracle (đơn vị gold)'),('oracle_trace','E0$'+"'"+'$ Oracle theo vết'),('full','E2 Cả repo, không cắt (26K)')):
    b=None
    h=cl[f'haiku|{s_}|None']; so=cl[f'sonnet|{s_}|None']
    t+=f"{lab} & \\multicolumn{{4}}{{c}}{{{c(100*h['acc'],1)} {wl(h['c'],h['n'])}}} & \\multicolumn{{4}}{{c}}{{{c(100*so['acc'],1)} {wl(so['c'],so['n'])}}} \\\\\n"
t+='\\bottomrule\\end{tabular}\n'; W('tab_s3.tex',t)
# ---- S3 contrasts
C=S3['contrasts']
def cell_(k): d=C[k]; return f"{sg(d['diff'],1)} [{c(d['lo'],0)}; {c(d['hi'],0)}]"
t='\\begin{tabular}{@{}llrrrr@{}}\\toprule\n & & \\multicolumn{2}{c}{Haiku} & \\multicolumn{2}{c}{Sonnet} \\\\\\cmidrule(lr){3-4}\\cmidrule(l){5-6}\nSo sánh & $B$ & $\\Delta$ [KTC 95\\%] & $p$ & $\\Delta$ [KTC 95\\%] & $p$ \\\\\\midrule\n'
for nm,lab in (('bm25-trunc','BM25 $-$ cả repo cắt'),('dgc-trunc','DGC $-$ cả repo cắt'),('dgc-bm25','DGC $-$ BM25')):
    for j,B in enumerate((2000,4000,8000,16000)):
        h=C[f'haiku|{nm}|{B}']; so=C[f'sonnet|{nm}|{B}']
        t+=f"{lab if j==0 else ''} & {B//1000}K & {cell_(f'haiku|{nm}|{B}')} & {pv(h['p'])} & {cell_(f'sonnet|{nm}|{B}')} & {pv(so['p'])} \\\\\n"
    t+='\\midrule\n' if nm!='dgc-bm25' else ''
t+='\\bottomrule\\end{tabular}\n'; W('tab_s3c.tex',t)
# ablation
t='\\begin{tabular}{@{}lrrrr@{}}\\toprule\n & \\multicolumn{2}{c}{Haiku} & \\multicolumn{2}{c}{Sonnet} \\\\\\cmidrule(lr){2-3}\\cmidrule(l){4-5}\nBiến thể (so với DGC đầy đủ) & $\\Delta$ [KTC 95\\%] & $p$ & $\\Delta$ [KTC 95\\%] & $p$ \\\\\\midrule\n'
for ab,lab in (('dgc_no_ranking','Bỏ xếp hạng theo điểm'),('dgc_no_expansion','Bỏ mở rộng đồ thị'),('dgc_no_dispatch','Bỏ cạnh dispatch'),('dgc_no_reverse','Bỏ cạnh ngược'),('dgc_no_skeleton','Bỏ skeleton')):
    h=C[f'haiku|dgc-{ab}|4000']; so=C[f'sonnet|dgc-{ab}|4000']
    # contrast stored as dgc - ablation; show ablation - dgc
    def f(d): return f"{sg(-d['diff'],1)} [{c(-d['hi'],0)}; {c(-d['lo'],0)}]"
    t+=f"{lab} & {f(h)} & {pv(h['p'])} & {f(so)} & {pv(so['p'])} \\\\\n"
t+='\\bottomrule\\end{tabular}\n'; W('tab_s3a.tex',t)
# evidence sufficiency
E=S3['evidence']
t='\\begin{tabular}{@{}llrrrr@{}}\\toprule\nMô hình & Chiến lược & Đủ bằng chứng & Chính xác & Thiếu bằng chứng & Chính xác \\\\\\midrule\n'
for m,lab in (('haiku','Haiku'),('sonnet','Sonnet')):
    for s_,sl in (('bm25','BM25'),('dgc','DGC')):
        e=E[f'{m}|{s_}']; a,b=e['suf']; ci,di=e['ins']
        t+=f"{lab if s_=='bm25' else ''} & {sl} & {b} & {c(100*a/b,1)} & {di} & {c(100*ci/di,1)} \\\\\n"
t+='\\bottomrule\\end{tabular}\n'; W('tab_s3e.tex',t)
print('ok'); print({k:(v['a'],round(v['pE'],3),round(v['pSM'],3)) for k,v in S2res.items()})
# ---- S3 decomposition table
def load3(t): return [json.loads(l) for l in open(f's3_{t}.jsonl')]
M3={'haiku':load3('haiku'),'sonnet':load3('sonnet')}
def vec3(m,s,b): return {r['item_id']:r for r in M3[m] if r['strategy']==s and r['budget']==b and r['repeat']==0}
t='\\begin{tabular}{@{}llrrrrrrrr@{}}\\toprule\n & & & \\multicolumn{3}{c}{Haiku} & \\multicolumn{3}{c}{Sonnet} \\\\\\cmidrule(lr){4-6}\\cmidrule(l){7-9}\nChiến lược & $B$ & $a$ & $u$ & $g$ & Acc & $u$ & $g$ & Acc \\\\\\midrule\n'
dec={}
for s_,lab in (('bm25','BM25'),('dgc','DGC')):
    for j,B in enumerate((2000,4000,8000,16000)):
        row=[]
        dh=vec3('haiku',s_,B); ds=vec3('sonnet',s_,B)
        suf=[i for i in dh if dh[i]['scores']['context_recall']>=1.0]; ins=[i for i in dh if i not in suf]
        a=len(suf)
        def u_g(d):
            uu=sum(int(d[i]['scores']['correct']) for i in suf); gg=sum(int(d[i]['scores']['correct']) for i in ins)
            return (100*uu/len(suf) if suf else float('nan')),(100*gg/len(ins) if ins else float('nan')),100*sum(int(r['scores']['correct']) for r in d.values())/64
        uh,gh,ah=u_g(dh); us,gs,as_=u_g(ds)
        dec[f'{s_}|{B}']=dict(a=a,uh=uh,gh=gh,ah=ah,us=us,gs=gs,as_=as_)
        t+=f"{lab if j==0 else ''} & {B//1000}K & {a}/64 & {c(uh,0)} & {c(gh,0)} & {c(ah,0)} & {c(us,0)} & {c(gs,0)} & {c(as_,0)} \\\\\n"
    t+='\\midrule\n' if s_=='bm25' else ''
t+='\\bottomrule\\end{tabular}\n'; W('tab_s3d.tex',t); json.dump(dec,open('s3_dec.json','w'),indent=1)
# ---- S3 by level
BL=S3['by_level']
t='\\begin{tabular}{@{}llrrrrr@{}}\\toprule\nMô hình & Điều kiện & L1 & L2 & L3 & L4 & L5 \\\\\n & $n$ & 13 & 10 & 13 & 12 & 16 \\\\\\midrule\n'
for m,lab in (('haiku','Haiku'),('sonnet','Sonnet')):
    for j,(s_,b,sl) in enumerate((('full',4000,'Cả repo cắt, 4K'),('bm25',4000,'BM25, 4K'),('dgc',4000,'DGC, 4K'),('full',None,'Cả repo, 26K'))):
        vals=[BL[f'{m}|{s_}|{b}|L{i}'] for i in range(1,6)]
        t+=f"{lab if j==0 else ''} & {sl} & "+' & '.join(c(100*v[0]/v[1],0) for v in vals)+' \\\\\n'
    t+='\\midrule\n' if m=='haiku' else ''
t+='\\bottomrule\\end{tabular}\n'; W('tab_s3l.tex',t)
print(open('tab_s3d.tex').read())

# ---------------- P (pilot, independent 7B run)
PJ=json.load(open('pilot.json'))
def nf(x,d=1): return f'{x+(1e-9 if x>=0 else -1e-9):.{d}f}'.replace('.',',').replace('-','−')
def pf(p): return '$<10^{-4}$' if p<1e-4 else nf(p,4 if p<0.01 else 3)
lab=[('C0','C0'),('C1@0.0','C1 đầu'),('C1@0.5','C1 giữa'),('C1@1.0','C1 cuối'),('C2','C2 (khối ở cuối)'),('C3','C3 (bao đóng)')]
L=['\\begin{tabular}{@{}lrrrrrr@{}}\\toprule','Điều kiện & Đúng & \\% & KTC 95\\% & $R$ (\\%) & Token & Cắt \\\\\\midrule']
for k,l in lab:
    c,n,ci=PJ['acc'][k]
    r=PJ['retention'].get(k); rs='--' if r is None else f'{r[0]}/{r[1]} ({100*r[0]/r[1]:.0f})'.replace('.',',')
    L.append(f"{l} & {c}/{n} & {nf(100*c/n)} & [{ci[0]:.0f}; {ci[1]:.0f}] & {rs} & {PJ['prompt_tokens'][k][0]:.0f} & {PJ['cap'][k]} \\\\")
L.append('\\bottomrule\\end{tabular}')
open('tab_p.tex','w',encoding='utf8').write('\n'.join(L)+'\n')
pn={'C1@0.0|C1@0.5':'C1 đầu so với C1 giữa','C1@1.0|C1@0.5':'C1 cuối so với C1 giữa','C1@0.0|C1@1.0':'C1 đầu so với C1 cuối','C2|C1@0.5':'C2 so với C1 giữa','C3|C1@0.5':'C3 so với C1 giữa','C3|C0':'C3 so với C0','C0|C1@0.5':'C0 so với C1 giữa','C0|C2':'C0 so với C2'}
L=['\\begin{tabular}{@{}lrrr@{}}\\toprule','So sánh ghép cặp & Chỉ vế trái & Chỉ vế phải & $p$ \\\\\\midrule']
for k,l in pn.items():
    a,b,p=PJ['pairs'][k]; L.append(f'{l} & {a} & {b} & {pf(p)} \\\\')
L.append('\\bottomrule\\end{tabular}')
open('tab_pc.tex','w',encoding='utf8').write('\n'.join(L)+'\n')
# three-run replication table for E and D at 7B
mt=PJ['meta']; S1x=json.load(open('cross.json'))['S1']
def ci(v): return f'{nf(v[0])} [{nf(v[1])}; {nf(v[2])}]'
L=['\\begin{tabular}{@{}lrrr@{}}\\toprule','Lần chạy & $n$ & $E$ (cuối $-$ đầu) & $D$ (giữa thấp hơn hai đầu) \\\\\\midrule',
 f"S1, xác nhận (7B) & 60 & {ci(S1x['E'])} & {ci(S1x['D'])} \\\\",
 f"P (7B) & 50 & {ci(PJ['profile']['E'][:3])} & {ci(PJ['profile']['D'][:3])} \\\\",
 f"7B gộp (trọng số nghịch đảo phương sai) & 110 & {nf(mt['E']['pooled'])} [{nf(mt['E']['ci'][0])}; {nf(mt['E']['ci'][1])}] & {nf(mt['D']['pooled'])} [{nf(mt['D']['ci'][0])}; {nf(mt['D']['ci'][1])}] \\\\",
 f"\\quad tính đồng nhất $Q$ ($p$); $I^2$ & & {nf(mt['E']['Q'],2)} ({nf(mt['E']['pQ'],2)}); {mt['E']['I2']:.0f}\\% & {nf(mt['D']['Q'],2)} ({nf(mt['D']['pQ'],3)}); {mt['D']['I2']:.0f}\\% \\\\\\midrule",
 f"S2 gộp (DeepSeek, Qwen3.6-27B) & 80 & {ci(json.load(open('cross.json'))['S2']['pooled_all']['E'])} & {ci(json.load(open('cross.json'))['S2']['pooled_all']['D'])} \\\\",
 f"7B gộp $-$ S2 & & {nf(mt['E']['diff_7B_S2'])} [{nf(mt['E']['diff_ci'][0])}; {nf(mt['E']['diff_ci'][1])}] & {nf(mt['D']['diff_7B_S2'])} [{nf(mt['D']['diff_ci'][0])}; {nf(mt['D']['diff_ci'][1])}] \\\\",
 '\\bottomrule\\end{tabular}']
open('tab_rep.tex','w',encoding='utf8').write('\n'.join(L)+'\n')
print(open('tab_p.tex').read(),open('tab_pc.tex').read(),open('tab_rep.tex').read())
