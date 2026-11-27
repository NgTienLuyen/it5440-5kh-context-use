import json,math
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
X=json.load(open('cross.json')); S3=json.load(open('s3.json')); S1=json.load(open('../02_S1_statistics/stats_rescored.json')); PJ=json.load(open('pilot.json'))
B,O,G,GR,INK,SUB='#2a78d6','#eb6834','#1baf7a','#8a8a85','#0b0b0b','#52514e'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':7.5,'axes.edgecolor':'#c9c8c3','axes.labelcolor':SUB,'xtick.color':SUB,'ytick.color':SUB,
 'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':0.7,'legend.frameon':False,'legend.fontsize':7,'axes.titlesize':8,'axes.titleweight':'bold','axes.titlecolor':INK,'pdf.fonttype':42})
def wil(k,n,z=1.96):
    p=k/n; c=(p+z*z/2/n)/(1+z*z/n); h=z*math.sqrt(p*(1-p)/n+z*z/4/n/n)/(1+z*z/n); return 100*(c-h),100*(c+h)
def grid(ax): ax.yaxis.grid(True,color='#e6e5e1',lw=0.6,zorder=0); ax.set_axisbelow(True); ax.tick_params(length=0)
def err(ax,x,v,lo,hi,c,w=0.5,lab=True,fs=7):
    ax.bar(x,v,w,color=c,zorder=2); ax.errorbar(x,v,yerr=[[v-lo],[hi-v]],color=INK,lw=0.8,capsize=2,zorder=3)
    if lab: ax.text(x,hi+1.5,f'{v:.0f}',ha='center',va='bottom',fontsize=fs,color=INK)
# ---------- Fig S1
fig,(a,b)=plt.subplots(1,2,figsize=(7.2,2.5),dpi=300,gridspec_kw={'width_ratios':[1.15,1]})
s=S1['scalar']; n=60
keys=['C0','C1@0','C1@0.5','C1@1']; labs=['C0\n(chỉ mã\ncần thiết)','C1\nđầu','C1\ngiữa','C1\ncuối']
for i,k in enumerate(keys):
    v=100*s['cells'][k]['correct']/n; lo,hi=s['cells'][k]['wilson']; err(a,i,v,lo,hi,GR if i==0 else B)
a.set_xticks(range(4)); a.set_xticklabels(labs); a.set_ylim(0,72); a.set_ylabel('Độ chính xác (%)'); grid(a); a.set_title('(a) Độ chính xác theo điều kiện (n = 60)',loc='left')
r=X['S1']['retention']; rc=X['S1']['retention_ci']
for i,(k,l) in enumerate([('start','đầu'),('middle','giữa'),('end','cuối')]):
    v=100*r[k][0]/r[k][1]; err(b,i,v,*rc[k],B)
b.set_xticks(range(3)); b.set_xticklabels(['C1 đầu','C1 giữa','C1 cuối']); b.set_ylim(0,72); b.set_ylabel('Tỷ lệ giữ lại R (%)'); grid(b); b.set_title('(b) R(p) = P(C1 đúng | C0 đúng), 29 mục',loc='left')
plt.tight_layout(w_pad=2); plt.savefig('figures/f_s1.pdf'); plt.close()
# ---------- Fig S2
cells=X['S2']['cells']; orc=X['S2']['oracle']
fig,axs=plt.subplots(1,3,figsize=(7.2,2.5),dpi=300,gridspec_kw={'width_ratios':[1,1,0.95]})
cols={'start':B,'middle':O,'end':G}; mk={'start':'o','middle':'s','end':'^'}; nm={'start':'đầu','middle':'giữa','end':'cuối'}
for ax,model,title in ((axs[0],'DeepSeek','(a) DeepSeek-V4-Flash'),(axs[1],'Qwen','(b) Qwen3.6-27B')):
    for pos in ('start','middle','end'):
        ys=[100*cells[f'{model}|{L}|{pos}'][0]/cells[f'{model}|{L}|{pos}'][1] for L in (4000,16000,32000)]
        ci=[wil(cells[f'{model}|{L}|{pos}'][0],cells[f'{model}|{L}|{pos}'][1]) for L in (4000,16000,32000)]
        xs=[0+{'start':-0.12,'middle':0,'end':0.12}[pos],1+{'start':-0.12,'middle':0,'end':0.12}[pos],2+{'start':-0.12,'middle':0,'end':0.12}[pos]]
        ax.errorbar(xs,ys,yerr=[[y-c[0] for y,c in zip(ys,ci)],[c[1]-y for y,c in zip(ys,ci)]],color=cols[pos],marker=mk[pos],ms=4,lw=1,capsize=1.5,elinewidth=0.6,label=nm[pos])
    o=100*orc[model][0]/orc[model][1]; ax.axhline(o,color=GR,ls='--',lw=0.8); ax.text(2.45,o+0.8,f'oracle {o:.0f}',ha='right',va='bottom',fontsize=6.5,color=SUB)
    ax.set_xticks(range(3)); ax.set_xticklabels(['4K','16K','32K']); ax.set_ylim(55,100); ax.set_xlim(-0.4,2.5); ax.set_xlabel('Độ dài ngữ cảnh (token)'); grid(ax); ax.set_title(title,loc='left')
