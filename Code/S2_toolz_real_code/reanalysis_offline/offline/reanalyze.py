"""Re-analysis of results that already exist (no model, no API).

  py -3 reference-materials/hieu/offline/reanalyze.py            (Windows)
  .venv/bin/python reference-materials/hieu/offline/reanalyze.py (Mac/Linux)

Writes reference-materials/hieu/results/reanalysis.json and prints a readable report.

Sections
  A1 integrity      errors, thinking leaks, duplicate records, filler_hash invariance, token counts
  A2 cells          accuracy per model x length x layout, exact McNemar per cell
  A3 pooled         contrasts pooled over models x lengths, cluster bootstrap over items,
                    sign-flip permutation p, TOST equivalence (margin --margin pp)
  A4 recency        end-start per cell (recount of the "10/10 cells" claim)
  A5 oracle         oracle accuracy by k, context penalty, k x context interaction
  A6 ceiling        always/never-correct items, item diversity (functions per k)
  A7 old harness    main16k_r1..r3: filler composition, position contrasts, non-determinism
  A8 errors         sibling-substitution taxonomy (take/drop/tail) old vs new harness
"""
import argparse
import collections
import os
import statistics

from common import (OUT, RES, classify_error, contrast, fmt_contrast, fn_name, load_items, rel,
                    load_jsonl, load_new_main, load_old_main, mcnemar_exact, wilson, write_json)

MODELS = ["DeepSeek-V4-Flash", "Qwen3.6-27B"]
LENGTHS = [4000, 16000, 32000]
L1 = ["start", "middle", "end"]
L3 = ["cluster_start", "cluster_middle", "cluster_end", "spread"]
MID = {"k1": "middle", "k3": "cluster_middle"}
START = {"k1": "start", "k3": "cluster_start"}
END = {"k1": "end", "k3": "cluster_end"}


