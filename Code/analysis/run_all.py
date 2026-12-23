"""Run the whole cross-study analysis, from raw logs to the paper's tables and figures.

    python analysis/run_all.py            # everything
    python analysis/run_all.py --skip-optional   # skip steps that need numpy/scipy/matplotlib

Each step runs inside its own folder (the scripts use paths relative to it). Inputs are the raw
results in the study folders S1_..., P_..., S3_..., S4_..., S5_...; nothing outside
project_experiment/ is read. Standard library only, except where marked optional.
"""
import importlib.util
import os
import subprocess
import sys
import time

A = os.path.dirname(os.path.abspath(__file__))
STEPS = [
    # (folder, script, needs, what it produces)
    ('01_reproduce_S1_numbers', 'tai_lap_so_lieu.py', [], 'ket_qua_tai_lap.json: S1 and P headline numbers'),
    ('02_S1_statistics', 'rescore_all.py', [], 'rescored/*.jsonl: S1 logs rescored with the fixed parser (V2)'),
    ('02_S1_statistics', 'stats_rescored.py', [], 'stats_rescored.json: S1 accuracy, McNemar, Holm, retention'),
    ('02_S1_statistics', 'analysis2.py', ['numpy', 'scipy'], 'analysis2.json: Cochran Q, MDE, retest'),
    ('02_S1_statistics', 'mech.py', ['numpy', 'scipy'], 'mech_steps.json: first failing reasoning step'),
    ('02_S1_statistics', 'figures2.py', ['matplotlib', 'numpy', 'scipy'], 'figures/: S1 figures (Vietnamese)'),
    ('03_cross_study', 's3_rescore.py', [], 's3_*.jsonl: S3 records rescored with the ccbench scorer'),
    ('03_cross_study', 's3_analysis.py', [], 's3.json: S3 cell accuracies, coverage, decomposition'),
    ('03_cross_study', 's3_dec_v2.py', [], 's3_dec_v2.json, tab_s3d_v2.tex, tab_s3u_level.tex: u, g by level, common subset, trace gold'),
    ('03_cross_study', 's3_sufficiency.py', [], 's3_sufficiency.json, tab_s3_{l4,cross,dacc,cover}.tex: is the hand-written gold sufficient? (L4, cross table, split of accuracy differences)'),
    ('03_cross_study', 'cross_analysis.py', [], 'cross.json: S1/S2/S3 retention and position indices'),
    ('03_cross_study', os.path.join('pilot', 'regen.py'), [], 'pilot/regen.json: P distractor-pool composition (V1 check)'),
    ('03_cross_study', 'pilot_analysis.py', [], 'pilot.json: P accuracy, retention, 7B pooled profile'),
    ('03_cross_study', 'extra.py', [], 'extra.json: S3 by level and by question'),
    ('03_cross_study', 'gen_tables.py', [], 'tab_*.tex: tables of the paper (Vietnamese)'),
    ('03_cross_study', 'figs.py', ['matplotlib'], 'figures/: figures of the paper (Vietnamese)'),
    ('04_meta_analysis_S4_S5', 'synth_v2.py', [], 'v2.json, output/: meta-analysis, S4 and S5 tables, f_meta.pdf'),
    ('05_figures_en', 'make_figs_en.py', ['matplotlib'], 'output/: the five English figures of the final paper'),
]


def have(mods):
    return all(importlib.util.find_spec(m) is not None for m in mods)


def main():
    skip_opt = '--skip-optional' in sys.argv
    # the S3 analysis reuses the ccbench statistics (Wilson, paired bootstrap, Holm)
    s3 = os.path.normpath(os.path.join(A, '..', 'S3_repo_context_strategies'))
    env = dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8',
               PYTHONPATH=os.pathsep.join(filter(None, [s3, os.environ.get('PYTHONPATH')])))
    for d in ('02_S1_statistics/figures', '03_cross_study/figures', '04_meta_analysis_S4_S5/output/figures'):
        os.makedirs(os.path.join(A, d), exist_ok=True)
    failed = []
    for folder, script, needs, what in STEPS:
        tag = f'{folder}/{script}'
        if needs and (skip_opt or not have(needs)):
            print(f'[skip] {tag}  (needs {", ".join(needs)})')
            continue
        t = time.time()
        r = subprocess.run([sys.executable, script], cwd=os.path.join(A, folder), env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding='utf-8')
        if r.returncode:
            failed.append(tag)
            print(f'[FAIL] {tag}\n{r.stderr[-1500:]}')
        else:
            print(f'[ok]   {tag}  ({time.time() - t:.1f}s)  -> {what}')
    print('\nall steps passed' if not failed else f'\n{len(failed)} step(s) failed: {failed}')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