axs[0].set_ylabel('Độ chính xác (%)'); axs[0].legend(loc='lower left',ncol=3,handletextpad=0.2,columnspacing=0.8)
ax=axs[2]; P=X['S2']
rows=[('Gộp','pooled_all'),('DeepSeek','pooled_DeepSeek'),('Qwen3.6','pooled_Qwen')]
for i,(lab,key) in enumerate(rows):
    for j,(met,c,off) in enumerate((('D',O,0.15),('E',G,-0.15))):
        v,lo,hi=P[key][met]; y=2-i+off
        ax.errorbar([v],[y],xerr=[[v-lo],[hi-v]],fmt='o' if met=='D' else '^',color=c,ms=4,lw=1,capsize=1.5)
ax.axvline(0,color=GR,lw=0.8); ax.set_yticks([2,1,0]); ax.set_yticklabels([r[0] for r in rows]); ax.set_xlabel('điểm phần trăm (KTC 95%)'); ax.set_xlim(-8,17); ax.xaxis.grid(True,color='#e6e5e1',lw=0.6); ax.set_axisbelow(True); ax.tick_params(length=0)
ax.legend(handles=[Line2D([],[],marker='o',color=O,lw=0,ms=4,label='D (giữa thấp hơn hai đầu)'),Line2D([],[],marker='^',color=G,lw=0,ms=4,label='E (cuối − đầu)')],loc='upper center',bbox_to_anchor=(0.45,-0.28),fontsize=6.3,handletextpad=0.2,ncol=1)
ax.set_title('(c) Chỉ số vị trí (12 ô)',loc='left')
plt.tight_layout(w_pad=1.2); plt.savefig('figures/f_s2.pdf'); plt.close()
# ---------- Fig S3 curves
cl=S3['cells']
def cell(m,s,b): return cl[f'{m}|{s}|{b}']
fig,axs=plt.subplots(1,2,figsize=(7.2,2.7),dpi=300,sharey=True)
strat=[('full','Cả repo, cắt (E2)',GR,'o','-'),('fixed','Tệp cố định (E3)',GR,'x',':'),('bm25','BM25 (E4)',B,'s','-'),('dgc','DGC (E5)',O,'^','-')]
bud=[2000,4000,8000,16000]
for ax,m,t in ((axs[0],'haiku','(a) Claude Haiku 5.5'),(axs[1],'sonnet','(b) Claude Sonnet 5.5')):
    for s,l,c,mkr,ls in strat:
        ys=[100*cell(m,s,b)['acc'] for b in bud]; lo=[100*cell(m,s,b)['lo'] for b in bud]; hi=[100*cell(m,s,b)['hi'] for b in bud]
        ax.plot(range(4),ys,color=c,marker=mkr,ms=3.5,lw=1.1,ls=ls,label=l)
        if s in ('bm25','dgc','full'): ax.fill_between(range(4),lo,hi,color=c,alpha=0.10,lw=0)
    for key,l,ls in (('oracle_trace','Oracle theo vết','-.'),('none','Không ngữ cảnh',':')):
        v=100*cl[f'{m}|{key}|None']['acc']; ax.axhline(v,color=SUB,lw=0.7,ls=ls); (ax.text(-0.15,v+1.5,l+f' {v:.0f}',ha='left',fontsize=6.3,color=SUB) if key=='oracle_trace' else ax.text(3.5,v-6.5,l+f' {v:.0f}',ha='right',fontsize=6.3,color=SUB))
    v=100*cl[f'{m}|full|None']['acc']; ax.plot([3.45],[v],marker='D',color=INK,ms=4,clip_on=False); ax.text(3.35,v-8,f'cả repo 26K: {v:.0f}',ha='right',fontsize=6.3,color=INK)
    ax.set_xticks(range(4)); ax.set_xticklabels(['2K','4K','8K','16K']); ax.set_xlim(-0.2,3.55); ax.set_ylim(0,105); ax.set_xlabel('Ngân sách token'); grid(ax); ax.set_title(t,loc='left')
