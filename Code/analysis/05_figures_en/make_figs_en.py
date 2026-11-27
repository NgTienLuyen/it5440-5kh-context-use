"""English versions of the five figures used in main.tex.

Run: python analysis/run_all.py, or python analysis/05_figures_en/make_figs_en.py
Inputs : analysis/03_cross_study/{cross,s3,pilot}.json, analysis/02_S1_statistics/stats_rescored.json,
         analysis/04_meta_analysis_S4_S5/v2.json
Outputs: analysis/05_figures_en/output/f_s2.pdf, f_s3_budget.pdf, f_s3_mech.pdf, f_p.pdf, f_meta.pdf

Plot code follows paper/tonghop/analysis/figs.py and analysis_v2/synth_v2.py;
only labels are translated, except panel (c) of f_s3_mech, which now shows the
16 strategy x budget cells per model (r as reported in the text) instead of
the older 66-cell r = 0.95.
"""
import json, math, os
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.dirname(HERE)  # analysis/
OUT = os.path.join(HERE, 'output')
os.makedirs(OUT, exist_ok=True)
ld = lambda *p: json.load(open(os.path.join(A, *p), encoding='utf8'))
X = ld('03_cross_study', 'cross.json'); S3 = ld('03_cross_study', 's3.json'); PJ = ld('03_cross_study', 'pilot.json')
S1 = ld('02_S1_statistics', 'stats_rescored.json'); V2 = ld('04_meta_analysis_S4_S5', 'v2.json')
save = lambda name: plt.savefig(os.path.join(OUT, name))

B, O, G, GR, INK, SUB = '#2a78d6', '#eb6834', '#1baf7a', '#8a8a85', '#0b0b0b', '#52514e'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 7.5, 'axes.edgecolor': '#c9c8c3', 'axes.labelcolor': SUB,
                     'xtick.color': SUB, 'ytick.color': SUB, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.linewidth': 0.7, 'legend.frameon': False, 'legend.fontsize': 7, 'axes.titlesize': 8,
                     'axes.titleweight': 'bold', 'axes.titlecolor': INK, 'pdf.fonttype': 42})


def wil(k, n, z=1.96):
    p = k / n; c = (p + z * z / 2 / n) / (1 + z * z / n); h = z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n)
    return 100 * (c - h), 100 * (c + h)


def grid(ax):
    ax.yaxis.grid(True, color='#e6e5e1', lw=0.6, zorder=0); ax.set_axisbelow(True); ax.tick_params(length=0)


def err(ax, x, v, lo, hi, c, w=0.5, lab=True, fs=7):
    ax.bar(x, v, w, color=c, zorder=2); ax.errorbar(x, v, yerr=[[v - lo], [hi - v]], color=INK, lw=0.8, capsize=2, zorder=3)
    if lab: ax.text(x, hi + 1.5, f'{v:.0f}', ha='center', va='bottom', fontsize=fs, color=INK)


