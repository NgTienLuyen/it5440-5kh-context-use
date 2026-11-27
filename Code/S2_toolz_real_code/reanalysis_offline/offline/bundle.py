"""Frozen prompt bundles: build them offline, run them elsewhere, analyse them offline.

  build    make every prompt of an experiment on THIS machine (no model needed), store it as
           (ordered unit uids + question) plus a snapshot of every unit's source, and self-test it
  mock     answer a bundle with a simulated model (known, injected effects) to test the pipeline
  analyze  position / condition contrasts for a results file (real or mock)

Running the prompts needs an API: run_bundle.py on the machine that has LLM_BASE_URL/LLM_API_KEY.

Plans
  ablation  176 k1 items of toolz_final_clean, 16k, start/middle/end, conditions:
              mixed      current harness (layout-independent, ~25% library units, random siblings)
              libblock   old-like haystack: ALL library units first (one block), then stdlib
              nosib      mixed, but every "sibling" of the needle removed from the filler
              sib_before nosib + the sibling block placed immediately BEFORE the needle
              sib_after  nosib + the sibling block placed immediately AFTER the needle
            nosib / sib_before / sib_after share the same filler (minimal pairs).
            Siblings = library units most similar to the needle by static token similarity
            (difflib ratio on normalised token streams, same signature first, ratio >= 0.5, top 3).
  semtrace  SemTrace items (compare_pilot.py generator, seed 11, digits 2 and 4, 30 each) under
            mixed and libblock, lengths 0 (oracle) / 16k / 32k, start/middle/end.

  py -3 reference-materials/hieu/offline/bundle.py build --plan ablation --out reference-materials/hieu/bundles/ablation_k1_16k
  py -3 reference-materials/hieu/offline/bundle.py mock --bundle reference-materials/hieu/bundles/ablation_k1_16k \
        --effect "condition=sib_before:-1.5" --out reference-materials/hieu/bundles/ablation_k1_16k/mock.jsonl
  py -3 reference-materials/hieu/offline/bundle.py analyze --bundle reference-materials/hieu/bundles/ablation_k1_16k \
        --results reference-materials/hieu/bundles/ablation_k1_16k/mock.jsonl
"""
import argparse
import collections
import difflib
import hashlib
import io
import json
import keyword
import os
import random
import sys
import time
import tokenize
import ast

from common import (DATA, ROOT, classify_error, contrast, expit, fmt_contrast, fn_name, load_jsonl, logit, rel,
                    slice_candidates, write_json, write_jsonl)
from build_contexts import (CHARS_PER_TOKEN, INTRO, LAYOUTS_K1, LAYOUTS_KN, Q_RTT, Q_SEMANTIC,
                            ContextBuilder, layouts_for, name_list, names_in, render)

SIB_CONDITIONS = ("nosib", "sib_before", "sib_after")
PLANS = {
    "ablation": {"data": "toolz_final_clean", "k": [1], "lengths": [16000],
                 "conditions": ["mixed", "libblock", "nosib", "sib_before", "sib_after"]},
    "semtrace": {"lengths": [0, 16000, 32000], "conditions": ["mixed", "libblock"]},
}


# ------------------------------------------------------------------ siblings (static similarity)
def _tokens(src, selfname, lib_names):
    out = []
    for t in tokenize.generate_tokens(io.StringIO(src).readline):
        if t.type in (tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT,
                      tokenize.COMMENT, tokenize.ENDMARKER):
            continue
        s = t.string
        if t.type == tokenize.NAME and s == selfname:
            s = "<SELF>"
        elif t.type == tokenize.NAME and s in lib_names:
            s = "<LIB>"
        elif t.type == tokenize.NUMBER:
            s = "<NUM>"
        elif t.type == tokenize.STRING:
            s = "<STR>"
        out.append(s)
    return out


def _signature(src):
    node = ast.parse(src).body[0]
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return tuple(a.arg for a in node.args.args)
    return ("<class>",)


