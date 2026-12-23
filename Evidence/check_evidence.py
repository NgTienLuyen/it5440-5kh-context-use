"""Check the numbers quoted in Evidence/README.md against the result files in Code/.

    python Evidence/check_evidence.py      # standard library only, about 1 second

It reads the JSON files written by Code/analysis/run_all.py and by the study folders. It does not
rerun the analysis: run `python Code/analysis/run_all.py` first to regenerate them from the raw logs.
Exit code 1 if any number differs.
"""
import json
import os
import sys

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Code')


def J(*p):
    with open(os.path.join(R, *p), encoding='utf-8') as f:
        return json.load(f)


A = 'analysis'
s1 = J(A, '02_S1_statistics', 'stats_rescored.json')['scalar']
P = J(A, '03_cross_study', 'pilot.json')
s3 = J(A, '03_cross_study', 's3.json')
dec = J(A, '03_cross_study', 's3_dec_v2.json')
suf = J(A, '03_cross_study', 's3_sufficiency.json')
ext = J(A, '03_cross_study', 'extra.json')
s2 = J(A, '03_cross_study', 'cross.json')['S2']
v2 = J(A, '04_meta_analysis_S4_S5', 'v2.json')
meta, s4, s5 = v2['meta'], v2['S4'], v2['S5']
sim = J('S4_scale_ladder_indirect_calls', 'results', 'full_20261116_1027', 'self_route_sim.json')
aud = J('S3_repo_context_strategies', 'audit', 'round2', 'audit_result_v2.json')
rep = J('S3_repo_context_strategies', 'results', 'combined_v1-20261113', 'report', 'summary.json')
q7, q14 = 'qwen2.5-coder:7b', 'qwen2.5-coder:14b'
r1 = lambda x: [r1(i) for i in x] if isinstance(x, (list, tuple)) else round(x, 1)
con = s3['contrasts']
sel = [v for k, v in con.items() if k.split('|')[1] in ('bm25-trunc', 'dgc-trunc')]
loo = meta['D_leave_one_out']
d = {k: r1([v['dacc'], v['a'], v['u'], v['g']]) for k, v in suf['dacc'].items()}
u_common = [100 * v[f'{m}|{s}']['k'] / v['n'] for v in dec['common'].values() for m in ('haiku', 'sonnet') for s in ('bm25', 'dgc')]


def holm(node, out):  # Holm values stored in the S3 repository's own report
    if isinstance(node, dict):
        if 'p_holm' in node:
            out.append(round(node['p_holm'], 4))
        for v in node.values():
            holm(v, out)
    elif isinstance(node, list):
        for v in node:
            holm(v, out)
    return out


