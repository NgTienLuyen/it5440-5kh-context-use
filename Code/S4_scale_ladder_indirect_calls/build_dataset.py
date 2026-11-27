#!/usr/bin/env python3
"""
Pilot M4 - dataset builder (Python >= 3.8, standard library only).

The data in data/ is ALREADY BUILT. On the Mac you only need:

    python3 build_dataset.py --verify     # check SHA-256 + re-execute every prompt's ground truth

To rebuild from scratch (done once on the preparing machine):

    python3 build_dataset.py --build

Experiment A (scale x position): SemTrace-Dep chain, same principle as S1.
    target f(x): v0 = g1(x (+/-) c0); vj = g_{j+1}(v_{j-1}) (+/-) cj; return v_{k-1}
    each helper: m = 2 add/sub of a 3-digit constant + one parity branch.
    k in {2, 3} (alternating items). Conditions: C0, C1@0.0, C1@0.5, C1@1.0.

Experiment B (indirect calls: availability a vs utilisation u):
    k = 2, one of the two steps is INDIRECT:
      dispatch : TBL = {"p": fn_a, "q": fn_b};  v = TBL["p" if v % 2 == 0 else "q"](v)
      callback : v = fn_hof(fn_cb, v)   where fn_hof(f, x) calls f(...)
    Conditions: C0, C1@0.5, C3call (static closure following call edges only),
                C3ref (static closure following every reference to a module-level name).

Validity controls built in:
  * filler (distractor blocks + their order) depends only on the item, never on the
    position p (control V1); every prompt carries filler_hash.
  * all names unique inside an item (fixes the fn_810b collision seen in run P).
  * every evidence-complete prompt is executed as a Python module and must return
    the stored answer; C3call prompts must fail with NameError (evidence missing).
"""
import argparse, ast, hashlib, json, os, random, sys

DATA_VERSION = "m4-v1"
SEED = 20261116
N_A, N_B = 60, 40
# Calibrated on run P (qwen2.5-coder:7b via Ollama, 100 prompts): tokens = 16.6 + chars / 2.301
CHARS_PER_TOKEN = 2.30
TOKEN_INTERCEPT = 17
TARGET_PROMPT_TOKENS = 3650          # same scale as S1 (3662) and P (~3714)
HEX = "0123456789abcdef"
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")

CONDS = {"A": ["C0", "C1@0.0", "C1@0.5", "C1@1.0"],
         "B": ["C0", "C3ref", "C3call", "C1@0.5"]}

PROMPT = (
    "You are given Python source code. Read it carefully and answer the question.\n"
    "Question: What does {f}({x}) return?\n\n"
    "```python\n{code}\n```\n\n"
    "Question (repeated): What does {f}({x}) return?\n"
    "Trace the execution briefly: one line per function call, showing the argument, the arithmetic, "
    "the branch taken and the returned value. Do not explain anything else.\n"
    "Finish with one final line in exactly this form:\n"
    "ANSWER: <integer>\n"
    "If the code needed to compute the answer is missing from the source above, finish with:\n"
    "ANSWER: UNKNOWN\n"
)


def est_tokens(text):
    return int(round(TOKEN_INTERCEPT + len(text) / CHARS_PER_TOKEN))


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# ------------------------------------------------------------------ names
class Namer:
    def __init__(self, rng):
        self.rng, self.used = rng, set()

    def new(self, prefix="fn_"):
        while True:
            n = prefix + "".join(self.rng.choice(HEX) for _ in range(4))
            if n not in self.used:
                self.used.add(n)
                return n


# ------------------------------------------------------------------ helpers
def helper(name, rng, x_value=None, m=2):
    """Helper with m add/sub steps + parity branch. If x_value is given, ops are chosen so
    that every intermediate value stays positive, and the trace is returned."""
    lines, cur, val, trace = ["def %s(x):" % name], "x", x_value, []
    for i in range(m):
        v = "abcdefgh"[i]
        c = rng.randint(100, 999)
        op = rng.choice("+-")
        if val is not None and op == "-" and val - c < 0:
            op = "+"
        lines.append("    %s = %s %s %d" % (v, cur, op, c))
        cur = v
        if val is not None:
            val = val + c if op == "+" else val - c
            trace.append(val)
    c1, c2 = rng.randint(10, 99), rng.randint(10, 99)
    op1, op2 = rng.choice("+-"), rng.choice("+-")
    lines += ["    if %s %% 2 == 0:" % cur, "        %s = %s %s %d" % (cur, cur, op1, c1),
              "    else:", "        %s = %s %s %d" % (cur, cur, op2, c2), "    return %s" % cur]
    if val is not None:
        val = (val + c1 if op1 == "+" else val - c1) if val % 2 == 0 else (val + c2 if op2 == "+" else val - c2)
    return "\n".join(lines), val, trace