def sibling_family(uid, units, top=3, min_sim=0.5):
    """Most similar other library units to `uid` (same signature ranked first)."""
    lib = {v: u for v, u in units.items() if not v.startswith("semtrace/")}
    names = {u["name"] for u in lib.values()}
    me = _tokens(units[uid]["source"], units[uid]["name"], names)
    sig = _signature(units[uid]["source"])
    cands = []
    for v, u in lib.items():
        if v == uid:
            continue
        r = difflib.SequenceMatcher(None, me, _tokens(u["source"], u["name"], names), autojunk=False).ratio()
        if r >= min_sim:
            cands.append((_signature(u["source"]) == sig, r, v))
    cands.sort(key=lambda t: (-t[0], -t[1], t[2]))
    return [{"uid": v, "sim": round(r, 3), "same_sig": s} for s, r, v in cands[:top]]


# ------------------------------------------------------------------ prompt (re)construction
def prompt_from(job, snapshot):
    return INTRO.format(ctx="".join(render(snapshot[uid]) for uid in job["seq"])) + job["question"]


def sha1(s):
    return hashlib.sha1(s.encode("utf-8")).hexdigest()


def load_bundle(path, with_seq=True):
    man = json.load(open(os.path.join(path, "manifest.json"), encoding="utf-8"))
    snap = json.load(open(os.path.join(path, "units_snapshot.json"), encoding="utf-8")) if with_seq else None
    jobs = load_jsonl(os.path.join(path, "jobs.jsonl"))
    return man, snap, jobs


