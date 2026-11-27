"""Rescore the four raw S1 logs with the current output parser (V2) into rescored/.

Input : ../../S1_semtrace_dep/logs/dev/{calib,night,pilot,scalar}_qwen7b/qwen7b.jsonl
Output: rescored/{calib,night,pilot,scalar}.jsonl  (read by stats_rescored.py, analysis2.py, mech.py
        and ../03_cross_study/{cross_analysis,pilot_analysis}.py)
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
S1 = os.path.normpath(os.path.join(HERE, '..', '..', 'S1_semtrace_dep'))
os.makedirs(os.path.join(HERE, 'rescored'), exist_ok=True)
for run in ('calib', 'night', 'pilot', 'scalar'):
    src = os.path.join(S1, 'logs', 'dev', f'{run}_qwen7b', 'qwen7b.jsonl')
    dst = os.path.join(HERE, 'rescored', f'{run}.jsonl')
    subprocess.run([sys.executable, os.path.join(S1, 'rescore.py'), src, dst], check=True)