# ---------- Fig S2
cells = X['S2']['cells']; orc = X['S2']['oracle']
fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.5), dpi=300, gridspec_kw={'width_ratios': [1, 1, 0.95]})
cols = {'start': B, 'middle': O, 'end': G}; mk = {'start': 'o', 'middle': 's', 'end': '^'}; nm = {'start': 'start', 'middle': 'middle', 'end': 'end'}
for ax, model, title in ((axs[0], 'DeepSeek', '(a) DeepSeek-V4-Flash'), (axs[1], 'Qwen', '(b) Qwen3.6-27B')):
    for pos in ('start', 'middle', 'end'):
        ys = [100 * cells[f'{model}|{L}|{pos}'][0] / cells[f'{model}|{L}|{pos}'][1] for L in (4000, 16000, 32000)]
        ci = [wil(cells[f'{model}|{L}|{pos}'][0], cells[f'{model}|{L}|{pos}'][1]) for L in (4000, 16000, 32000)]
        off = {'start': -0.12, 'middle': 0, 'end': 0.12}[pos]
        xs = [0 + off, 1 + off, 2 + off]
        ax.errorbar(xs, ys, yerr=[[y - c[0] for y, c in zip(ys, ci)], [c[1] - y for y, c in zip(ys, ci)]], color=cols[pos], marker=mk[pos],
                    ms=4, lw=1, capsize=1.5, elinewidth=0.6, label=nm[pos])
    o = 100 * orc[model][0] / orc[model][1]; ax.axhline(o, color=GR, ls='--', lw=0.8)
    ax.text(2.45, o + 0.8, f'oracle {o:.0f}', ha='right', va='bottom', fontsize=6.5, color=SUB)
    ax.set_xticks(range(3)); ax.set_xticklabels(['4K', '16K', '32K']); ax.set_ylim(55, 100); ax.set_xlim(-0.4, 2.5)
    ax.set_xlabel('Context length (tokens)'); grid(ax); ax.set_title(title, loc='left')
axs[0].set_ylabel('Accuracy (%)'); axs[0].legend(loc='lower left', ncol=3, handletextpad=0.2, columnspacing=0.8)
ax = axs[2]; P = X['S2']
rows = [('Pooled', 'pooled_all'), ('DeepSeek', 'pooled_DeepSeek'), ('Qwen3.6', 'pooled_Qwen')]
for i, (lab, key) in enumerate(rows):
    for met, c, off in (('D', O, 0.15), ('E', G, -0.15)):
        v, lo, hi = P[key][met]; y = 2 - i + off
        ax.errorbar([v], [y], xerr=[[v - lo], [hi - v]], fmt='o' if met == 'D' else '^', color=c, ms=4, lw=1, capsize=1.5)
ax.axvline(0, color=GR, lw=0.8); ax.set_yticks([2, 1, 0]); ax.set_yticklabels([r[0] for r in rows])
ax.set_xlabel('percentage points (95% CI)'); ax.set_xlim(-8, 17); ax.xaxis.grid(True, color='#e6e5e1', lw=0.6); ax.set_axisbelow(True); ax.tick_params(length=0)
ax.legend(handles=[Line2D([], [], marker='o', color=O, lw=0, ms=4, label='D (middle below both ends)'),
                   Line2D([], [], marker='^', color=G, lw=0, ms=4, label='E (end − start)')],
          loc='upper center', bbox_to_anchor=(0.45, -0.28), fontsize=6.3, handletextpad=0.2, ncol=1)
ax.set_title('(c) Position indices (12 cells)', loc='left')
plt.tight_layout(w_pad=1.2); save('f_s2.pdf'); plt.close()

# ---------- Fig S3 curves
cl = S3['cells']
def cell(m, s, b): return cl[f'{m}|{s}|{b}']
fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.7), dpi=300, sharey=True)
strat = [('full', 'Full repo, truncated (E2)', GR, 'o', '-'), ('fixed', 'Fixed files (E3)', GR, 'x', ':'),
         ('bm25', 'BM25 (E4)', B, 's', '-'), ('dgc', 'DGC (E5)', O, '^', '-')]