def hof(name, rng, x_value=None, cb_builder=None):
    """Higher-order helper fn(f, x): a = f(x +/- c); parity branch; return a.
    cb_builder(arg) -> (callback_src, callback_value) builds the callback for the known argument."""
    c = rng.randint(100, 999)
    op = rng.choice("+-")
    if x_value is not None and op == "-" and x_value - c < 0:
        op = "+"
    c1, c2 = rng.randint(10, 99), rng.randint(10, 99)
    op1, op2 = rng.choice("+-"), rng.choice("+-")
    src = "\n".join(["def %s(f, x):" % name, "    a = f(x %s %d)" % (op, c),
                     "    if a % 2 == 0:", "        a = a %s %d" % (op1, c1),
                     "    else:", "        a = a %s %d" % (op2, c2), "    return a"])
    if x_value is None:
        return src, None, None, None
    arg = x_value + c if op == "+" else x_value - c
    cb_src, a = cb_builder(arg)
    out = (a + c1 if op1 == "+" else a - c1) if a % 2 == 0 else (a + c2 if op2 == "+" else a - c2)
    return src, out, arg, cb_src


GENERIC = [
    "def {n}(s):\n    words = [w for w in s.split() if w]\n    return ' '.join(reversed(words))",
    "def {n}(xs):\n    seen = set()\n    out = []\n    for v in xs:\n        if v not in seen:\n            seen.add(v)\n            out.append(v)\n    return out",
    "def {n}(d, key, default=None):\n    if key in d:\n        return d[key]\n    return default",
    "def {n}(path):\n    parts = path.strip('/').split('/')\n    return parts[-1] if parts else ''",
    "def {n}(xs, k={a}):\n    return [xs[i:i + k] for i in range(0, len(xs), k)]",
    "def {n}(s):\n    return sum(1 for ch in s.lower() if ch in 'aeiou')",
    "def {n}(a, b):\n    while b:\n        a, b = b, a % b\n    return a",
    "def {n}(xs):\n    if not xs:\n        return 0\n    return sum(xs) / len(xs)",
    "def {n}(v, lo={a}, hi={b}):\n    if v < lo:\n        return lo\n    if v > hi:\n        return hi\n    return v",
    "def {n}(rows):\n    out = []\n    for row in rows:\n        out.extend(row)\n    return out",
    "def {n}(xs):\n    best = None\n    out = []\n    for v in xs:\n        best = v if best is None or v > best else best\n        out.append(best)\n    return out",
    "def {n}(s, min_len={a2}):\n    return ' '.join(w.title() if len(w) >= min_len else w for w in s.split())",
    "def {n}(s):\n    counts = {{}}\n    for ch in s:\n        counts[ch] = counts.get(ch, 0) + 1\n    return counts",
    "def {n}(s):\n    t = ''.join(ch.lower() for ch in s if ch.isalnum())\n    return t == t[::-1]",
    "def {n}(xs, k={a2}):\n    if not xs:\n        return xs\n    k = k % len(xs)\n    return xs[k:] + xs[:k]",
    "def {n}(a, b):\n    i = j = 0\n    out = []\n    while i < len(a) and j < len(b):\n        if a[i] <= b[j]:\n            out.append(a[i])\n            i += 1\n        else:\n            out.append(b[j])\n            j += 1\n    return out + a[i:] + b[j:]",
    "def {n}(xs, w={a2}):\n    return [sum(xs[i:i + w]) for i in range(len(xs) - w + 1)]",
    "def {n}(xs, target):\n    lo, hi = 0, len(xs) - 1\n    while lo <= hi:\n        mid = (lo + hi) // 2\n        if xs[mid] == target:\n            return mid\n        if xs[mid] < target:\n            lo = mid + 1\n        else:\n            hi = mid - 1\n    return -1",
]


def generic(name, rng):
    return rng.choice(GENERIC).format(n=name, a=rng.randint(2, 9), b=rng.randint(100, 999), a2=rng.randint(2, 5))


