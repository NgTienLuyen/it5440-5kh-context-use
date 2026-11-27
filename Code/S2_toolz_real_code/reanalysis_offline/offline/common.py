"""Shared helpers for the offline (no-LLM) evaluation suite. Standard library only.

Everything in reference-materials/hieu/offline/ runs without a model or an API key, except run_bundle.py
without --dry-run (that one is meant for the machine that has LLM_BASE_URL / LLM_API_KEY).
"""
import ast
import json
import math
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))  # .../reference-materials/hieu/offline
HIEU = os.path.dirname(HERE)                        # .../reference-materials/hieu


def _find_root(start):
    """Project root = first parent that contains experiments/build_contexts.py."""
    d = start
    while True:
        if os.path.exists(os.path.join(d, "experiments", "build_contexts.py")):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            sys.exit("cannot find the project root (a folder with experiments/build_contexts.py)")
        d = parent


ROOT = _find_root(HERE)
EXP = os.path.join(ROOT, "experiments")   # read-only inputs: pipeline code, data, results
RES = os.path.join(EXP, "results")
DATA = os.path.join(EXP, "data")
OUT = os.path.join(HIEU, "results")       # every output of this suite stays under reference-materials/hieu
BUNDLES = os.path.join(HIEU, "bundles")
sys.dont_write_bytecode = True            # importing experiments/*.py must not create files there
sys.path.insert(0, EXP)  # build_contexts, run_eval, compare_pilot


# ------------------------------------------------------------------ io
def rel(path):
    """Path relative to the cwd when possible (relpath fails across Windows drives)."""
    try:
        return os.path.relpath(path)
    except ValueError:
        return os.path.abspath(path)


def load_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def write_jsonl(path, recs):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


# ------------------------------------------------------------------ stats
def expit(x):
    return 1 / (1 + math.exp(-x))


