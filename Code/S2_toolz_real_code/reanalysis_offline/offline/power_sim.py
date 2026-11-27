"""Power / minimum-detectable-effect simulation for the current and the planned designs.

No model, no API: item difficulty comes from the corrected main runs (results/main_*.jsonl).
Each item i has a logit theta_i = logit((correct + .5) / (cells + 1)) over its context cells.
A true position effect is injected on the logit scale: P(correct | middle) = expit(theta_i - beta).
Because most items sit near the ceiling, the same beta gives a small effect in percentage points;
this script makes that visible.

  py -3 reference-materials/hieu/offline/power_sim.py [--sims 1000]

Scenarios
  S1 current main design   40 items per k, 2 models x 3 lengths, 1 run (what was run on 11-12/11)
  S2 ablation k1           176 k1 items, 1 model, 16k: uniform effect, or an effect confined to the
                           ~18% "tail-like" items (as in the old harness); reruns vs filler seeds
  S3 difficulty band       items with mean accuracy ~0.7 instead of ~0.93 (ceiling removed)
  S4 TOST equivalence      probability of concluding "no effect larger than +-m pp" when beta = 0
  S5 SemTrace re-run       30 items per digit setting, 2 lengths, base accuracy ~0.7
Writes reference-materials/hieu/results/power.json.
"""
import argparse
import collections
import math
import os
import random
import statistics

from common import OUT, expit, load_new_main, logit, mcnemar_exact, rel, write_json

MODELS = ["DeepSeek-V4-Flash", "Qwen3.6-27B"]
LENGTHS = [4000, 16000, 32000]
LAYS = {"k1": ["start", "middle", "end"], "k3": ["cluster_start", "cluster_middle", "cluster_end", "spread"]}
PAIR = {"k1": ("start", "middle"), "k3": ("cluster_start", "cluster_middle")}
FLIP_PER_RERUN = 1 - math.sqrt(1 - 0.063)  # 6.3% of identical prompts change across 3 runs (A7)


def empirical_thetas():
    cell = load_new_main()
    sc = collections.defaultdict(lambda: [0, 0])
    kof = {}
    for (m, it, lay, L), r in cell.items():
        k = "k1" if len(r["requested"]) == 1 else "k3"
        kof[it] = k
        if L and lay in LAYS[k]:
            sc[(m, it)][0] += int(bool(r["correct"]))
            sc[(m, it)][1] += 1
    th = {}
    for m in MODELS:
        for k in ("k1", "k3"):
            th[(m, k)] = [logit((s + .5) / (n + 1)) for (mm, it), (s, n) in sorted(sc.items()) if mm == m and kof[it] == k]
    return th


def beta_thetas(n, a, b, rng):
    return [logit(rng.betavariate(a, b)) for _ in range(n)]


def simulate(theta_sets, beta, cells=1, runs=1, rerun="identical", sims=1000, seed=0, n_items=None,
             subgroup=None, margins=(0.03, 0.05), per_cell=True):
    """theta_sets: list (one per model) of per-item logits; items are aligned across models.

    Returns expected effect (pp), power of the pooled test (per-item mean difference, two-sided
    z at .05, correct direction), mean per-cell exact-McNemar power, and TOST equivalence rates.
    subgroup = (fraction, beta_sub): only that fraction of items carries the effect beta_sub.
    """
    rng = random.Random(seed)
    base_n = len(theta_sets[0])
    n = n_items or base_n
    rej = cell_rej = cell_tot = 0
    eq = {m: 0 for m in margins}
    exp_pp = []
    for s in range(sims):
        idx = list(range(base_n)) if n == base_n else [rng.randrange(base_n) for _ in range(n)]
        eff = [beta] * n
        if subgroup:
            frac, bsub = subgroup
            eff = [bsub if rng.random() < frac else 0.0 for _ in range(n)]
        diffs = [0.0] * n
        cell_b = collections.Counter()
        cell_c = collections.Counter()
        for ti, th in enumerate(theta_sets):
            for j, i in enumerate(idx):
                pa, pb = expit(th[i]), expit(th[i] - eff[j])
                if s == 0:
                    exp_pp.append(pa - pb)
                for c in range(cells):
                    a_sum = b_sum = 0.0
                    a0 = rng.random() < pa
                    b0 = rng.random() < pb
                    for r in range(runs):
                        if r == 0:
                            a, b = a0, b0
                        elif rerun == "identical":  # same prompt: only API non-determinism
                            a = a0 if rng.random() >= FLIP_PER_RERUN else not a0
                            b = b0 if rng.random() >= FLIP_PER_RERUN else not b0
                        else:  # new filler seed: an independent context
                            a, b = rng.random() < pa, rng.random() < pb
                        a_sum += a
                        b_sum += b
                    d = (a_sum - b_sum) / runs
                    diffs[j] += d
                    if per_cell and runs == 1:
                        cell_b[(ti, c)] += int(a and not b)
                        cell_c[(ti, c)] += int(b and not a)
        diffs = [d / (len(theta_sets) * cells) for d in diffs]
        mean = sum(diffs) / n
        sd = statistics.pstdev(diffs) * math.sqrt(n / (n - 1)) if n > 1 else 0.0
        se = sd / math.sqrt(n) if sd > 0 else 0.0
        if se > 0 and mean / se > 1.96:
            rej += 1
        for m in margins:
            if se == 0:
                eq[m] += int(abs(mean) < m)
            elif -m < mean - 1.645 * se and mean + 1.645 * se < m:
                eq[m] += 1
        if per_cell and runs == 1:
            for key in set(cell_b) | set(cell_c):
                cell_tot += 1
                b, c = cell_b[key], cell_c[key]
                if b > c and mcnemar_exact(b, c) < 0.05:
                    cell_rej += 1
    return {"expected_effect_pp": round(100 * statistics.mean(exp_pp), 2),
            "power_pooled": round(rej / sims, 3),
            "power_per_cell_mcnemar": round(cell_rej / cell_tot, 3) if cell_tot else None,
            **{f"P_equiv_pm{round(100 * m)}pp": round(eq[m] / sims, 3) for m in margins}}


