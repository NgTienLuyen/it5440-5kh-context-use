import json
from math import sqrt
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
R=json.load(open('analysis2.json')); S=json.load(open('stats_rescored.json')); MS=json.load(open('mech_steps.json'))
BL,OR,AQ,GR,INK,SUB='#2a78d6','#eb6834','#1baf7a','#8a8a85','#0b0b0b','#52514e'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':7.5,'axes.edgecolor':'#c9c8c3','axes.labelcolor':SUB,'xtick.color':SUB,'ytick.color':SUB,
 'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'axes.titlesize':8,'axes.titlecolor':INK})
def wil(k,n,z=1.96):
    p=k/n; d=1+z*z/n; c=(p+z*z/2/n)/d; h=z*sqrt(p*(1-p)/n+z*z/4/n/n)/d; return 100*(c-h),100*(c+h)
def grid(ax): ax.yaxis.grid(True,color='#e6e5e1',lw=0.6,zorder=0); ax.set_axisbelow(True); ax.tick_params(length=0)
def bar(ax,i,k,n,col,w=0.62,off=0.0,lab=True):
    p=100*k/n; lo,hi=wil(k,n); ax.bar(i+off,p,w,color=col,zorder=2); ax.errorbar(i+off,p,yerr=[[p-lo],[hi-p]],color=INK,lw=0.8,capsize=2,zorder=3)
    if lab: ax.text(i+off,hi+1.5,f'{p:.0f}%',ha='center',fontsize=7.3,color=INK)
sc=S['scalar']['cells']; n=60
# ---- Fig main (a) accuracy, (b) retention
fig,axs=plt.subplots(1,2,figsize=(7.16,2.5),gridspec_kw={'width_ratios':[1.1,1]})
ax=axs[0]
for i,(k,c) in enumerate([('C0',GR),('C1@0',BL),('C1@0.5',BL),('C1@1',BL)]): bar(ax,i,sc[k]['correct'],n,c)
ax.set_xticks(range(4)); ax.set_xticklabels(['C0\nchỉ mã\ncần thiết','C1\nđầu\n($p=0$)','C1\ngiữa\n($p=0{,}5$)','C1\ncuối\n($p=1$)']); ax.set_ylim(0,72); grid(ax); ax.set_ylabel('Độ chính xác (%)'); ax.set_title('(a) Toàn bộ 60 mục',loc='left')
ax=axs[1]; ret=R['retention']
for i,k in enumerate(['P0','P0.5','P1']): bar(ax,i,ret[k]['k'],ret[k]['n'],BL)
ax.set_xticks(range(3)); ax.set_xticklabels(['đầu\n($p=0$)','giữa\n($p=0{,}5$)','cuối\n($p=1$)']); ax.set_ylim(0,72); grid(ax); ax.set_ylabel('Tỷ lệ giữ lại (%)'); ax.set_title('(b) 29 mục giải được ở C0',loc='left')
plt.tight_layout(); plt.savefig('figures/fig_main.pdf'); plt.close()
# ---- Fig steps (stacked horizontal)
order=['C0','P0','P0.5','P1']; lab=['C0','C1 đầu','C1 giữa','C1 cuối']
cats=[('correct','Đúng',BL),('v0','Sai từ bước 1 (giá trị $v_0$)',OR),('v1','Sai từ bước 2 ($v_1$)',AQ),('v2','Sai ở bước 3 ($v_2$)',GR)]
fig,ax=plt.subplots(figsize=(3.45,2.3))
for yi,(k,l) in enumerate(zip(order,lab)):
    left=0; y=len(order)-1-yi
    for c,_,col in cats:
        v=100*MS[k].get(c,0)/60; ax.barh(y,v,0.62,left=left,color=col,edgecolor='white',lw=0.8,zorder=2)
        if v>=7: ax.text(left+v/2,y,f'{v:.0f}',ha='center',va='center',color='white',fontsize=7)
        left+=v
ax.set_yticks(range(len(order))); ax.set_yticklabels(lab[::-1]); ax.set_xlim(0,100); ax.set_xlabel('Tỷ lệ phản hồi (%)'); ax.tick_params(length=0); ax.xaxis.grid(True,color='#e6e5e1',lw=0.6); ax.set_axisbelow(True)
ax.legend(handles=[Patch(color=c,label=l) for _,l,c in cats],loc='upper center',bbox_to_anchor=(0.45,-0.28),ncol=2,frameon=False,fontsize=6.6,handlelength=1.0,columnspacing=0.9)
plt.tight_layout(); plt.savefig('figures/fig_steps.pdf',bbox_inches='tight'); plt.close()
# ---- Fig stages
N=S['night']['elem']; nn=48
exp=[N['C0@None'][2],N['C1@0'][2],N['C1@0.5'][2],N['C1@1'][2]]; con=[sc[k]['correct'] for k in ['C0','C1@0','C1@0.5','C1@1']]
fig,ax=plt.subplots(figsize=(3.45,2.4)); w=0.36
for i in range(4):
    bar(ax,i,exp[i],nn,GR if False else '#9db8e0',w=w,off=-w/2-0.01); bar(ax,i,con[i],n,BL,w=w,off=w/2+0.01)
ax.set_xticks(range(4)); ax.set_xticklabels(['C0','đầu','giữa','cuối']); ax.set_ylim(0,75); grid(ax); ax.set_ylabel('Độ chính xác (%)')
ax.legend(handles=[Patch(color='#9db8e0',label='Giai đoạn 1: thăm dò (48 mục)'),Patch(color=BL,label='Giai đoạn 2: xác nhận (60 mục mới)')],loc='upper right',frameon=False,fontsize=6.6)
plt.tight_layout(); plt.savefig('figures/fig_stages.pdf'); plt.close()
print('ok')