axs[0].set_ylabel('Độ chính xác (%), n = 64')
h=[Line2D([],[],color=c,marker=mkr,ms=3.5,lw=1.1,ls=ls,label=l) for s_,l,c,mkr,ls in strat]
fig.legend(handles=h,loc='lower center',ncol=4,fontsize=6.8,bbox_to_anchor=(0.5,-0.01))
plt.tight_layout(rect=(0,0.07,1,1),w_pad=1); plt.savefig('figures/f_s3_budget.pdf'); plt.close()
# ---------- Fig S3 mechanism: ablation + coverage + scatter
fig,axs=plt.subplots(1,3,figsize=(7.2,2.6),dpi=300,gridspec_kw={'width_ratios':[1.25,1,1]})
ax=axs[0]; ab=[('dgc','DGC đầy đủ'),('dgc_no_ranking','bỏ xếp hạng'),('dgc_no_expansion','bỏ mở rộng'),('dgc_no_dispatch','bỏ dispatch'),('dgc_no_reverse','bỏ cạnh ngược'),('dgc_no_skeleton','bỏ skeleton')]
w=0.38
for j,(m,c,l) in enumerate((('haiku',B,'Haiku'),('sonnet',O,'Sonnet'))):
    ys=[100*cell(m,s,4000)['acc'] for s,_ in ab]; lo=[100*cell(m,s,4000)['lo'] for s,_ in ab]; hi=[100*cell(m,s,4000)['hi'] for s,_ in ab]
    xs=[i+(j-0.5)*w for i in range(len(ab))]
    ax.bar(xs,ys,w,color=c,zorder=2,label=l); ax.errorbar(xs,ys,yerr=[[y-a for y,a in zip(ys,lo)],[b-y for y,b in zip(ys,hi)]],fmt='none',ecolor=INK,lw=0.6,capsize=1.2,zorder=3)
ax.set_xticks(range(len(ab))); ax.set_xticklabels([l for _,l in ab],rotation=35,ha='right',fontsize=6.5); ax.set_ylim(0,100); ax.set_ylabel('Độ chính xác (%) ở 4K'); grid(ax); ax.legend(loc='upper right',ncol=2,fontsize=6.5); ax.set_title('(a) Ablation DGC',loc='left')
ax=axs[1]; rc=S3['context_recall']
for s,c,mkr,l in (('dgc',O,'^','DGC'),('bm25',B,'s','BM25'),('full',GR,'o','Cả repo, cắt'),('fixed',GR,'x','Tệp cố định')):
    ax.plot(range(4),[100*rc[f'haiku|{s}|{b}'] for b in bud],color=c,marker=mkr,ms=3.5,lw=1.1,ls='-' if s!='fixed' else ':',label=l)
ax.set_xticks(range(4)); ax.set_xticklabels(['2K','4K','8K','16K']); ax.set_ylim(0,100); ax.set_ylabel('Độ bao phủ bằng chứng (%)'); ax.set_xlabel('Ngân sách token'); grid(ax); ax.legend(loc='upper left',fontsize=6.3); ax.set_title('(b) Bao phủ bằng chứng',loc='left')
ax=axs[2]
for p in X['S3_scatter']:
    c=B if p['model']=='haiku' else O
    ax.scatter(100*p['recall'],100*p['acc'],s=9,color=c,alpha=0.8,lw=0,marker='o' if p['model']=='haiku' else '^')
ax.plot([0,100],[0,100],color=GR,lw=0.6,ls='--'); ax.set_xlim(0,100); ax.set_ylim(0,100); ax.set_xlabel('Độ bao phủ bằng chứng (%)'); ax.set_ylabel('Độ chính xác (%)'); grid(ax)
ax.text(4,92,f"r = {X['S3_scatter_r']:.2f}  (66 ô)",fontsize=7,color=INK); ax.set_title('(c) Mỗi chấm là một ô',loc='left')
ax.legend(handles=[Line2D([],[],marker='o',color=B,lw=0,ms=3.5,label='Haiku'),Line2D([],[],marker='^',color=O,lw=0,ms=3.5,label='Sonnet')],loc='lower right',fontsize=6.5)
plt.tight_layout(w_pad=1); plt.savefig('figures/f_s3_mech.pdf'); plt.close()
# ---------- Fig P (pilot, independent run at 7B) vs S1
fig,(a,b)=plt.subplots(1,2,figsize=(7.2,2.6),dpi=300,gridspec_kw={'width_ratios':[1.25,1]})
s=S1['scalar']['cells']
names=[('C0','C0','C0\n(chỉ mã\ncần thiết)'),('C1@0','C1@0.0','C1\nđầu'),('C1@0.5','C1@0.5','C1\ngiữa'),('C1@1','C1@1.0','C1\ncuối')]
for i,(k1,kp,lab) in enumerate(names):
    v=100*s[k1]['correct']/60; lo,hi=s[k1]['wilson']; err(a,i-0.2,v,lo,hi,B,w=0.36,fs=6.3)
    k,n_,ci=PJ['acc'][kp]; err(a,i+0.2,100*k/n_,ci[0],ci[1],O,w=0.36,fs=6.3)
