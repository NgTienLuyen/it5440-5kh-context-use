"""Run every offline (no-LLM) step in order, stopping at the first failure.

  py -3 reference-materials/hieu/offline/run_all.py              (Windows)
  python3 reference-materials/hieu/offline/run_all.py            (Mac/Linux; no third-party packages needed)
  py -3 reference-materials/hieu/offline/run_all.py --skip-build (keep the bundles that are already built)

Steps
  1 reanalyze.py           re-analysis of existing results -> reference-materials/hieu/results/reanalysis.json
  2 power_sim.py           power / MDE of current and planned designs -> reference-materials/hieu/results/power.json
  3 bundle.py build        frozen prompt bundles (ablation k1 16k, SemTrace 16k/32k) + self-tests
  4 run_bundle.py --dry-run rebuild every prompt from the bundle and check its sha1
  5 bundle.py mock+analyze simulated models with known effects -> <bundle>/mock/ (pipeline test)
The only step that needs an API is run_bundle.py WITHOUT --dry-run (see README.md).
"""
import argparse
import os
import subprocess
import sys
import time

from common import BUNDLES, HERE, ROOT  # noqa: E402  (project root found by walking up)

B_ABL = os.path.relpath(os.path.join(BUNDLES, "ablation_k1_16k"), ROOT)
B_SEM = os.path.relpath(os.path.join(BUNDLES, "semtrace_16k32k"), ROOT)
MOCKS = [  # (bundle, name, effects): effects are logit shifts, see bundle.py mock --help
    (B_ABL, "null", []),
    (B_ABL, "position", ["layout=middle:-1.0"]),
    (B_ABL, "sibling", ["sib_before_any=1:-2.0"]),
    (B_SEM, "pos32k", ["layout=middle&length=32000:-1.5"]),
]


def run(args, label):
    t = time.time()
    print(f"\n{'#' * 100}\n# {label}\n# {' '.join(args)}\n{'#' * 100}", flush=True)
    r = subprocess.run([sys.executable, "-B", *args], cwd=ROOT)  # -B: no __pycache__ files
    if r.returncode != 0:
        sys.exit(f"FAILED: {label} (exit {r.returncode})")
    return time.time() - t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-build", action="store_true")
    ap.add_argument("--sims", default="1000")
    a = ap.parse_args()
    off = os.path.relpath(HERE, ROOT)
    times = {}
    times["1 reanalyze"] = run([os.path.join(off, "reanalyze.py")], "1 re-analysis of existing results")
    times["2 power"] = run([os.path.join(off, "power_sim.py"), "--sims", a.sims], "2 power / MDE simulation")
    if not a.skip_build:
        times["3a build ablation"] = run([os.path.join(off, "bundle.py"), "build", "--plan", "ablation", "--out", B_ABL],
                                         "3a build ablation bundle")
        times["3b build semtrace"] = run([os.path.join(off, "bundle.py"), "build", "--plan", "semtrace", "--out", B_SEM],
                                         "3b build SemTrace bundle")
    for b in (B_ABL, B_SEM):
        times[f"4 dry-run {os.path.basename(b)}"] = run([os.path.join(off, "run_bundle.py"), "--bundle", b, "--dry-run"],
                                                        f"4 dry-run {b}")
    for b, name, effects in MOCKS:
        out = os.path.join(b, "mock", f"mock_{name}.jsonl")
        eff = [x for e in effects for x in ("--effect", e)]
        base = ["--base", "0.7"] if b == B_SEM else []
        run([os.path.join(off, "bundle.py"), "mock", "--bundle", b, "--name", name, "--out", out, *base, *eff],
            f"5 mock '{name}' on {os.path.basename(b)}")
        times[f"5 mock {name}"] = run([os.path.join(off, "bundle.py"), "analyze", "--bundle", b, "--results", out],
                                      f"5 analyze mock '{name}'")
    print("\nALL OFFLINE STEPS OK  " + "  ".join(f"{k}: {v:.0f}s" for k, v in times.items()))


if __name__ == "__main__":
    main()