def show(label, r):
    pc = r["power_per_cell_mcnemar"]
    print(f"  {label:58s} effect {r['expected_effect_pp']:6.2f}pp  pooled power {r['power_pooled']:.2f}"
          + (f"  per-cell {pc:.2f}" if pc is not None else "")
          + f"  P(equiv±3) {r['P_equiv_pm3pp']:.2f}  P(equiv±5) {r['P_equiv_pm5pp']:.2f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sims", type=int, default=1000)
    ap.add_argument("--out", default=os.path.join(OUT, "power.json"))
    args = ap.parse_args()
    S = args.sims
    th = empirical_thetas()
    rep = {"flip_per_rerun": round(FLIP_PER_RERUN, 4), "sims": S}
    betas = [0.0, 0.5, 1.0, 1.5, 2.0]

    print("S1 CURRENT MAIN DESIGN (40 items per k, 2 models x 3 lengths, 1 run)")
    rep["S1"] = {}
    for k in ("k1", "k3"):
        mean_acc = statistics.mean(expit(t) for m in MODELS for t in th[(m, k)])
        print(f"  {k}: mean item accuracy {mean_acc:.3f}")
        for b in betas:
            r = simulate([th[(m, k)] for m in MODELS], b, cells=3, sims=S, seed=1)
            rep["S1"][f"{k}|beta={b}"] = r
            show(f"{k} beta={b}", r)

    print("\nS2 ABLATION k1 (176 items resampled from DeepSeek k1 difficulty, 1 model, 16k)")
    rep["S2"] = {}
    ds = [th[("DeepSeek-V4-Flash", "k1")]]
    for b in betas:
        r = simulate(ds, b, n_items=176, sims=S, seed=2)
        rep["S2"][f"uniform|beta={b}"] = r
        show(f"uniform beta={b}", r)
    # old harness: tail items start 80/90 correct -> middle 43/90 => beta ~ logit(.89)-logit(.48)
    bsub = logit(80 / 90) - logit(43 / 90)
    r = simulate(ds, 0.0, n_items=176, subgroup=(31 / 176, bsub), sims=S, seed=3)
    rep["S2"]["subgroup_tail_like"] = {**r, "beta_sub": round(bsub, 2), "fraction": round(31 / 176, 3)}
    show(f"effect only on ~18% tail-like items (beta_sub={bsub:.2f})", r)
    r = simulate(ds, bsub, n_items=31, sims=S, seed=4)
    rep["S2"]["subgroup_alone_n31"] = r
    show(f"tail-like items analysed alone (n=31, beta={bsub:.2f})", r)
    for b in (0.5, 1.0):
        for mode in ("identical", "seeds"):
            r = simulate(ds, b, n_items=176, runs=3, rerun=mode, sims=S, seed=5, per_cell=False)
            rep["S2"][f"3runs_{mode}|beta={b}"] = r
            show(f"beta={b}, 3 runs ({'identical prompt' if mode == 'identical' else '3 filler seeds'})", r)

    print("\nS3 DIFFICULTY BAND (item accuracy ~ Beta(3.5,1.5), mean 0.70; 1 model, 1 length)")
    rep["S3"] = {}
    rng = random.Random(9)
    band = [beta_thetas(176, 3.5, 1.5, rng)]
    for n in (80, 176):
        for b in (0.25, 0.5, 1.0):
            r = simulate([band[0][:n]], b, sims=S, seed=6)
            rep["S3"][f"n={n}|beta={b}"] = r
            show(f"band n={n} beta={b}", r)

    print("\nS4 TOST EQUIVALENCE (true beta = 0): how often the 90% CI falls inside +-m pp")
    rep["S4"] = {}
    for label, sets, cells, n, runs, mode in [
            ("current pooled: 80 items x 2 models x 3 lengths", [th[(m, "k1")] + th[(m, "k3")] for m in MODELS], 3, None, 1, "identical"),
            ("ablation: 176 items x 1 model x 1 length", ds, 1, 176, 1, "identical"),
            ("ablation: 176 items x 3 filler seeds", ds, 1, 176, 3, "seeds")]:
        r = simulate(sets, 0.0, cells=cells, n_items=n, runs=runs, rerun=mode, sims=S, seed=7, per_cell=False)
        rep["S4"][label] = r
        show(label, r)

    print("\nS5 SEMTRACE RE-RUN (30 items per digit setting, base accuracy ~0.70, 2 lengths, 1 model)")
    rep["S5"] = {}
    st = [beta_thetas(30, 7, 3, random.Random(11))]
    for b in (0.5, 1.0, 2.0):
        r = simulate(st, b, cells=2, sims=S, seed=8)
        rep["S5"][f"beta={b}"] = r
        show(f"semtrace beta={b}", r)

    write_json(args.out, rep)
    print(f"\nwritten: {rel(args.out)}")


if __name__ == "__main__":
    main()