for j,(kp,lab) in enumerate((('C2','C2\n(khối cần\nthiết ở cuối)'),('C3','C3\n(bao đóng\nđồ thị gọi)'))):
    k,n_,ci=PJ['acc'][kp]; err(a,4.6+j*0.9,100*k/n_,ci[0],ci[1],O,w=0.36,fs=6.3)
a.set_xticks([0,1,2,3,4.6,5.5]); a.set_xticklabels([n[2] for n in names]+['C2\n(khối ở\ncuối)','C3\n(bao đóng)'],fontsize=6.4)
a.set_ylim(0,106); a.set_ylabel('Độ chính xác (%)'); grid(a); a.set_title('(a) Độ chính xác ở mô hình 7B',loc='left')
a.legend(handles=[Patch(color=B,label='S1 (n = 60)'),Patch(color=O,label='P (n = 50)')],loc='upper left',ncol=2,fontsize=6.4,columnspacing=0.8,handlelength=1.2)
R=PJ['retention']; r1=X['S1']['retention']; rc1=X['S1']['retention_ci']
for i,(ks,kp) in enumerate((('start','C1@0.0'),('middle','C1@0.5'),('end','C1@1.0'))):
    v=100*r1[ks][0]/r1[ks][1]; err(b,i-0.2,v,*rc1[ks],B,w=0.36,fs=6.3)
    k,n_,ci=R[kp]; err(b,i+0.2,100*k/n_,ci[0],ci[1],O,w=0.36,fs=6.3)
for j,kp in enumerate(('C2','C3')):
    k,n_,ci=R[kp]; err(b,3.6+j*0.9,100*k/n_,ci[0],ci[1],O,w=0.36,fs=6.3)
b.set_xticks([0,1,2,3.6,4.5]); b.set_xticklabels(['C1\nđầu','C1\ngiữa','C1\ncuối','C2','C3'],fontsize=6.4)
b.set_ylim(0,112); b.set_yticks([0,20,40,60,80,100]); b.set_ylabel('Tỷ lệ giữ lại R (%)'); grid(b); b.set_title('(b) R so với C0 (29 và 34 mục)',loc='left')
plt.tight_layout(w_pad=1.6); plt.savefig('figures/f_p.pdf'); plt.close()
# ---------- Fig cross-study
fig,axs=plt.subplots(1,2,figsize=(7.2,2.9),dpi=300,gridspec_kw={'width_ratios':[1.5,1]})
ax=axs[0]
S2r=X['S2']['retention']; S3r=X['S3_retention']
r1=X['S1']['retention']; rc1=X['S1']['retention_ci']
pts=[]; xt=[]; xl=[]; gl=[]
x=0
off3={'start':-0.2,'middle':0,'end':0.2}
for pos,c,mk_ in (('start',B,'o'),('middle',O,'s'),('end',G,'^')):
    v=100*r1[pos][0]/r1[pos][1]; pts.append((x+off3[pos],v,*rc1[pos],c,mk_))
xt.append(x); xl.append('3,7K'); gl.append((x,x,'S1')); x+=1.0
for pos,kp,c,mk_ in (('start','C1@0.0',B,'o'),('middle','C1@0.5',O,'s'),('end','C1@1.0',G,'^')):
    k,n_,ci=PJ['retention'][kp]; pts.append((x+off3[pos],100*k/n_,ci[0],ci[1],c,mk_))