def logit(p):
    p = min(max(p, 1e-9), 1 - 1e-9)
    return math.log(p / (1 - p))


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def mcnemar_exact(b, c):
    """Two-sided exact McNemar (binomial test on the discordant pairs b vs c)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def _boot_means(xs, B, seed):
    rng = random.Random(seed)
    n = len(xs)
    return sorted(sum(rng.choices(xs, k=n)) / n for _ in range(B))


def _q(sorted_xs, a):
    return sorted_xs[min(len(sorted_xs) - 1, max(0, int(a * len(sorted_xs))))]


def signflip_p(xs, P=5000, seed=2):
    """Two-sided sign-flip permutation test of mean(xs) == 0 (paired differences)."""
    n = len(xs)
    obs = abs(sum(xs) / n)
    if obs == 0:
        return 1.0
    rng = random.Random(seed)
    hits = 0
    for _ in range(P):
        s = 0.0
        for x in xs:
            s += x if rng.random() < 0.5 else -x
        if abs(s / n) >= obs - 1e-12:
            hits += 1
    return (hits + 1) / (P + 1)


def contrast(xs, margin=0.05, B=10000, seed=1, perm=True):
    """Summary of per-item paired differences (values in [-1, 1]).

    est / 95% CI (cluster bootstrap over items) / sign-flip p / TOST equivalence:
    equivalent at alpha=.05 when the 90% CI lies inside (-margin, +margin).
    """
    if not xs:
        return None
    est = sum(xs) / len(xs)
    bm = _boot_means(xs, B, seed)
    lo95, hi95, lo90, hi90 = _q(bm, .025), _q(bm, .975), _q(bm, .05), _q(bm, .95)
    return {"n_items": len(xs), "est_pp": round(100 * est, 2),
            "ci95_pp": [round(100 * lo95, 2), round(100 * hi95, 2)],
            "ci90_pp": [round(100 * lo90, 2), round(100 * hi90, 2)],
            "p_perm": round(signflip_p(xs, seed=seed + 1), 4) if perm else None,
            "tost_margin_pp": round(100 * margin, 2),
            "equivalent": bool(-margin < lo90 and hi90 < margin),
            "min_equiv_margin_pp": round(100 * max(abs(lo90), abs(hi90)), 2)}


def fmt_contrast(c):
    if not c:
        return "n/a"
    eq = "EQUIV" if c["equivalent"] else "     "
    p = f"p={c['p_perm']:.4f}" if c.get("p_perm") is not None else ""
    return (f"{c['est_pp']:+6.2f}pp  95%CI [{c['ci95_pp'][0]:+6.2f}, {c['ci95_pp'][1]:+6.2f}]  {p:9s} "
            f"n={c['n_items']:3d}  TOST±{c['tost_margin_pp']:.0f}: {eq} (min margin {c['min_equiv_margin_pp']:.1f})")


# ------------------------------------------------------------------ scoring / error taxonomy
SETUP_XS = re.compile(r"^xs = (\[.*\])\s*$")
EXPR_SLICE = re.compile(r"^list\((fn_\d+)\((\d+), xs\)\)$")
SLICE_FAMILY = ("take", "drop", "tail")


def fn_name(uid):
    """Original library name of a unit uid ('toolz/itertoolz.py::tail' -> 'tail')."""
    return uid.split("::")[-1]


def slice_candidates(item):
    """For `xs = [...]; list(fn(n, xs))` items: what take / drop / tail would return."""
    m = SETUP_XS.match(item["setup"].strip())
    e = EXPR_SLICE.match(item["expr"].strip())
    if not (m and e):
        return None
    xs, n = ast.literal_eval(m.group(1)), int(e.group(2))
    return {"take": xs[:n], "drop": xs[n:], "tail": xs[-n:]}  # tail mirrors toolz: seq[-n:]


def classify_error(item, pred):
    """'correct' | 'as_<sibling>' | 'other' | 'unparsable' | None (not a slice-family item)."""
    if len(item["core_fragments"]) != 1:
        return None
    fn = fn_name(item["core_fragments"][0])
    cand = slice_candidates(item)
    if cand is None or fn not in cand:
        return None
    try:
        p = ast.literal_eval(pred)
    except Exception:
        return "unparsable"
    if p == cand[fn]:
        return "correct"
    for other in SLICE_FAMILY:
        if other != fn and p == cand[other] and cand[other] != cand[fn]:
            return "as_" + other
    return "other"


# ------------------------------------------------------------------ result loaders
def load_new_main():
    """Corrected harness (11/11 23:06 ->): {(model, item, layout, length): record}."""
    cell = {}
    for m in ("ds", "qw"):
        for L in ("0", "4k", "16k", "32k"):
            for r in load_jsonl(os.path.join(RES, f"main_{m}_{L}.jsonl")):
                if "error" not in r:
                    cell[(r["model"], r["item"], r["layout"], r["length"])] = r
    for r in load_jsonl(os.path.join(RES, "main_qw_16k_bf.jsonl")):  # backfill (already merged)
        if "error" not in r:
            cell[(r["model"], r["item"], r["layout"], r["length"])] = r
    return cell


def load_old_main():
    """Old harness (main16k_r1..r3, 11/11 21:43-22:22). Files r1/r2 contain duplicated keys
    (appended re-runs): the FIRST record per (item, task, layout) is kept."""
    reps, dup = {}, {}
    for i in (1, 2, 3):
        by = {}
        n_dup = 0
        for r in load_jsonl(os.path.join(RES, f"main16k_r{i}.jsonl")):
            key = (r["item"], r["task"], r["layout"])
            if key in by:
                n_dup += 1
                continue
            by[key] = r
        reps[i], dup[i] = by, n_dup
    return reps, dup


def load_items(name="toolz_final_clean"):
    return {it["id"]: it for it in load_jsonl(os.path.join(DATA, name + "_items.jsonl"))}