def kgroup(r):
    return "k1" if len(r["requested"]) == 1 else f"k{len(r['requested'])}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--margin", type=float, default=5.0, help="TOST equivalence margin in pp")
    ap.add_argument("--out", default=os.path.join(OUT, "reanalysis.json"))
    args = ap.parse_args()
    margin = args.margin / 100
    rep = {}
    items = load_items()

    # ------------------------------------------------------------ A1
    print("=" * 96 + "\nA1 INTEGRITY (corrected harness: main_{ds,qw}_{0,4k,16k,32k} + backfill)")
    cell = load_new_main()
    kof = {it: kgroup(r) for (m, it, lay, L), r in cell.items()}
    fh = collections.defaultdict(set)
    for (m, it, lay, L), r in cell.items():
        if L:
            fh[(m, it, L)].add(r.get("filler_hash"))
    itemsets = collections.defaultdict(set)
    for (m, it, lay, L) in cell:
        itemsets[(m, L)].add(it)
    tok = {}
    for m in MODELS:
        for L in LENGTHS:
            pts = [r["usage"]["prompt_tokens"] for (mm, it, lay, LL), r in cell.items() if mm == m and LL == L]
            tok[f"{m}|{L}"] = {"mean": round(statistics.mean(pts)), "min": min(pts), "max": max(pts)}
    a1 = {"records": len(cell),
          "thinking_leaked": sum(r.get("reasoning_chars", 0) > 0 for r in cell.values()),
          "no_ANSWER_line": sum("ANSWER:" not in r.get("output", "") for r in cell.values()),
          "filler_hash_violations": sum(len(v) > 1 for v in fh.values()),
          "item_x_length_x_model": len(fh),
          "same_items_all_cells": len({frozenset(s) for s in itemsets.values()}) == 1,
          "n_items": len(next(iter(itemsets.values()))),
          "prompt_tokens": tok}
    for k, v in a1.items():
        if k != "prompt_tokens":
            print(f"  {k}: {v}")
    for k, v in tok.items():
        print(f"  prompt_tokens {k}: {v}")
    rep["A1_integrity"] = a1

    acc = collections.defaultdict(dict)
    for (m, it, lay, L), r in cell.items():
        acc[(m, L, lay)][it] = int(bool(r["correct"]))

    # ------------------------------------------------------------ A2
    print("=" * 96 + "\nA2 CELLS: accuracy % (n=40 items per cell) and exact McNemar a-only/b-only p")
    a2 = {}
    for m in MODELS:
        for L in LENGTHS:
            row = {lay: round(100 * statistics.mean(acc[(m, L, lay)].values()), 1) for lay in L1 + L3}
            tests = {}
            for a, b in [("start", "middle"), ("end", "start"), ("end", "middle"),
                         ("cluster_start", "cluster_middle"), ("cluster_end", "cluster_start"),
                         ("cluster_end", "cluster_middle"), ("spread", "cluster_middle")]:
                da, db = acc[(m, L, a)], acc[(m, L, b)]
                its = sorted(set(da) & set(db))
                x = sum(da[i] and not db[i] for i in its)
                y = sum(db[i] and not da[i] for i in its)
                tests[f"{a}-{b}"] = {"a_only": x, "b_only": y, "p": round(mcnemar_exact(x, y), 3)}
            a2[f"{m}|{L}"] = {"acc": row, "mcnemar": tests}
            print(f"  {m[:8]:8s} {L:6d}  k1 " + " ".join(f"{row[l]:5.1f}" for l in L1)
                  + "  | k3 " + " ".join(f"{row[l]:5.1f}" for l in L3)
                  + "  | min p " + f"{min(t['p'] for t in tests.values()):.3f}")
    rep["A2_cells"] = a2

    # ------------------------------------------------------------ A3
    print("=" * 96 + f"\nA3 POOLED (2 models x 3 lengths; cluster bootstrap over items; TOST margin {args.margin:g}pp)")

    def per_item(pairs, ks, models=MODELS, lengths=LENGTHS):
        out = []
        for it in sorted(i for i in kof if kof[i] in ks):
            vals = []
            for m in models:
                for L in lengths:
                    for a, b in pairs(kof[it]):
                        if it in acc[(m, L, a)] and it in acc[(m, L, b)]:
                            vals.append(acc[(m, L, a)][it] - acc[(m, L, b)][it])
            if vals:
                out.append(sum(vals) / len(vals))
        return out

    specs = {
        "LITM D = edges - middle": (lambda k: [(START[k], MID[k]), (END[k], MID[k])], {"k1", "k3"}),
        "start - middle": (lambda k: [(START[k], MID[k])], {"k1", "k3"}),
        "end - start (recency)": (lambda k: [(END[k], START[k])], {"k1", "k3"}),
        "end - middle": (lambda k: [(END[k], MID[k])], {"k1", "k3"}),
        "k1 end - start": (lambda k: [(END[k], START[k])], {"k1"}),
        "k3 cluster_end - cluster_start": (lambda k: [(END[k], START[k])], {"k3"}),
        "k3 spread - cluster_middle": (lambda k: [("spread", "cluster_middle")], {"k3"}),
    }
    a3 = {}
    for name, (pairs, ks) in specs.items():
        c = contrast(per_item(pairs, ks), margin)
        a3[name] = {"both_models": c}
        print(f"  {name:32s} {fmt_contrast(c)}")
        for m in MODELS:
            cm = contrast(per_item(pairs, ks, models=[m]), margin)
            a3[name][m] = cm
            if name.startswith("LITM") or name.startswith("end - start"):
                print(f"    [{m[:8]}] {'':22s} {fmt_contrast(cm)}")
    rep["A3_pooled"] = a3

    # ------------------------------------------------------------ A4
    print("=" * 96 + "\nA4 RECENCY recount: end - start per cell (pp)")
    cells = []
    for m in MODELS:
        for L in LENGTHS:
            for k in ("k1", "k3"):
                its = [i for i in kof if kof[i] == k]
                d = 100 * statistics.mean(acc[(m, L, END[k])][i] - acc[(m, L, START[k])][i] for i in its)
                cells.append({"model": m, "length": L, "k": k, "end_minus_start_pp": round(d, 1)})
    ds = [c["end_minus_start_pp"] for c in cells]
    a4 = {"cells": cells, "n_cells": len(ds), "positive": sum(d > 0 for d in ds),
          "ties": sum(d == 0 for d in ds), "negative": sum(d < 0 for d in ds),
          "mean_all_cells_pp": round(statistics.mean(ds), 2),
          "mean_positive_cells_pp": round(statistics.mean([d for d in ds if d > 0]), 2)}
    print("  " + " ".join(f"{c['model'][:2]}/{c['length']//1000}k/{c['k']}:{c['end_minus_start_pp']:+.1f}" for c in cells))
    print(f"  cells {a4['n_cells']}: >0 {a4['positive']}, =0 {a4['ties']}, <0 {a4['negative']}; "
          f"mean (all) {a4['mean_all_cells_pp']:+.2f}pp, mean (>0 only) {a4['mean_positive_cells_pp']:+.2f}pp")
    rep["A4_recency_recount"] = a4

    # ------------------------------------------------------------ A5
    print("=" * 96 + "\nA5 ORACLE by k and context penalty (oracle - mean over context cells)")
    a5 = {}
    for m in MODELS:
        for k, lays in (("k1", L1), ("k3", L3)):
            its = [i for i in kof if kof[i] == k]
            o = [acc[(m, 0, "oracle")][i] for i in its]
            c = statistics.mean(acc[(m, L, l)][i] for i in its for L in LENGTHS for l in lays)
            lo, hi = wilson(sum(o), len(o))
            a5[f"{m}|{k}"] = {"oracle_pct": round(100 * statistics.mean(o), 1),
                              "oracle_wilson95": [round(100 * lo, 1), round(100 * hi, 1)],
                              "context_pct": round(100 * c, 1),
                              "penalty_pp": round(100 * (statistics.mean(o) - c), 1)}
            v = a5[f"{m}|{k}"]
            print(f"  {m[:8]:8s} {k}: oracle {v['oracle_pct']:5.1f} {v['oracle_wilson95']}  context {v['context_pct']:5.1f}  penalty {v['penalty_pp']:+5.1f}pp")
    rep["A5_oracle"] = a5

    # ------------------------------------------------------------ A6
    print("=" * 96 + "\nA6 CEILING and ITEM DIVERSITY")
    a6 = {"ceiling": {}, "diversity": {}}
    for m in MODELS:
        for k, lays in (("k1", L1), ("k3", L3)):
            its = [i for i in kof if kof[i] == k]
            always = sum(all(acc[(m, L, l)][i] for L in LENGTHS for l in lays) for i in its)
            never = sum(not any(acc[(m, L, l)][i] for L in LENGTHS for l in lays) for i in its)
            a6["ceiling"][f"{m}|{k}"] = {"items": len(its), "always_correct": always, "never_correct": never,
                                        "informative": len(its) - always - never}
            print(f"  {m[:8]:8s} {k}: always-correct {always}/{len(its)}, never-correct {never}/{len(its)}, "
                  f"informative {len(its) - always - never}")
    used = set(kof)
    for scope, ids in (("all_304", set(items)), ("main_run_80", used)):
        for k in (1, 3):
            sel = [items[i] for i in ids if items[i]["k_core"] == k]
            if k == 1:
                cnt = collections.Counter(fn_name(it["core_fragments"][0]) for it in sel)
            else:
                cnt = collections.Counter(tuple(sorted(fn_name(f) for f in it["core_fragments"])) for it in sel)
            top4 = sum(v for _, v in cnt.most_common(4))
            a6["diversity"][f"{scope}|k{k}"] = {"items": len(sel), "distinct": len(cnt),
                                               "top4_share": round(top4 / max(1, len(sel)), 3),
                                               "top": [[str(a), b] for a, b in cnt.most_common(6)]}
            print(f"  {scope:11s} k{k}: {len(sel)} items, {len(cnt)} distinct {'functions' if k == 1 else 'fragment-sets'}, "
                  f"top-4 share {top4 / max(1, len(sel)):.1%}; top: {cnt.most_common(4)}")
    src = collections.Counter(it["source"] for it in items.values())
    a6["source"] = dict(src)
    print(f"  item source: {dict(src)}")
    rep["A6_ceiling_diversity"] = a6

    # ------------------------------------------------------------ A7
    print("=" * 96 + "\nA7 OLD HARNESS main16k_r1..r3 (DeepSeek, 16k, 304 items; identical prompts across reps)")
    reps, dup = load_old_main()
    k_all = set(reps[1]) & set(reps[2]) & set(reps[3])
    same_prompt = sum(len({(reps[i][k]["est_tokens"], reps[i][k]["n_filler_lib"], reps[i][k]["n_filler_ext"])
                           for i in (1, 2, 3)}) == 1 for k in k_all)
    comp_old = [(r["n_filler_lib"], r["n_filler_ext"]) for r in reps[1].values()]
    comp_new = [(r["n_filler_lib"], r["n_filler_ext"]) for (m, it, lay, L), r in cell.items() if L == 16000]
    share = lambda c: statistics.mean(a for a, b in c) / (statistics.mean(a for a, b in c) + statistics.mean(b for a, b in c))
    per_item_layouts = collections.defaultdict(set)
    for (it, t, lay), r in reps[1].items():
        if t == "semantic":
            per_item_layouts[it].add((r["n_filler_lib"], r["n_filler_ext"], r["est_tokens"]))
    a7 = {"duplicate_records_dropped": dup, "keys_in_all_reps": len(k_all),
          "identical_prompt_signature_across_reps": same_prompt,
          "items_with_layout_dependent_filler": sum(len(v) > 1 for v in per_item_layouts.values()),
          "lib_unit_share_old_16k": round(share(comp_old), 3),
          "lib_unit_share_new_16k": round(share(comp_new), 3)}
    for k, v in a7.items():
        print(f"  {k}: {v}")

    def old_item(task, lay):
        return {it: statistics.mean(int(bool(reps[i][(it, t, l)]["correct"])) for i in (1, 2, 3))
                for (it, t, l) in k_all if t == task and l == lay}

    a7["contrasts"] = {}
    for task, a, b in [("semantic", "start", "middle"), ("semantic", "end", "start"), ("semantic", "end", "middle"),
                       ("semantic", "cluster_start", "cluster_middle"), ("semantic", "cluster_end", "cluster_start"),
                       ("semantic", "spread", "cluster_middle"), ("rtt", "cluster_start", "cluster_middle"),
                       ("rtt", "spread", "cluster_middle")]:
        da, db = old_item(task, a), old_item(task, b)
        xs = [da[i] - db[i] for i in sorted(set(da) & set(db))]
        c = contrast(xs, margin)
        a7["contrasts"][f"{task}:{a}-{b}"] = c
        print(f"  {task:8s} {a:14s} - {b:14s} {fmt_contrast(c)}")
    a7["nondeterminism"] = {}
    for task in ("semantic", "rtt"):
        ks = [k for k in k_all if k[1] == task]
        flips = sum(len({bool(reps[i][k]["correct"]) for i in (1, 2, 3)}) > 1 for k in ks)
        outs = sum(len({reps[i][k]["output"].strip() for i in (1, 2, 3)}) > 1 for k in ks)
        a7["nondeterminism"][task] = {"prompts": len(ks), "correctness_flips_3reps": flips,
                                      "flip_rate": round(flips / len(ks), 4), "raw_output_differs": outs}
        print(f"  non-determinism {task}: {flips}/{len(ks)} prompts change correctness across 3 identical runs "
              f"({flips / len(ks):.1%}); raw output differs {outs}")
    rep["A7_old_harness"] = a7

    # ------------------------------------------------------------ A8
    print("=" * 96 + "\nA8 ERROR TAXONOMY on take/drop/tail items (as_X = answered with sibling X's semantics)")
    a8 = {}

    def taxo(recs, label):
        tab = collections.defaultdict(collections.Counter)
        for r in recs:
            c = classify_error(items[r["item"]], r.get("pred", ""))
            if c:
                tab[f"{fn_name(r['requested'][0])}|{r['layout']}"][c] += 1
        a8[label] = {k: dict(v) for k, v in sorted(tab.items())}
        print(f"  {label}")
        for k in sorted(tab):
            t = tab[k]
            wrong = sum(v for kk, v in t.items() if kk != "correct")
            print(f"    {k:14s} n={sum(t.values()):4d} wrong={wrong:3d}  " +
                  ", ".join(f"{kk}={v}" for kk, v in sorted(t.items()) if kk != "correct"))

    old_recs = [reps[i][k] for i in (1, 2, 3) for k in k_all if k[1] == "semantic" and k[2] in L1]
    taxo(old_recs, "old harness (DeepSeek 16k, 3 reps)")
    for m in MODELS:
        taxo([r for (mm, it, lay, L), r in cell.items() if mm == m and L and lay in L1], f"new harness {m} (4k/16k/32k)")
    rep["A8_error_taxonomy"] = a8

    write_json(args.out, rep)
    print("=" * 96 + f"\nwritten: {rel(args.out)}")


if __name__ == "__main__":
    main()