class BundleBuilder:
    def __init__(self, units_path, filler_seed=0, lib="toolz"):
        self.cb = ContextBuilder(units_path, lib)
        self.units = self.cb.units  # shared with self.cb (semtrace units are added temporarily)
        self.extra = self.cb.extra
        self.seed = filler_seed
        self._sib = {}

    def siblings(self, item):
        if item["k_core"] != 1 or item["core_fragments"][0].startswith("semtrace/"):
            return []
        uid = item["core_fragments"][0]
        if uid not in self._sib:
            self._sib[uid] = sibling_family(uid, self.units)
        used = names_in(item["setup"] + "\n" + item["expr"])
        return [s for s in self._sib[uid] if self.units[s["uid"]]["name"] not in used]

    @staticmethod
    def _greedy(pool, budget):  # identical rule to ContextBuilder._filler
        filler, size = [], 0
        for u in pool:
            r = len(render(u))
            if size + r > budget:
                continue
            filler.append(u)
            size += r
            if budget - size < 200:
                break
        return filler, size

    def filler(self, item, length, ref_len, composition, exclude=frozenset()):
        frag_ids = set(item["core_fragments"])
        used = names_in(item["setup"] + "\n" + item["expr"])
        lib = [u for uid, u in self.units.items() if uid not in frag_ids and uid not in exclude]
        ext = [u for u in self.extra if u["name"] not in used]
        budget = 0 if length == 0 else int(length * CHARS_PER_TOKEN) - ref_len
        if composition == "mixed":  # == ContextBuilder._filler (layout-independent seed)
            pool = lib + ext
            pool.sort(key=lambda u: u["uid"])
            random.Random(f"{item['id']}|filler|{self.seed}").shuffle(pool)
            return self._greedy(pool, budget)[0]
        if composition == "libblock":  # old-like: every library unit first, then stdlib
            libp = sorted(lib, key=lambda u: u["uid"])
            random.Random(f"{item['id']}|libblock|{self.seed}").shuffle(libp)
            extp = sorted(ext, key=lambda u: u["uid"])
            random.Random(f"{item['id']}|extblock|{self.seed}").shuffle(extp)
            a, sa = self._greedy(libp, budget)
            b, _ = self._greedy(extp, budget - sa)
            return a + b
        raise ValueError(composition)

    def build(self, item, layout, length, condition, plan):
        frags = [self.units[uid] for uid in item["core_fragments"]]
        random.Random(f"{item['id']}|frags|{self.seed}").shuffle(frags)  # same order in every layout
        names = name_list(frags)
        question = Q_SEMANTIC.format(setup=item["setup"], expr=item["expr"])
        sibs = self.siblings(item)
        sib_units = [self.units[s["uid"]] for s in sibs]
        is_sib = condition in SIB_CONDITIONS
        ref_q = Q_RTT.format(setup=item["setup"], expr=item["expr"], names=names)
        ref_len = len(INTRO) + len(ref_q) + sum(len(render(f)) for f in frags)
        if is_sib:
            ref_len += sum(len(render(u)) for u in sib_units)  # same filler for the 3 sib conditions
        excl = frozenset(u["uid"] for u in sib_units) if is_sib else frozenset()
        filler = self.filler(item, length, ref_len, "libblock" if condition == "libblock" else "mixed", excl)
        seq = list(filler)
        sizes = [len(render(u)) for u in seq]
        total = sum(sizes)

        def idx_at(frac):  # same rule as ContextBuilder.build
            cum, best, best_d = 0, 0, frac * total
            for i, sz in enumerate(sizes, 1):
                cum += sz
                d = abs(cum - frac * total)
                if d < best_d:
                    best, best_d = i, d
            return best

        lay = layouts_for(item)[0] if length == 0 else layout
        if lay in LAYOUTS_K1:
            block = [frags[0]]
            if condition == "sib_before":
                block = list(reversed(sib_units)) + block  # most similar sibling right before
            elif condition == "sib_after":
                block = block + sib_units
            targets = [(idx_at(LAYOUTS_K1[lay][0]), block)]
        elif LAYOUTS_KN[lay] == "spread":
            k = len(frags)
            targets = [(idx_at((i + 0.5) / k), [f]) for i, f in enumerate(frags)]
        else:
            targets = [(idx_at(float(LAYOUTS_KN[lay][1:])), frags)]
        for pos, fs in sorted(targets, key=lambda t: -t[0]):
            seq[pos:pos] = fs
        ctx = "".join(render(u) for u in seq)
        prompt = INTRO.format(ctx=ctx) + question

        where, cur = {}, 0
        for i, u in enumerate(seq):
            where[u["uid"]] = (i, cur)
            cur += len(render(u))
        needle_i = where[item["core_fragments"][0]][0]
        sib_info = []
        for s in sibs:
            if s["uid"] in where:
                i, c = where[s["uid"]]
                sib_info.append({"uid": s["uid"], "fn": fn_name(s["uid"]), "sim": s["sim"],
                                 "offset": round(c / max(1, len(ctx)), 3), "before": i < needle_i,
                                 "dist_units": abs(i - needle_i)})
        label = "oracle" if length == 0 else layout
        return prompt, {
            "job_id": f"{plan}|s{self.seed}|{item['id']}|{condition}|{length}|{label}", "plan": plan,
            "filler_seed": self.seed,
            "item": item["id"], "k_core": item["k_core"], "source": item.get("source"),
            "fn": "+".join(sorted(fn_name(u) for u in item["core_fragments"])),
            "arm": item.get("arm", "toolz"), "digits": item.get("digits"),
            "condition": condition, "layout": label, "length": length, "task": "semantic",
            "setup": item["setup"], "expr": item["expr"], "answer": item["answer"],
            "question": question, "seq": [u["uid"] for u in seq],
            "est_tokens": round(len(prompt) / CHARS_PER_TOKEN),
            "fragment_offsets": {uid: round(where[uid][1] / max(1, len(ctx)), 3) for uid in item["core_fragments"]},
            "sibling_family": [s["uid"] for s in sibs], "siblings_in_context": sib_info,
            "n_sib_before": sum(s["before"] for s in sib_info),
            "n_sib_after": sum(not s["before"] for s in sib_info),
            "n_filler_lib": sum(1 for u in filler if not u["file"].startswith("stdlib/")),
            "n_filler_ext": sum(1 for u in filler if u["file"].startswith("stdlib/")),
            "filler_hash": hashlib.md5("|".join(u["uid"] for u in filler).encode()).hexdigest()[:10],
            "prompt_sha1": sha1(prompt)}