bud = [2000, 4000, 8000, 16000]
for ax, m, t in ((axs[0], 'haiku', '(a) Claude Haiku 5.5'), (axs[1], 'sonnet', '(b) Claude Sonnet 5.5')):
    for s, l, c, mkr, ls in strat:
        ys = [100 * cell(m, s, b)['acc'] for b in bud]; lo = [100 * cell(m, s, b)['lo'] for b in bud]; hi = [100 * cell(m, s, b)['hi'] for b in bud]
        ax.plot(range(4), ys, color=c, marker=mkr, ms=3.5, lw=1.1, ls=ls, label=l)
        if s in ('bm25', 'dgc', 'full'): ax.fill_between(range(4), lo, hi, color=c, alpha=0.10, lw=0)
    for key, l, ls in (('oracle_trace', 'Trace oracle', '-.'), ('none', 'No context', ':')):
        v = 100 * cl[f'{m}|{key}|None']['acc']; ax.axhline(v, color=SUB, lw=0.7, ls=ls)
        if key == 'oracle_trace': ax.text(-0.15, v + 1.5, l + f' {v:.0f}', ha='left', fontsize=6.3, color=SUB)
        else: ax.text(3.5, v - 6.5, l + f' {v:.0f}', ha='right', fontsize=6.3, color=SUB)
    v = 100 * cl[f'{m}|full|None']['acc']; ax.plot([3.45], [v], marker='D', color=INK, ms=4, clip_on=False)
    ax.text(3.35, v - 8, f'full repo 26K: {v:.0f}', ha='right', fontsize=6.3, color=INK)
    ax.set_xticks(range(4)); ax.set_xticklabels(['2K', '4K', '8K', '16K']); ax.set_xlim(-0.2, 3.55); ax.set_ylim(0, 105)
    ax.set_xlabel('Token budget'); grid(ax); ax.set_title(t, loc='left')
axs[0].set_ylabel('Accuracy (%), n = 64')
h = [Line2D([], [], color=c, marker=mkr, ms=3.5, lw=1.1, ls=ls, label=l) for s_, l, c, mkr, ls in strat]
fig.legend(handles=h, loc='lower center', ncol=4, fontsize=6.8, bbox_to_anchor=(0.5, -0.01))
plt.tight_layout(rect=(0, 0.07, 1, 1), w_pad=1); save('f_s3_budget.pdf'); plt.close()

# ---------- Fig S3 mechanism: ablation + coverage + scatter
fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.6), dpi=300, gridspec_kw={'width_ratios': [1.25, 1, 1]})
ax = axs[0]
ab = [('dgc', 'full DGC'), ('dgc_no_ranking', 'no ranking'), ('dgc_no_expansion', 'no expansion'), ('dgc_no_dispatch', 'no dispatch'),
      ('dgc_no_reverse', 'no reverse edges'), ('dgc_no_skeleton', 'no skeleton')]
w = 0.38
for j, (m, c, l) in enumerate((('haiku', B, 'Haiku'), ('sonnet', O, 'Sonnet'))):
    ys = [100 * cell(m, s, 4000)['acc'] for s, _ in ab]; lo = [100 * cell(m, s, 4000)['lo'] for s, _ in ab]; hi = [100 * cell(m, s, 4000)['hi'] for s, _ in ab]
    xs = [i + (j - 0.5) * w for i in range(len(ab))]
    ax.bar(xs, ys, w, color=c, zorder=2, label=l)
    ax.errorbar(xs, ys, yerr=[[y - a for y, a in zip(ys, lo)], [b - y for y, b in zip(ys, hi)]], fmt='none', ecolor=INK, lw=0.6, capsize=1.2, zorder=3)
ax.set_xticks(range(len(ab))); ax.set_xticklabels([l for _, l in ab], rotation=35, ha='right', fontsize=6.5); ax.set_ylim(0, 100)
ax.set_ylabel('Accuracy (%) at 4K'); grid(ax); ax.legend(loc='upper right', ncol=2, fontsize=6.5); ax.set_title('(a) DGC ablation', loc='left')
ax = axs[1]; rc = S3['context_recall']
for s, c, mkr, l in (('dgc', O, '^', 'DGC'), ('bm25', B, 's', 'BM25'), ('full', GR, 'o', 'Full repo, truncated'), ('fixed', GR, 'x', 'Fixed files')):
    ax.plot(range(4), [100 * rc[f'haiku|{s}|{b}'] for b in bud], color=c, marker=mkr, ms=3.5, lw=1.1, ls='-' if s != 'fixed' else ':', label=l)