# ------------------------------------------------------------------ filler
def build_filler(rng, namer, code_budget_chars, with_b_decoys=False):
    """Distractor blocks, fixed per item. Returns list of (name, src, import_deps)."""
    blocks, total = [], 0
    while total < code_budget_chars:
        r = rng.random()
        new = []
        if r < 0.40:                                   # same-structure helper, never called
            n = namer.new()
            new.append((n, helper(n, rng)[0], []))
        elif r < 0.50:                                 # look-alike target calling distractor helpers
            hs = [namer.new() for _ in range(rng.choice([2, 3]))]
            for h in hs:
                new.append((h, helper(h, rng)[0], []))
            t = namer.new()
            body = ["def %s(x):" % t, "    v0 = %s(x %s %d)" % (hs[0], rng.choice("+-"), rng.randint(100, 999))]
            for j in range(1, len(hs)):
                body.append("    v%d = %s(v%d) %s %d" % (j, hs[j], j - 1, rng.choice("+-"), rng.randint(100, 999)))
            body.append("    return v%d" % (len(hs) - 1))
            new.append((t, "\n".join(body), []))
        elif with_b_decoys and r < 0.56:               # decoy dispatch table (B only)
            ha, hb, tb = namer.new(), namer.new(), namer.new("TBL_")
            new.append((ha, helper(ha, rng)[0], []))
            new.append((hb, helper(hb, rng)[0], []))
            new.append((tb, '%s = {"p": %s, "q": %s}' % (tb, ha, hb), [ha, hb]))
        elif with_b_decoys and r < 0.62:               # decoy higher-order helper (B only)
            n = namer.new()
            new.append((n, hof(n, rng)[0], []))
            # (a decoy HOF is never called, so its callback parameter stays unbound)
        else:                                          # generic utility
            n = namer.new()
            new.append((n, generic(n, rng), []))
        for b in new:
            blocks.append(b)
            total += len(b[1]) + 2
    rng.shuffle(blocks)
    # a table must come after the functions it references (module must import cleanly)
    i = 0
    while i < len(blocks):
        deps = blocks[i][2]
        if deps:
            last = max(j for j, b in enumerate(blocks) if b[0] in deps)
            if last > i:
                blocks.insert(last, blocks.pop(i))
                continue
        i += 1
    return blocks


def insert_needed(filler, needed, offsets, width, p):
    """Insert needed blocks (fixed order + fixed relative offsets) into a window of insertion slots
    around relative position p. Slots are 0..n (n+1 gaps); p=0 puts the first needed block first,
    p=1 puts the last needed block last. Only the window start depends on p."""
    n = len(filler)
    start = int(round(p * (n + 1) - width / 2.0))
    start = max(0, min(n + 1 - width, start))
    out = list(filler)
    # insert from the largest slot down so smaller slots keep their meaning
    for blk, off in sorted(zip(needed, offsets), key=lambda t: -t[1]):
        out.insert(start + off, blk)
    return out


def window(rng, n_filler, n_needed):
    """Window width (in insertion slots, about 12% of the filler) and fixed relative offsets.
    Offsets always include 0 and width-1 so the cluster spans the whole window."""
    width = max(n_needed, int(round(0.12 * (n_filler + 1))))
    width = min(width, n_filler + 1)
    inner = sorted(rng.sample(range(1, width - 1), n_needed - 2)) if n_needed > 2 else []
    offsets = [0] + inner + [width - 1]
    return width, offsets[:n_needed] if n_needed >= 2 else [0]


# ------------------------------------------------------------------ static closures (the "program analysis" part)
def top_blocks(code):
    tree = ast.parse(code)
    out = []
    for node in tree.body:
        name = None
        if isinstance(node, ast.FunctionDef):
            name = node.name
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
        out.append((name, node, ast.get_source_segment(code, node)))
    return out


def closure(code, target, mode):
    """mode='call': follow only calls f(...) where f is a module-level function name (name-based call graph,
    as C3 in run P).  mode='ref': follow every load of a module-level name (functions passed as arguments,
    dispatch tables and their values)."""
    blocks = top_blocks(code)
    defs = {n: node for n, node, _ in blocks if n}

    def deps(node):
        if mode == "call":
            if not isinstance(node, ast.FunctionDef):
                return set()
            return {c.func.id for c in ast.walk(node)
                    if isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id in defs}
        local = set()
        if isinstance(node, ast.FunctionDef):
            local |= {a.arg for a in node.args.args}
            local |= {t.id for t in ast.walk(node) if isinstance(t, ast.Name) and isinstance(t.ctx, ast.Store)}
        return {t.id for t in ast.walk(node)
                if isinstance(t, ast.Name) and isinstance(t.ctx, ast.Load) and t.id in defs and t.id not in local}

    seen, stack = set(), [target]
    while stack:
        n = stack.pop()
        if n in seen or n not in defs:
            continue
        seen.add(n)
        stack.extend(sorted(deps(defs[n]) - seen))
    names = [n for n, _, _ in blocks if n in seen]           # source order
    return names, "\n\n".join(src for n, _, src in blocks if n in seen)