# ------------------------------------------------------------------ build
def cmd_build(args):
    plan = PLANS[args.plan]
    lengths = [int(x) for x in args.lengths.split(",")] if args.lengths else plan["lengths"]
    conditions = args.conditions.split(",") if args.conditions else plan["conditions"]
    units_path = os.path.join(DATA, "toolz_final_clean_units.json")
    bb = BundleBuilder(units_path, args.filler_seed)
    if args.plan == "ablation":
        ks = [int(x) for x in args.k.split(",")] if args.k else plan["k"]
        items = [it for it in load_jsonl(os.path.join(DATA, plan["data"] + "_items.jsonl")) if it["k_core"] in ks]
        extra_units = {}
    else:
        from compare_pilot import semtrace_item
        items, extra_units = [], {}
        for d in (2, 4):
            for i in range(args.n_semtrace):
                it, unit = semtrace_item(i, d, args.semtrace_seed)
                it["arm"] = f"semtrace{d}"
                items.append(it)
                extra_units[it["id"]] = unit
    if args.limit:
        items = items[:args.limit]

    jobs, prompts, snapshot = [], {}, {}
    skipped = collections.Counter()
    mixed_mismatch = 0
    t0 = time.time()
    for it in items:
        unit = extra_units.get(it["id"])
        if unit:
            bb.units[unit["uid"]] = unit
        has_sib = bool(bb.siblings(it))
        for length in lengths:
            for cond in (["mixed"] if length == 0 else conditions):
                if cond in SIB_CONDITIONS and (it["k_core"] != 1 or not has_sib):
                    skipped[f"{cond}:no_sibling_or_k>1"] += 1
                    continue
                lays = ["oracle"] if length == 0 else layouts_for(it)
                for lay in lays:
                    prompt, job = bb.build(it, lay, length, cond, args.plan)
                    if length == 0:
                        job["condition"] = "oracle"
                        job["job_id"] = f"{args.plan}|s{args.filler_seed}|{it['id']}|oracle|0|oracle"
                    if cond == "mixed":  # must equal the current harness exactly
                        ref = bb.cb.build(it, layouts_for(it)[0] if length == 0 else lay, length, "semantic",
                                          seed=args.filler_seed)["prompt"]
                        mixed_mismatch += int(ref != prompt)
                    for uid in job["seq"]:
                        if uid not in snapshot:
                            u = bb.units.get(uid) or next(x for x in bb.extra if x["uid"] == uid)
                            snapshot[uid] = {"uid": uid, "file": u["file"], "name": u["name"], "source": u["source"]}
                    prompts[job["job_id"]] = prompt
                    jobs.append(job)
        if unit:
            del bb.units[unit["uid"]]
            bb.cb._fcache.clear()

    # ------------------------------------------------ self-tests
    tests = collections.OrderedDict()
    tests["n_jobs"] = len(jobs)
    tests["unique_job_ids"] = len({j["job_id"] for j in jobs}) == len(jobs)
    tests["prompt_rebuild_ok"] = sum(sha1(prompt_from(j, snapshot)) == j["prompt_sha1"] for j in jobs)
    tests["mixed_equals_current_harness_mismatches"] = mixed_mismatch
    fh = collections.defaultdict(set)
    for j in jobs:
        if j["length"]:
            fh[(j["item"], j["condition"], j["length"])].add(j["filler_hash"])
    tests["filler_identical_across_layouts_violations"] = sum(len(v) > 1 for v in fh.values())
    mp = collections.defaultdict(set)
    for j in jobs:
        if j["condition"] in SIB_CONDITIONS:
            mp[(j["item"], j["length"], j["layout"])].add(j["filler_hash"])
    tests["sib_minimal_pair_violations"] = sum(len(v) > 1 for v in mp.values())
    bad_sib = 0
    for j in jobs:
        fam = set(j["sibling_family"])
        if j["condition"] == "nosib" and fam & set(j["seq"]):
            bad_sib += 1
        if j["condition"] in ("sib_before", "sib_after"):
            i = j["seq"].index(next(iter(j["fragment_offsets"])))
            nb = len(fam)
            near = j["seq"][i - nb:i] if j["condition"] == "sib_before" else j["seq"][i + 1:i + 1 + nb]
            bad_sib += int(set(near) != fam)
    tests["sibling_placement_violations"] = bad_sib
    dup_names = dup_stdlib = 0  # a duplicated LIBRARY/needle name would make the gold answer wrong
    for j in jobs:
        cnt = collections.Counter(snapshot[u]["name"] for u in j["seq"])
        dups = {n for n, k in cnt.items() if k > 1}
        if dups:
            critical = any(not snapshot[u]["file"].startswith("stdlib/") for u in j["seq"]
                           if snapshot[u]["name"] in dups)
            dup_names += int(critical)
            dup_stdlib += int(not critical)
    tests["jobs_with_duplicate_library_names"] = dup_names
    tests["jobs_with_duplicate_stdlib_names_only (harmless, also in current harness)"] = dup_stdlib
    ratio = collections.defaultdict(list)
    for j in jobs:
        if j["length"]:
            ratio[j["length"]].append(j["est_tokens"] / j["length"])
    tests["est_tokens_over_target"] = {L: [round(min(v), 3), round(sum(v) / len(v), 3), round(max(v), 3)]
                                       for L, v in sorted(ratio.items())}
    tests["skipped"] = dict(skipped)
    ok = (tests["unique_job_ids"] and tests["prompt_rebuild_ok"] == len(jobs) and mixed_mismatch == 0
          and tests["filler_identical_across_layouts_violations"] == 0
          and tests["sib_minimal_pair_violations"] == 0 and bad_sib == 0 and dup_names == 0)
    tests["ALL_OK"] = bool(ok)

    os.makedirs(args.out, exist_ok=True)
    write_jsonl(os.path.join(args.out, "jobs.jsonl"), jobs)
    write_json(os.path.join(args.out, "units_snapshot.json"), snapshot)
    counts = collections.Counter((j["condition"], j["length"], j["layout"]) for j in jobs)
    man = {"plan": args.plan, "created": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "built_with_python": sys.version.split()[0], "chars_per_token": CHARS_PER_TOKEN,
           "filler_seed": args.filler_seed, "lengths": lengths, "conditions": conditions,
           "n_items": len(items), "n_jobs": len(jobs),
           "est_input_tokens_total": sum(j["est_tokens"] for j in jobs),
           "jobs_per_cell": {f"{c}|{L}|{l}": n for (c, L, l), n in sorted(counts.items())},
           "command": " ".join(sys.argv), "self_tests": tests,
           "note": "Prompts are frozen: run_bundle.py rebuilds them from jobs.jsonl + units_snapshot.json "
                   "and checks prompt_sha1, so the API machine's own stdlib is never used."}
    write_json(os.path.join(args.out, "manifest.json"), man)
    print(f"plan {args.plan}: {len(items)} items, {len(jobs)} jobs, ~{man['est_input_tokens_total'] / 1e6:.1f}M input tokens "
          f"(estimated), built in {time.time() - t0:.0f}s -> {rel(args.out)}")
    for k, v in tests.items():
        print(f"  self-test {k}: {v}")
    if args.plan == "ablation":
        fam = collections.Counter()
        for j in jobs:
            if j["condition"] == "sib_before" and j["layout"] == "middle":
                fam[(j["fn"], tuple(fn_name(u) for u in j["sibling_family"]))] += 1
        print("  sibling families (needle -> siblings: items):")
        for (f, s), n in fam.most_common(12):
            print(f"    {f:12s} -> {', '.join(s):34s} {n}")
    if not ok:
        sys.exit("SELF-TEST FAILED: do not run this bundle")