ax.set_xticks(range(4)); ax.set_xticklabels(['2K', '4K', '8K', '16K']); ax.set_ylim(0, 100); ax.set_ylabel('Evidence coverage (%)')
ax.set_xlabel('Token budget'); grid(ax); ax.legend(loc='upper left', fontsize=6.3); ax.set_title('(b) Evidence coverage', loc='left')
ax = axs[2]
pts = [p for p in X['S3_scatter'] if p['strategy'] in ('full', 'fixed', 'bm25', 'dgc') and p['budget'] in bud]


def pearson(xs, ys):
    n = len(xs); mx = sum(xs) / n; my = sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys)); sx = math.sqrt(sum((x - mx) ** 2 for x in xs)); sy = math.sqrt(sum((y - my) ** 2 for y in ys))
    return sxy / (sx * sy)


rr = {}
for m in ('haiku', 'sonnet'):
    q = [p for p in pts if p['model'] == m]; rr[m] = (pearson([p['recall'] for p in q], [p['acc'] for p in q]), len(q))
for p in pts:
    c = B if p['model'] == 'haiku' else O
    ax.scatter(100 * p['recall'], 100 * p['acc'], s=10, color=c, alpha=0.85, lw=0, marker='o' if p['model'] == 'haiku' else '^')
ax.plot([0, 100], [0, 100], color=GR, lw=0.6, ls='--'); ax.set_xlim(0, 100); ax.set_ylim(0, 100)
ax.set_xlabel('Evidence coverage (%)'); ax.set_ylabel('Accuracy (%)'); grid(ax)
ax.text(4, 92, f"Haiku r = {rr['haiku'][0]:.2f}", fontsize=6.8, color=B)
ax.text(4, 84, f"Sonnet r = {rr['sonnet'][0]:.2f}", fontsize=6.8, color=O)
ax.set_title('(c) One dot per cell', loc='left')
plt.tight_layout(w_pad=1); save('f_s3_mech.pdf'); plt.close()
print('S3 panel (c) r:', {k: round(v[0], 3) for k, v in rr.items()}, 'cells:', {k: v[1] for k, v in rr.items()})

# ---------- Fig P (independent run at 7B) vs S1
fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 2.6), dpi=300, gridspec_kw={'width_ratios': [1.25, 1]})
s = S1['scalar']['cells']
names = [('C0', 'C0', 'C0\n(required\ncode only)'), ('C1@0', 'C1@0.0', 'C1\nstart'), ('C1@0.5', 'C1@0.5', 'C1\nmiddle'), ('C1@1', 'C1@1.0', 'C1\nend')]
for i, (k1, kp, lab) in enumerate(names):
    v = 100 * s[k1]['correct'] / 60; lo, hi = s[k1]['wilson']; err(a, i - 0.2, v, lo, hi, B, w=0.36, fs=6.3)
    k, n_, ci = PJ['acc'][kp]; err(a, i + 0.2, 100 * k / n_, ci[0], ci[1], O, w=0.36, fs=6.3)
for j, kp in enumerate(('C2', 'C3')):
    k, n_, ci = PJ['acc'][kp]; err(a, 4.6 + j * 0.9, 100 * k / n_, ci[0], ci[1], O, w=0.36, fs=6.3)
a.set_xticks([0, 1, 2, 3, 4.6, 5.5]); a.set_xticklabels([n[2] for n in names] + ['C2\n(block at\nend)', 'C3\n(closure)'], fontsize=6.4)
a.set_ylim(0, 106); a.set_ylabel('Accuracy (%)'); grid(a); a.set_title('(a) Accuracy of the 7B model', loc='left')
a.legend(handles=[Patch(color=B, label='S1 (n = 60)'), Patch(color=O, label='P (n = 50)')], loc='upper left', ncol=2, fontsize=6.4,
         columnspacing=0.8, handlelength=1.2)