xt.append(x); xl.append('3,7K'); gl.append((x,x,'P')); x+=1.4
for model,lab in (('Qwen','S2: Qwen3.6-27B'),('DeepSeek','S2: DeepSeek-V4')):
    x0=x
    for L,lt in ((4000,'4K'),(16000,'16K'),(32000,'32K')):
        for pos,c,mk_ in (('start',B,'o'),('middle',O,'s'),('end',G,'^')):
            k,n_,ci=S2r[f'{model}|{L}|{pos}']; pts.append((x+{'start':-0.17,'middle':0,'end':0.17}[pos],100*k/n_,ci[0],ci[1],c,mk_))
        xt.append(x); xl.append(lt); x+=0.9
    gl.append((x0,x-0.9,lab)); x+=0.5
x0=x
for m,lab in (('haiku','Haiku'),('sonnet','Sonnet')):
    k,n_,ci=S3r[f'{m}|full|None']; pts.append((x,100*k/n_,ci[0],ci[1],INK,'D')); xt.append(x); xl.append('26K'); x+=0.9
gl.append((x0,x-0.9,'S3: Claude'))
for px,v,lo,hi,c,mk_ in pts:
    ax.errorbar([px],[v],yerr=[[v-lo],[hi-v]],fmt=mk_,color=c,ms=3.6,lw=0.8,capsize=1.2)
ax.set_xticks(xt); ax.set_xticklabels(xl,fontsize=6.2); ax.set_ylim(-2,124); ax.set_yticks([0,20,40,60,80,100]); ax.set_ylabel('Tỷ lệ giữ lại R (%)'); grid(ax)
for x0_,x1_,t in gl:
    ax.text((x0_+x1_)/2,112,t,ha='center',va='bottom',fontsize=6.3,color=INK)
    if x1_>x0_: ax.plot([x0_-0.25,x1_+0.25],[110,110],color=GR,lw=0.7)
ax.legend(handles=[Line2D([],[],marker='o',color=B,lw=0,ms=3.6,label='mã ở đầu'),Line2D([],[],marker='s',color=O,lw=0,ms=3.6,label='mã ở giữa'),Line2D([],[],marker='^',color=G,lw=0,ms=3.6,label='mã ở cuối'),Line2D([],[],marker='D',color=INK,lw=0,ms=3.6,label='cả repo (S3)')],loc='lower right',ncol=2,fontsize=6.2,columnspacing=0.8)
ax.set_title('(a) Tỷ lệ giữ lại trong ngữ cảnh dài',loc='left')
ax=axs[1]
mt=PJ['meta']
rows=[('S1 (7B, n = 60)',X['S1']['D'],X['S1']['E']),('P (7B, n = 50)',PJ['profile']['D'][:3],PJ['profile']['E'][:3]),
      ('7B gộp (S1 + P)',[mt['D']['pooled'],*mt['D']['ci']],[mt['E']['pooled'],*mt['E']['ci']]),('S2 gộp (n = 80)',X['S2']['pooled_all']['D'],X['S2']['pooled_all']['E'])]
for i,(lab,Dd,Ed) in enumerate(rows):
    y=3-i
    for (v,lo,hi),c,off,mkr in ((Dd,O,0.15,'o'),(Ed,G,-0.15,'^')):
        ax.errorbar([v],[y+off],xerr=[[v-lo],[hi-v]],fmt=mkr,color=c,ms=3.8,lw=1,capsize=1.5)
v=mt['E']['diff_7B_S2']; lo,hi=mt['E']['diff_ci']; ax.errorbar([v],[-0.9],xerr=[[v-lo],[hi-v]],fmt='s',color=INK,ms=3.6,lw=1,capsize=1.5)
ax.axvline(0,color=GR,lw=0.8); ax.set_yticks([3,2,1,0,-0.9]); ax.set_yticklabels([r[0] for r in rows]+['E: 7B gộp − S2'],fontsize=6.4)
ax.axhline(-0.45,color='#d9d8d3',lw=0.6)
ax.set_xlim(-40,28); ax.set_ylim(-1.5,3.6)
ax.set_xlabel('điểm phần trăm (KTC 95%)'); ax.xaxis.grid(True,color='#e6e5e1',lw=0.6); ax.set_axisbelow(True); ax.tick_params(length=0)
ax.legend(handles=[Line2D([],[],marker='o',color=O,lw=0,ms=3.8,label='D (giữa thấp hơn hai đầu)'),Line2D([],[],marker='^',color=G,lw=0,ms=3.8,label='E (cuối − đầu)')],loc='lower left',fontsize=6.1,bbox_to_anchor=(0.0,0.12))
ax.set_title('(b) Hồ sơ vị trí',loc='left')
plt.tight_layout(w_pad=1.2); plt.savefig('figures/f_cross.pdf'); plt.close()
print('ok')