# ------------------------------------------------------------------ mock
def _match(job, spec):
    for cond in spec.split("&"):
        k, v = cond.split("=")
        if k == "sib_before_any":
            val = str(int(job.get("n_sib_before", 0) > 0))
        else:
            val = str(job.get(k))
        if val != v:
            return False
    return True


def cmd_mock(args):
    from run_eval import same_value
    man, _, jobs = load_bundle(args.bundle, with_seq=False)
    effects = []
    for e in args.effect or []:
        spec, delta = e.rsplit(":", 1)
        effects.append((spec, float(delta)))
    out = []
    for j in jobs:
        rb = random.Random(f"base|{j['item']}|{args.seed}")
        base = rb.betavariate(args.base * args.conc, (1 - args.base) * args.conc)
        th = logit(base) + sum(d for spec, d in effects if _match(j, spec))
        ok = random.Random(f"{args.seed}|{j['job_id']}").random() < expit(th)
        ans = j["answer"]
        if not ok:
            ans = "None"
            cand = slice_candidates(j)
            before = [s["fn"] for s in j.get("siblings_in_context", []) if s["before"] and s["fn"] in (cand or {})]
            if cand and before:  # a sibling defined earlier "wins": answer with its semantics
                ans = repr(cand[before[0]])
        rec = {k: v for k, v in j.items() if k not in ("seq", "question")}
        rec.update(model=f"mock:{args.name}", output=f"ANSWER: {ans}", pred=ans,
                   correct=bool(same_value(ans, j["answer"])), usage={"prompt_tokens": j["est_tokens"]},
                   mock={"base": round(base, 3), "logit": round(th, 3), "effects": args.effect or []})
        out.append(rec)
    write_jsonl(args.out, out)
    print(f"mock '{args.name}': {len(out)} answers, accuracy {sum(r['correct'] for r in out) / len(out):.3f} -> {rel(args.out)}")