def run_module(code, target, x):
    ns = {"__name__": "pilot_item"}
    exec(compile(code, "<item>", "exec"), ns)
    return ns[target](x)


# ------------------------------------------------------------------ items
def item_A(i, k):
    rng = random.Random("%d-A-%d" % (SEED, i))
    namer = Namer(rng)
    x = rng.randint(10, 99)
    target, helpers = namer.new(), [namer.new() for _ in range(k)]
    srcs, checkpoints, val = {}, [], None
    body = ["def %s(x):" % target]
    for j, h in enumerate(helpers):
        c = rng.randint(100, 999)
        if j == 0:
            op = rng.choice("+-")
            if op == "-" and x - c < 0:
                op = "+"
            arg = x + c if op == "+" else x - c
            srcs[h], out, _ = helper(h, rng, arg)
            body.append("    v0 = %s(x %s %d)" % (h, op, c))
            checkpoints += [("arg0", arg), ("g1", out)]
            val = out
        else:
            srcs[h], out, _ = helper(h, rng, val)
            op = rng.choice("+-")
            if op == "-" and out - c < 0:
                op = "+"
            v = out + c if op == "+" else out - c
            body.append("    v%d = %s(v%d) %s %d" % (j, h, j - 1, op, c))
            checkpoints += [("g%d" % (j + 1), out), ("v%d" % j, v)]
            val = v
    body.append("    return v%d" % (k - 1))
    srcs[target] = "\n".join(body)
    y = val
    needed_names = helpers + [target]                     # callee before caller
    c0 = "\n\n".join(srcs[n] for n in needed_names)
    assert run_module(c0, target, x) == y
    overhead = len(PROMPT.format(f=target, x=x, code=""))
    budget = int((TARGET_PROMPT_TOKENS - TOKEN_INTERCEPT) * CHARS_PER_TOKEN) - overhead - len(c0)
    filler = build_filler(rng, namer, budget)
    order = list(needed_names)
    rng.shuffle(order)                                    # fixed per item, same at every position
    width, offsets = window(rng, len(filler), len(order))
    fhash = sha("\n\n".join(b[1] for b in filler))
    item = {"exp": "A", "item": i, "k": k, "target": target, "x": x, "y": y,
            "needed": needed_names, "checkpoints": checkpoints,
            "distractors": [b[0] for b in filler], "filler_hash": fhash, "n_filler_blocks": len(filler),
            "c3call_exact": {}}
    prompts = [mk_prompt(item, "C0", None, c0, True, len(needed_names))]
    for p in (0.0, 0.5, 1.0):
        blocks = insert_needed([b[1] for b in filler], [srcs[n] for n in order], offsets, width, p)
        code = "\n\n".join(blocks)
        assert run_module(code, target, x) == y
        names, _ = closure(code, target, "call")
        item["c3call_exact"]["%.1f" % p] = sorted(names) == sorted(needed_names)
        prompts.append(mk_prompt(item, "C1@%.1f" % p, p, code, True, len(blocks)))
    return item, prompts