R = PJ['retention']; r1 = X['S1']['retention']; rc1 = X['S1']['retention_ci']
for i, (ks, kp) in enumerate((('start', 'C1@0.0'), ('middle', 'C1@0.5'), ('end', 'C1@1.0'))):
    v = 100 * r1[ks][0] / r1[ks][1]; err(b, i - 0.2, v, *rc1[ks], B, w=0.36, fs=6.3)
    k, n_, ci = R[kp]; err(b, i + 0.2, 100 * k / n_, ci[0], ci[1], O, w=0.36, fs=6.3)
for j, kp in enumerate(('C2', 'C3')):
    k, n_, ci = R[kp]; err(b, 3.6 + j * 0.9, 100 * k / n_, ci[0], ci[1], O, w=0.36, fs=6.3)
b.set_xticks([0, 1, 2, 3.6, 4.5]); b.set_xticklabels(['C1\nstart', 'C1\nmiddle', 'C1\nend', 'C2', 'C3'], fontsize=6.4)
b.set_ylim(0, 112); b.set_yticks([0, 20, 40, 60, 80, 100]); b.set_ylabel('Retention rate R (%)'); grid(b)
b.set_title('(b) R relative to C0 (29 and 34 items)', loc='left')
plt.tight_layout(w_pad=1.6); save('f_p.pdf'); plt.close()

# ---------- Fig meta (forest plot), from v2.json
R2 = V2['profiles']; me, md = V2['meta']['E'], V2['meta']['D']
fam = ['S1', 'P', 'S4_7B', 'S4_14B', 'S5_7B_4k']
lab = {'S1': 'S1 (7B, RTX A2000)', 'P': 'P (7B, M2 Pro)', 'S4_7B': 'S4 (7B, M4 Pro)', 'S4_14B': 'S4 (14B, M4 Pro)',
       'S5_7B_4k': 'S5 (7B, M2 Pro, 4K)', 'S5_q35_4k': 'S5 (qwen3.5-9B, 4K)', 'S5_q35_16k': 'S5 (qwen3.5-9B, 16K)'}
POOL = 'Pooled Qwen2.5-Coder (RE)'
S2LAB = 'S2 pooled (27B, V4-Flash; toolz)'
rows = [(lab[k], R2[k]['E'], R2[k]['E_ci'], B) for k in fam] + [(POOL, me['re'], me['re_ci'], INK)]
rows += [(lab[k], R2[k]['E'], R2[k]['E_ci'], G) for k in ['S5_q35_4k', 'S5_q35_16k']] + [(S2LAB, 6.0, (1.3, 10.8), O)]
rowsD = [(lab[k], R2[k]['D'], R2[k]['D_ci'], B) for k in fam] + [(POOL, md['re'], md['re_ci'], INK)]
rowsD += [(lab[k], R2[k]['D'], R2[k]['D_ci'], G) for k in ['S5_q35_4k', 'S5_q35_16k']] + [(S2LAB, 0.3, (-3.0, 3.5), O)]
fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.9), dpi=300, sharey=True)
for ax, rr_, title in ((axs[0], rows, '(a) E = end − start (pp)'), (axs[1], rowsD, '(b) D = mean(start, end) − middle (pp)')):
    for j, (nm_, v, ci, c) in enumerate(rr_):
        y = len(rr_) - 1 - j; pooled = nm_ == POOL
        ax.errorbar(v, y, xerr=[[v - ci[0]], [ci[1] - v]], fmt='D' if pooled else 'o', color=c, ms=4 if pooled else 3.2, lw=1, capsize=1.5)
    ax.axvline(0, color=GR, lw=0.7, ls='--')
    ax.set_yticks(range(len(rr_))); ax.set_yticklabels([r[0] for r in rr_][::-1])
    ax.set_title(title, loc='left'); ax.xaxis.grid(True, color='#e6e5e1', lw=0.6); ax.set_axisbelow(True); ax.tick_params(length=0)
plt.tight_layout(w_pad=1.5); save('f_meta.pdf'); plt.close()
print('ok')