# ------------------------------------------------------------------ analyze
def cmd_analyze(args):
    margin = args.margin / 100
    jobs, plans = [], []
    for b in args.bundle:  # several bundles = several filler seeds of the same plan
        man, _, js = load_bundle(b, with_seq=False)
        jobs += js
        plans.append(f"{man['plan']}(seed {man.get('filler_seed', 0)})")
    jobmeta = {j["job_id"]: j for j in jobs}
    recs = []
    for path in args.results:
        for r in load_jsonl(path):
            if "error" not in r and r.get("job_id") in jobmeta:
                recs.append(r)
    seen = {}
    for r in recs:  # keep the last answer per job (resumed runs)
        seen[r["job_id"]] = r
    recs = list(seen.values())
    seeds = sorted({r.get("filler_seed", 0) for r in recs})
    rep = {"bundles": plans, "results": args.results, "n_answers": len(recs), "filler_seeds": seeds,
           "n_jobs": len(jobs), "model": sorted({r.get("model") for r in recs})}
    print(f"bundles {plans}: {len(recs)}/{len(jobs)} jobs answered; model {rep['model']}; "
          f"filler seeds {seeds} (item scores are averaged over seeds)")
    per = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in recs:
        per[(r["arm"], r["condition"], r["length"], r["layout"])][r["item"]].append(int(bool(r["correct"])))
    acc = {k: {i: sum(v) / len(v) for i, v in d.items()} for k, d in per.items()}
    arms = sorted({k[0] for k in acc})
    conds = [c for c in ("oracle", "mixed", "libblock", "nosib", "sib_before", "sib_after")
             if any(k[1] == c for k in acc)]
    lengths = sorted({k[2] for k in acc if k[2]})

    print("\naccuracy (%) by arm x condition x length x layout")
    rep["accuracy"] = {}
    for arm in arms:
        for c in conds:
            for L in ([0] if c == "oracle" else lengths):
                row = {l: acc.get((arm, c, L, l), {}) for l in (["oracle"] if c == "oracle" else ["start", "middle", "end"])}
                if not any(row.values()):
                    continue
                vals = {l: round(100 * sum(v.values()) / len(v), 1) for l, v in row.items() if v}
                rep["accuracy"][f"{arm}|{c}|{L}"] = vals
                print(f"  {arm:10s} {c:10s} {L:6d}  " + "  ".join(f"{l} {v:5.1f} (n={len(row[l])})" for l, v in vals.items()))

    def diffs(arm, c1, L1, l1, c2, L2, l2, keep=None):
        a, b = acc.get((arm, c1, L1, l1), {}), acc.get((arm, c2, L2, l2), {})
        its = sorted(set(a) & set(b))
        if keep:
            its = [i for i in its if keep(i)]
        return {i: a[i] - b[i] for i in its}

    def pooled(parts):
        """parts: list of {item: diff}; average per item over parts, then contrast()."""
        per = collections.defaultdict(list)
        for p in parts:
            for i, d in p.items():
                per[i].append(d)
        return contrast([sum(v) / len(v) for v in per.values()], margin)

    fn_of = {j["item"]: j["fn"] for j in jobs}
    groups = {"all": None,
              "slice_family(take/drop/tail)": lambda i: fn_of.get(i) in ("take", "drop", "tail"),
              "tail_only": lambda i: fn_of.get(i) == "tail"}
    rep["position"], rep["between"] = {}, {}
    print(f"\nposition contrasts within condition (cluster bootstrap over items; TOST ±{args.margin:g}pp)")
    for arm in arms:
        for c in conds:
            if c == "oracle":
                continue
            for L in lengths:
                for gname, keep in groups.items():
                    if arm != "toolz" and gname != "all":
                        continue
                    sm = diffs(arm, c, L, "start", c, L, "middle", keep)
                    em = diffs(arm, c, L, "end", c, L, "middle", keep)
                    es = diffs(arm, c, L, "end", c, L, "start", keep)
                    if not sm:
                        continue
                    res = {"start-middle": pooled([sm]), "end-start": pooled([es]),
                           "D=edges-middle": pooled([sm, em])}
                    rep["position"][f"{arm}|{c}|{L}|{gname}"] = res
                    for name, v in res.items():
                        print(f"  {arm:10s} {c:10s} {L:6d} {gname:28s} {name:15s} {fmt_contrast(v)}")

    print("\nbetween-condition contrasts (paired by item; pooled over start/middle/end)")
    lays = ["start", "middle", "end"]
    pairs = [("libblock", "mixed"), ("sib_before", "nosib"), ("sib_after", "nosib"),
             ("sib_before", "sib_after"), ("mixed", "nosib")]
    for arm in arms:
        agroups = groups if arm == "toolz" else {"all": None}
        for L in lengths:
            for c1, c2 in pairs:
                if c1 not in conds or c2 not in conds:
                    continue
                for gname, keep in agroups.items():
                    parts = [diffs(arm, c1, L, l, c2, L, l, keep) for l in lays]
                    if not any(parts):
                        continue
                    v = pooled(parts)
                    rep["between"][f"{arm}|{c1}-{c2}|{L}|{gname}"] = v
                    print(f"  {arm:10s} {c1:10s} - {c2:8s} {L:6d} {gname:28s} {fmt_contrast(v)}")
            if "libblock" in conds and "mixed" in conds:  # interaction: is the middle dip larger in libblock?
                for gname, keep in agroups.items():
                    dl = [diffs(arm, "libblock", L, e, "libblock", L, "middle", keep) for e in ("start", "end")]
                    dm = [diffs(arm, "mixed", L, e, "mixed", L, "middle", keep) for e in ("start", "end")]
                    per = collections.defaultdict(list)
                    for p in dl:
                        for i, d in p.items():
                            per[i].append(("l", d))
                    for p in dm:
                        for i, d in p.items():
                            per[i].append(("m", d))
                    xs = []
                    for i, v in per.items():
                        l_ = [d for t, d in v if t == "l"]
                        m_ = [d for t, d in v if t == "m"]
                        if l_ and m_:
                            xs.append(sum(l_) / len(l_) - sum(m_) / len(m_))
                    if xs:
                        v = contrast(xs, margin)
                        rep["between"][f"{arm}|D(libblock)-D(mixed)|{L}|{gname}"] = v
                        print(f"  {arm:10s} D(libblock) - D(mixed) {L:6d} {gname:28s} {fmt_contrast(v)}")

    if "toolz" in arms:
        print("\nnatural experiment inside libblock / mixed: accuracy when a sibling sits BEFORE the needle")
        rep["sibling_before_natural"] = {}
        for c in ("libblock", "mixed"):
            for flag in (True, False):
                rs = [r for r in recs if r["condition"] == c and r["length"] and r["arm"] == "toolz"
                      and (r.get("n_sib_before", 0) > 0) == flag and r["fn"] in ("take", "drop", "tail")]
                if rs:
                    a = sum(bool(r["correct"]) for r in rs) / len(rs)
                    rep["sibling_before_natural"][f"{c}|sib_before={flag}"] = {"n": len(rs), "acc": round(a, 3)}
                    print(f"  {c:9s} sibling-before={str(flag):5s}: n={len(rs):4d}  acc {100 * a:5.1f}%  (slice family, not randomised)")

        print("\nerror taxonomy on take/drop/tail items (as_X = sibling X's semantics)")
        tab = collections.defaultdict(collections.Counter)
        for r in recs:
            if r["arm"] != "toolz":
                continue
            pseudo = {"core_fragments": ["::" + r["fn"]], "setup": r["setup"], "expr": r["expr"]}
            c = classify_error(pseudo, r.get("pred", "")) if r["k_core"] == 1 else None
            if c:
                tab[f"{r['condition']}|{r['layout']}|{r['fn']}"][c] += 1
        rep["taxonomy"] = {k: dict(v) for k, v in sorted(tab.items())}
        for k in sorted(tab):
            t = tab[k]
            wrong = sum(v for kk, v in t.items() if kk != "correct")
            if wrong:
                print(f"  {k:30s} n={sum(t.values()):4d} wrong={wrong:3d}  " +
                      ", ".join(f"{kk}={v}" for kk, v in sorted(t.items()) if kk != "correct"))

    first = args.results[0]  # default: next to the (first) results file
    out = args.out or os.path.join(os.path.dirname(first) or ".",
                                   "analysis_" + os.path.splitext(os.path.basename(first))[0] + ".json")
    write_json(out, rep)
    print(f"\nwritten: {rel(out)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--plan", choices=sorted(PLANS), required=True)
    b.add_argument("--out", required=True)
    b.add_argument("--lengths", default=None, help="override, e.g. 0,16000")
    b.add_argument("--conditions", default=None, help="override, e.g. mixed,libblock")
    b.add_argument("--k", default=None, help="ablation only: k_core values, e.g. 1 or 1,3")
    b.add_argument("--filler-seed", type=int, default=0)
    b.add_argument("--n-semtrace", type=int, default=30)
    b.add_argument("--semtrace-seed", type=int, default=11)
    b.add_argument("--limit", type=int, default=0, help="first N items only (smoke test)")
    m = sub.add_parser("mock")
    m.add_argument("--bundle", required=True)
    m.add_argument("--out", required=True)
    m.add_argument("--name", default="mock")
    m.add_argument("--base", type=float, default=0.9, help="mean item accuracy")
    m.add_argument("--conc", type=float, default=10.0, help="Beta concentration of item accuracy")
    m.add_argument("--effect", action="append", help='logit shift, e.g. "condition=sib_before:-1.5" or '
                                                     '"condition=libblock&layout=middle:-1"')
    m.add_argument("--seed", type=int, default=0)
    a = sub.add_parser("analyze")
    a.add_argument("--bundle", nargs="+", required=True, help="one or more bundles (filler seeds)")
    a.add_argument("--results", nargs="+", required=True)
    a.add_argument("--margin", type=float, default=5.0)
    a.add_argument("--out", default=None)
    args = ap.parse_args()
    {"build": cmd_build, "mock": cmd_mock, "analyze": cmd_analyze}[args.cmd](args)


if __name__ == "__main__":
    main()