def item_B(i, kind):
    rng = random.Random("%d-B-%d" % (SEED, i))
    namer = Namer(rng)
    x = rng.randint(10, 99)
    target = namer.new()
    ind_step = rng.randint(0, 1)                          # which of the 2 steps is indirect
    srcs, order_dep, checkpoints = {}, [], []
    static_needed, executed = [target], [target]
    body = ["def %s(x):" % target]
    val = None
    for j in range(2):
        c = rng.randint(100, 999)
        src_var = "x" if j == 0 else "v0"
        cur = x if j == 0 else val
        if j == 0:                                        # outer constant applied to the argument
            op = rng.choice("+-")
            if op == "-" and x - c < 0:
                op = "+"
            arg_expr, arg = "x %s %d" % (op, c), (x + c if op == "+" else x - c)
            checkpoints.append(("arg0", arg))
        else:
            arg_expr, arg = "v0", val
        if j != ind_step:                                 # direct helper call
            h = namer.new()
            srcs[h], out, _ = helper(h, rng, arg)
            order_dep.append(h)
            static_needed.append(h)
            executed.append(h)
            call = "%s(%s)" % (h, arg_expr)
            checkpoints.append(("g%d" % (j + 1), out))
        elif kind == "dispatch":
            ha, hb, tb = namer.new(), namer.new(), namer.new("TBL_")
            srcs[ha], outa, _ = helper(ha, rng, arg)
            srcs[hb], outb, _ = helper(hb, rng, arg)
            srcs[tb] = '%s = {"p": %s, "q": %s}' % (tb, ha, hb)
            body.append('    key%d = "p" if %s %% 2 == 0 else "q"' % (j, src_var))
            taken_even = (cur % 2 == 0)
            out = outa if taken_even else outb
            order_dep += [ha, hb, tb]
            static_needed += [ha, hb, tb]
            executed += [ha if taken_even else hb, tb]
            call = "%s[key%d](%s)" % (tb, j, arg_expr)
            checkpoints.append(("dispatch%d" % (j + 1), out))
        else:                                             # callback through a higher-order helper
            cb, hf = namer.new(), namer.new()

            def build_cb(cb_arg, _cb=cb):
                s, v, _ = helper(_cb, rng, cb_arg)
                return s, v
            srcs[hf], out, hof_arg, srcs[cb] = hof(hf, rng, arg, build_cb)
            order_dep += [cb, hf]
            static_needed += [cb, hf]
            executed += [cb, hf]
            call = "%s(%s, %s)" % (hf, cb, arg_expr)
            checkpoints += [("hof_arg%d" % (j + 1), hof_arg), ("hof%d" % (j + 1), out)]
        if j == 0:
            body.append("    v0 = %s" % call)
            val = out
        else:
            op = rng.choice("+-")
            if op == "-" and out - c < 0:
                op = "+"
            val = out + c if op == "+" else out - c
            body.append("    v1 = %s %s %d" % (call, op, c))
            checkpoints.append(("v1", val))
    body.append("    return v1")
    srcs[target] = "\n".join(body)
    y = val
    needed_order = order_dep + [target]                   # dependency order (tables after handlers)
    c0 = "\n\n".join(srcs[n] for n in needed_order)
    assert run_module(c0, target, x) == y
    overhead = len(PROMPT.format(f=target, x=x, code=""))
    budget = int((TARGET_PROMPT_TOKENS - TOKEN_INTERCEPT) * CHARS_PER_TOKEN) - overhead - len(c0)
    filler = build_filler(rng, namer, budget, with_b_decoys=True)
    # fixed per-item order of needed blocks, tables kept after their handlers
    order = list(needed_order)
    rng.shuffle(order)
    tables = [n for n in order if n.startswith("TBL_")]
    order = [n for n in order if not n.startswith("TBL_")]
    for tb in tables:
        refs = [n for n in order if n in srcs[tb]]
        pos = max(order.index(r) for r in refs) + 1
        order.insert(rng.randint(pos, len(order)), tb)
    width, offsets = window(rng, len(filler), len(order))
    fhash = sha("\n\n".join(b[1] for b in filler))
    blocks = insert_needed([b[1] for b in filler], [srcs[n] for n in order], offsets, width, 0.5)
    c1 = "\n\n".join(blocks)
    assert run_module(c1, target, x) == y
    call_names, c3call = closure(c1, target, "call")
    ref_names, c3ref = closure(c1, target, "ref")
    assert run_module(c3ref, target, x) == y
    try:
        run_module(c3call, target, x)
        c3call_runs = True
    except NameError:
        c3call_runs = False
    item = {"exp": "B", "item": i, "kind": kind, "indirect_step": ind_step + 1, "target": target, "x": x, "y": y,
            "needed": static_needed, "executed": executed, "checkpoints": checkpoints,
            "distractors": [b[0] for b in filler], "filler_hash": fhash, "n_filler_blocks": len(filler),
            "c3call_names": call_names, "c3ref_names": ref_names,
            "c3call_missing": sorted(set(static_needed) - set(call_names)),
            "c3ref_exact": sorted(ref_names) == sorted(static_needed),
            "c3call_runs": c3call_runs}
    prompts = [mk_prompt(item, "C0", None, c0, True, len(needed_order)),
               mk_prompt(item, "C3ref", None, c3ref, True, len(ref_names)),
               mk_prompt(item, "C3call", None, c3call, c3call_runs, len(call_names)),
               mk_prompt(item, "C1@0.5", 0.5, c1, True, len(blocks))]
    return item, prompts