CHECKS = [  # (row in README, what, value in the files, value quoted)
    ('E1', 'S1 accuracy C0, start, middle, end', [s1['cells'][c]['correct'] for c in ('C0', 'C1@0', 'C1@0.5', 'C1@1')], [29, 16, 5, 8]),
    ('E1', 'S1 start vs middle', [s1['pairs']['P0_vs_PM'][k] for k in ('a_only', 'b_only')] + [round(s1['pairs']['P0_vs_PM']['p'], 4)], [13, 2, 0.0074]),
    ('E2', 'S1 end vs middle', [s1['pairs']['P1_vs_PM'][k] for k in ('a_only', 'b_only')] + [round(s1['pairs']['P1_vs_PM']['p'], 2)], [6, 3, 0.51]),
    ('E3', 'P: C0, C3 correct', [P['acc']['C0'][0], P['acc']['C3'][0]], [34, 37]),
    ('E3', 'P: start vs end', P['pairs']['C1@0.0|C1@1.0'][:2] + [round(P['pairs']['C1@0.0|C1@1.0'][2], 3)], [13, 4, 0.049]),
    ('E4', 'P: C2, p vs C1 middle; S5-7B C2 at 4K, 16K', [P['acc']['C2'][0], round(P['pairs']['C2|C1@0.5'][2], 2), s5['q25c_4k']['acc']['C2'], s5['q25c_16k']['acc']['C2']], [13, 0.65, 0, 0]),
    ('E5', 'S4: 14B minus 7B with distractors', r1([s4['H2_diff']] + s4['H2_ci']), [42.5, 30.8, 54.2]),
    ('E6', 'S4-B, C3call: 14B abstain, wrong; 7B abstain, wrong', [s4['B'][m][k] for m in (q14, q7) for k in ('abstain_C3call', 'wrong_answer_C3call')], [24, 12, 5, 23]),
    ('E6', 'S4-B: C3ref, C3call correct (14B; 7B)', [s4['B'][m]['acc'][c] for m in (q14, q7) for c in ('C3ref', 'C3call')], [23, 0, 10, 0]),
    ('E7', 'Self-Route simulation: routed, always C3ref (14B; 7B)', [sim[m][k] for m in (q14, q7) for k in ('routed', 'always_high')], [15, 23, 1, 10]),
    ('E8', 'pooled E, CI, I2', r1([meta['E']['re']] + meta['E']['re_ci'] + [meta['E']['I2']]), [-18.2, -24.1, -12.2, 0.0]),
    ('E8', 'E at 14B', r1(s4[q14]['profile']['E']), -27.5),
    ('E9', 'pooled D, CI, I2', r1([meta['D']['re']] + meta['D']['re_ci'] + [meta['D']['I2']]), [9.3, 3.3, 15.3, 44.9]),
    ('E9', 'D without P; lowest and highest lower bound without one other run', r1([meta['D_without_P']['re'], min(v['re_ci'][0] for k, v in loo.items() if k != 'P'), max(v['re_ci'][0] for k, v in loo.items() if k != 'P')]), [11.8, -1.0, 1.5]),
    ('E10', 'qwen3.5-9B 16K: start, middle, end, C2 (of 50)', [s5['q35_16k']['acc'][k] for k in ('s', 'm', 'e', 'C2')], [49, 39, 49, 49]),
    ('E10', 'middle, 4K to 16K', s5['q35_mid_4k_to_16k'][:2] + [round(s5['q35_mid_4k_to_16k'][2], 2)], [10, 3, 0.09]),
    ('E11', 'S2 pooled D', r1(s2['pooled_all']['D']), [0.3, -3.0, 3.5]),
    ('E11', 'S2 pooled E', [round(x, 2) for x in s2['pooled_all']['E']], [6.04, 1.25, 10.83]),
    ('E12', 'S3 ranked selection minus truncation: min, max; largest Holm p < 1e-4', [r1(min(v['diff'] for v in sel)), r1(max(v['diff'] for v in sel)), max(v['holm'] for v in sel) < 1e-4], [32.8, 50.0, True]),
    ('E13', 'S3-H1a Holm value 0.20 is in the S3 report', 0.2 in holm(rep, []), True),
    ('E14', 'S3: correct/sufficient for DGC, BM25 (Haiku; Sonnet)', [s3['evidence'][k]['suf'] for k in ('haiku|dgc', 'haiku|bm25', 'sonnet|dgc', 'sonnet|bm25')], [[132, 141], [97, 101], [133, 141], [100, 101]]),
    ('E14', 'u on the common subset: min, max', r1([min(u_common), max(u_common)]), [91.7, 100.0]),
    ('E15', 'L4: none, gold, gold + executed, full (Haiku; Sonnet)', [suf['l4_conditions'][c][m] for m in ('haiku', 'sonnet') for c in ('none', 'oracle', 'oracle_trace', 'full')], [0, 4, 12, 12, 0, 5, 12, 12]),
    ('E15', 'gold oracle errors at L4-L5 of 28 (Haiku; Sonnet)', [ext['haiku|gold_err'], ext['sonnet|gold_err']], [11, 9]),
    ('E16', 'cross table: both, hand only, trace only, neither', [suf['cross']['all'][k]['n'] for k in ('both', 'hand_only', 'trace_only', 'neither')], [108, 70, 3, 171]),
    ('E16', 'hand only, L1-L3 and L4: n, Haiku, Sonnet', [suf['cross'][g]['hand_only'][k] for g in ('L1-L3', 'L4') for k in ('n', 'haiku', 'sonnet')], [63, 59, 63, 7, 2, 3]),
    ('E17', 'BM25 to DGC, Haiku: total, a, u, g', d['hand|bm25->dgc|haiku'], [0.0, 9.5, -1.2, -8.3]),
    ('E17', 'BM25 to DGC, Sonnet: total, a, u, g', d['hand|bm25->dgc|sonnet'], [-5.5, 7.6, -2.1, -10.9]),
    ('E18', 'share of gold present: n, Haiku, Sonnet', [[v['n'], v['haiku'], v['sonnet']] for v in suf['coverage'].values()], [[25, 4, 11], [87, 17, 28], [158, 72, 90], [242, 229, 233]]),
    ('E19', 'DGC minus DGC without dispatch, 4K; indirect questions', [con['haiku|dgc-dgc_no_dispatch|4000']['diff'], ext['haiku|nodisp_indirect|4000'][0]], [0.0, 0.0]),
    ('E20', 'DGC minus DGC without ranking, 4K (Haiku; Sonnet)', r1([con[f'{m}|dgc-dgc_no_ranking|4000']['diff'] for m in ('haiku', 'sonnet')]), [39.1, 28.1]),
    ('E21', 'round-2 audit: records, raters agree', [aud['n'], aud['rater_vs_rater']['agree']], [40, 39]),
    ('E22', 'V8: outcome flips C0 vs C3ref of 40 (7B; 14B)', [s4['B'][m]['flip_C0_C3ref'] for m in (q7, q14)], [9, 12]),
]


def same(a, b):
    if isinstance(b, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b if isinstance(b, bool) else abs(a - b) < 0.051 if isinstance(b, float) and abs(b) >= 1 else abs(a - b) < 1e-3


if __name__ == '__main__':
    bad = 0
    for row, what, got, want in CHECKS:
        ok = same(got, want)
        bad += not ok
        print(f"{'ok  ' if ok else 'DIFF'} {row:4} {what}: {got}" + ('' if ok else f'  (quoted: {want})'))
    print(f'{len(CHECKS) - bad}/{len(CHECKS)} checks agree')
    sys.exit(bool(bad))