def mk_prompt(item, cond, pos, code, complete, n_blocks):
    text = PROMPT.format(f=item["target"], x=item["x"], code=code)
    return {"pid": "%s%03d-%s" % (item["exp"], item["item"], cond), "exp": item["exp"], "item": item["item"],
            "cond": cond, "pos": pos, "expected": item["y"], "evidence_complete": complete,
            "n_blocks": n_blocks, "code_chars": len(code), "est_tokens": est_tokens(text),
            "filler_hash": item["filler_hash"] if cond.startswith("C1") else None,
            "target": item["target"], "x": item["x"], "prompt": text}


# ------------------------------------------------------------------ build / verify
def build():
    os.makedirs(DATA, exist_ok=True)
    items, prompts = [], []
    for i in range(N_A):
        it, ps = item_A(i, 2 if i % 2 == 0 else 3)
        items.append(it)
        prompts += ps
    for i in range(N_B):
        it, ps = item_B(i, "dispatch" if i % 2 == 0 else "callback")
        items.append(it)
        prompts += ps
    files = {"items.jsonl": items, "prompts.jsonl": prompts}
    for fn, rows in files.items():
        with open(os.path.join(DATA, fn), "w", encoding="utf-8", newline="\n") as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
    A = [it for it in items if it["exp"] == "A"]
    B = [it for it in items if it["exp"] == "B"]
    tok = {}
    for exp in CONDS:
        for c in CONDS[exp]:
            v = [p["est_tokens"] for p in prompts if p["exp"] == exp and p["cond"] == c]
            tok["%s/%s" % (exp, c)] = {"mean": round(sum(v) / len(v)), "min": min(v), "max": max(v)}
    manifest = {
        "version": DATA_VERSION, "seed": SEED, "n_items": {"A": N_A, "B": N_B}, "conditions": CONDS,
        "chars_per_token": CHARS_PER_TOKEN, "target_prompt_tokens": TARGET_PROMPT_TOKENS,
        "est_prompt_tokens": tok,
        "checks": {
            "A_c3call_exact": "%d/%d" % (sum(v for it in A for v in it["c3call_exact"].values()), 3 * len(A)),
            "B_c3call_missing_evidence": "%d/%d" % (sum(1 for it in B if it["c3call_missing"]), len(B)),
            "B_c3call_raises_NameError": "%d/%d" % (sum(1 for it in B if not it["c3call_runs"]), len(B)),
            "B_c3ref_exact": "%d/%d" % (sum(1 for it in B if it["c3ref_exact"]), len(B)),
            "A_k": {"2": sum(1 for it in A if it["k"] == 2), "3": sum(1 for it in A if it["k"] == 3)},
            "B_kind": {"dispatch": sum(1 for it in B if it["kind"] == "dispatch"),
                       "callback": sum(1 for it in B if it["kind"] == "callback")},
        },
        "sha256": {fn: file_sha(os.path.join(DATA, fn)) for fn in files},
    }
    pre = os.path.join(HERE, "prereg.json")
    if os.path.exists(pre):
        manifest["sha256"]["../prereg.json"] = file_sha(pre)
    with open(os.path.join(DATA, "manifest.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
    print(json.dumps({k: manifest[k] for k in ("n_items", "est_prompt_tokens", "checks")}, indent=2))


def file_sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify():
    with open(os.path.join(DATA, "manifest.json"), encoding="utf-8") as fh:
        man = json.load(fh)
    ok = True
    for fn, h in man["sha256"].items():
        got = file_sha(os.path.join(DATA, fn))
        print("%-16s %s" % (fn, "OK" if got == h else "MISMATCH"))
        ok &= got == h
    n, bad = 0, 0
    with open(os.path.join(DATA, "prompts.jsonl"), encoding="utf-8") as fh:
        for line in fh:
            p = json.loads(line)
            code = p["prompt"].split("```python\n", 1)[1].rsplit("\n```", 1)[0]
            try:
                got = run_module(code, p["target"], p["x"])
                good = p["evidence_complete"] and got == p["expected"]
            except NameError:
                good = not p["evidence_complete"]
            n += 1
            if not good:
                bad += 1
                print("ground truth FAILED:", p["pid"])
    print("re-executed %d prompts, %d failures" % (n, bad))
    ok &= bad == 0
    print("VERIFY", "PASSED" if ok else "FAILED")
    return ok


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--build", action="store_true")
    g.add_argument("--verify", action="store_true")
    a = ap.parse_args()
    if a.build:
        build()
        sys.exit(0 if verify() else 1)
    sys.exit(0 if verify() else 1)
