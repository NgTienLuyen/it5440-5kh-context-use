#!/usr/bin/env python3
"""
Pilot M4 - summarise a run and pack everything to send back (Python >= 3.8, stdlib only).

    python3 summarize.py outputs/full_YYYYMMDD_HHMM

Writes <run>/report.md, <run>/summary.json, <run>/cells.csv and bundle_<run>.zip (in this folder).
Answers are re-scored from the raw responses with the scorer below, so the scorer version is explicit.
"""
import csv, hashlib, json, math, os, random, re, sys, time, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run_pilot import load_jsonl, parse_answer, INT_RE   # noqa: E402

SCORER = "s1-strict-ANSWER-line"
POS = ["C1@0.0", "C1@0.5", "C1@1.0"]
POS_VI = {"C1@0.0": "đầu", "C1@0.5": "giữa", "C1@1.0": "cuối"}


# ------------------------------------------------------------------ stats
def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (100 * max(0.0, c - h), 100 * min(1.0, c + h))


def mcnemar(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, run = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = run
    return adj


def boot(ids, stat, reps=2000, seed=7):
    est = stat(ids)
    if est is None or not ids:
        return (est, None, None)
    rng = random.Random(seed)
    vals = []
    for _ in range(reps):
        s = [ids[rng.randrange(len(ids))] for _ in ids]
        v = stat(s)
        if v is not None:
            vals.append(v)
    if len(vals) < 50:
        return (est, None, None)
    vals.sort()
    return (est, vals[int(0.025 * len(vals))], vals[int(0.975 * len(vals)) - 1])


def f1(x):
    return "–" if x is None or (isinstance(x, float) and math.isnan(x)) else ("%.1f" % x)


def ci(t):
    est, lo, hi = t
    if est is None:
        return "–"
    if lo is None:
        return "%+.1f" % est
    return "%+.1f [%+.1f; %+.1f]" % (est, lo, hi)


def pfmt(p):
    return "<0.001" if p < 0.001 else ("%.3f" % p)


def size_of(model):
    m = re.search(r"(\d+(?:\.\d+)?)b", model.split(":")[-1].lower())
    return float(m.group(1)) if m else 0.0


# ------------------------------------------------------------------ load
def load(run_dir):
    items = {(it["exp"], it["item"]): it for it in load_jsonl(os.path.join(HERE, "data", "items.jsonl"))}
    prompts = {p["pid"]: p for p in load_jsonl(os.path.join(HERE, "data", "prompts.jsonl"))}
    rows = load_jsonl(os.path.join(run_dir, "results.jsonl"))
    best, errors = {}, []
    for r in rows:
        if r.get("status") != "ok":
            errors.append(r)
            continue
        ans = parse_answer(r.get("response", ""))
        r["pred"], r["parsed"], r["lenient_pred"] = ans["pred"], ans["parsed"], ans["lenient"]
        r["correct"] = ans["pred"] == r["expected"]
        r["lenient_correct"] = ans["lenient"] == r["expected"]
        r["abstain"] = ans["pred"] == "UNKNOWN"
        best[(r["model"], r["pid"])] = r
    # outcome table: out[(model, exp)][item][cond] = record
    out = {}
    for (model, pid), r in best.items():
        out.setdefault((model, r["exp"]), {}).setdefault(r["item"], {})[r["cond"]] = r
    return items, prompts, rows, best, errors, out


def complete_items(cells, conds):
    return sorted(i for i, cs in cells.items() if all(c in cs for c in conds))


def acc(cells, ids, cond):
    if not ids:
        return None
    return 100.0 * sum(cells[i][cond]["correct"] for i in ids) / len(ids)


def mean_c1(cells, ids):
    if not ids:
        return None
    return 100.0 * sum(cells[i][c]["correct"] for i in ids for c in POS) / (3 * len(ids))


# ------------------------------------------------------------------ report sections
def sec_overview(run_dir, rows, best, errors, meta, W):
    sessions = meta.get("sessions", [])
    env = sessions[-1]["env"] if sessions else {}
    W("# Báo cáo Pilot M4 — `%s`" % os.path.basename(run_dir.rstrip("/\\")))
    W("")
    W("Tạo lúc %s · bộ chấm `%s` · dữ liệu `%s`" % (time.strftime("%Y-%m-%d %H:%M"), SCORER, env.get("data_version", "?")))
    W("")
    W("| Mục | Giá trị |")
    W("|---|---|")
    for k in ("hw.model", "Chipset Model", "Total Number of Cores", "machdep.cpu.brand_string", "memory_gb",
              "macos", "ollama_version", "python", "power_source", "lowpowermode"):
        if k in env:
            W("| %s | %s |" % (k, env[k]))
    W("| Số phiên chạy | %d (%s) |" % (len(sessions), ", ".join(s["start"] for s in sessions)))
    W("| Truy vấn OK / lỗi | %d / %d |" % (len(best), len(errors)))
    W("")


def sec_phases(meta, best, out, man, W, S):
    W("## 1. Tiến độ theo pha")
    W("")
    W("| Pha | Mô hình | Exp | Mục đủ điều kiện | Truy vấn | Token vào TB | Token ra TB | Chạm giới hạn | Không có ANSWER | s/truy vấn | Phút |")
    W("|---|---|---|---|---|---|---|---|---|---|---|")
    plan = meta.get("plan", {})
    S["phases"] = []
    for ph in plan.get("phases", []):
        rs = [r for r in best.values() if r["phase"] == ph["id"]]
        if not rs:
            continue
        cells = out.get((ph["model"], ph["exp"]), {})
        ids = [i for i in complete_items(cells, man["conditions"][ph["exp"]]) if ph["items"][0] <= i < ph["items"][1]]
        pin = [r["prompt_eval_count"] for r in rs if r.get("prompt_eval_count")]
        pout = [r["eval_count"] for r in rs if r.get("eval_count")]
        wall = [r["wall_s"] for r in rs if r.get("wall_s")]
        row = {"id": ph["id"], "model": ph["model"], "exp": ph["exp"], "items_complete": len(ids), "queries": len(rs),
               "mean_in": sum(pin) / len(pin) if pin else None, "mean_out": sum(pout) / len(pout) if pout else None,
               "cap_hits": sum(1 for r in rs if r.get("hit_cap")), "no_answer": sum(1 for r in rs if not r["parsed"]),
               "s_per_query": sum(wall) / len(wall) if wall else None, "minutes": sum(wall) / 60.0}
        S["phases"].append(row)
        W("| %s | %s | %s | %d | %d | %s | %s | %d | %d | %s | %.0f |" % (
            ph["id"], ph["model"], ph["exp"], len(ids), len(rs), f1(row["mean_in"]), f1(row["mean_out"]),
            row["cap_hits"], row["no_answer"], f1(row["s_per_query"]), row["minutes"]))
    W("")


def cond_table(cells, ids, conds, W, label):
    W("| Điều kiện | Đúng | % [Wilson 95%] | UNKNOWN | Chạm giới hạn | Không có ANSWER | Đúng (lenient) |")
    W("|---|---|---|---|---|---|---|")
    rows = []
    for c in conds:
        rs = [cells[i][c] for i in ids]
        k, n = sum(r["correct"] for r in rs), len(rs)
        lo, hi = wilson(k, n)
        row = {"cond": c, "n": n, "correct": k, "acc": 100.0 * k / n if n else None, "lo": lo, "hi": hi,
               "abstain": sum(r["abstain"] for r in rs), "cap": sum(1 for r in rs if r.get("hit_cap")),
               "noparse": sum(1 for r in rs if not r["parsed"]), "lenient": sum(r["lenient_correct"] for r in rs),
               "mean_in": avg([r.get("prompt_eval_count") for r in rs]), "mean_out": avg([r.get("eval_count") for r in rs]),
               "mean_wall": avg([r.get("wall_s") for r in rs]), "label": label}
        rows.append(row)
        W("| %s | %d/%d | %s [%s; %s] | %d | %d | %d | %d |" % (c, k, n, f1(row["acc"]), f1(lo), f1(hi),
                                                             row["abstain"], row["cap"], row["noparse"], row["lenient"]))
    W("")
    return rows


def avg(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def sec_A(out, items, man, W, S, CSV):
    models = sorted([m for (m, e) in out if e == "A"], key=lambda m: (size_of(m) if "qwen" in m else 100 + size_of(m)))
    if not models:
        return
    conds = man["conditions"]["A"]
    W("## 2. Exp A — thang quy mô × vị trí (SemTrace-Dep, nhiễu cố định theo mục)")
    W("")
    S["A"] = {}
    for m in models:
        cells = out[(m, "A")]
        ids = complete_items(cells, conds)
        if not ids:
            continue
        W("### %s — %d mục đủ 4 điều kiện" % (m, len(ids)))
        W("")
        rows = cond_table(cells, ids, conds, W, m)
        for r in rows:
            CSV.append(dict(r, model=m, exp="A"))
        sA = {"n": len(ids), "cells": rows}
        # H1 noise
        h1 = boot(ids, lambda s: acc(cells, s, "C0") - mean_c1(cells, s))
        ratio = boot(ids, lambda s: (mean_c1(cells, s) / acc(cells, s, "C0") * 100) if acc(cells, s, "C0") else None)
        solved = [i for i in ids if cells[i]["C0"]["correct"]]
        W("- **H1 (nhiễu):** C0 − TB(C1) = %s đ.p.t. (bootstrap theo mục). Tỷ số TB(C1)/C0 = %s %%." % (ci(h1), ci(ratio).replace("+", "")))
        rparts = []
        sA["retention"] = {}
        for c in POS:
            k = sum(cells[i][c]["correct"] for i in solved)
            lo, hi = wilson(k, len(solved))
            rparts.append("%s %d/%d (%s%%, [%s; %s])" % (POS_VI[c], k, len(solved), f1(100.0 * k / len(solved)) if solved else "–", f1(lo), f1(hi)))
            sA["retention"][c] = {"k": k, "n": len(solved)}
        W("- **Tỷ lệ giữ lại R** (trong %d mục đúng ở C0): %s." % (len(solved), "; ".join(rparts)))
        # H3 position
        def disc(a, b):
            return (sum(1 for i in ids if cells[i][a]["correct"] and not cells[i][b]["correct"]),
                    sum(1 for i in ids if cells[i][b]["correct"] and not cells[i][a]["correct"]))
        b1, c1 = disc("C1@0.0", "C1@0.5")
        b2, c2 = disc("C1@1.0", "C1@0.5")
        b3, c3 = disc("C1@0.0", "C1@1.0")
        p1, p2, p3 = mcnemar(b1, c1), mcnemar(b2, c2), mcnemar(b3, c3)
        h = holm([p1, p2])
        W("- **H3 (vị trí, ghi trước, Holm trong mô hình):** đầu vs giữa %d/%d, p = %s (Holm %s); cuối vs giữa %d/%d, p = %s (Holm %s). Thăm dò: đầu vs cuối %d/%d, p = %s." % (
            b1, c1, pfmt(p1), pfmt(h[0]), b2, c2, pfmt(p2), pfmt(h[1]), b3, c3, pfmt(p3)))
        E = boot(ids, lambda s: acc(cells, s, "C1@1.0") - acc(cells, s, "C1@0.0"))
        D = boot(ids, lambda s: (acc(cells, s, "C1@0.0") + acc(cells, s, "C1@1.0")) / 2 - acc(cells, s, "C1@0.5"))
        P = boot(ids, lambda s: max(acc(cells, s, c) for c in POS) - min(acc(cells, s, c) for c in POS))
        W("- **Hồ sơ vị trí:** E = cuối − đầu = %s; D = TB(đầu,cuối) − giữa = %s; Π = %s đ.p.t." % (ci(E), ci(D), ci(P).replace("+", "")))
        # by k
        kparts = []
        for k in (2, 3):
            kid = [i for i in ids if items[("A", i)]["k"] == k]
            if kid:
                kparts.append("k=%d (n=%d): " % (k, len(kid)) + ", ".join("%s %s" % (c, f1(acc(cells, kid, c))) for c in conds))
        W("- **Theo độ dài chuỗi:** " + " · ".join(kparts))
        W("")
        sA.update({"H1_C0_minus_C1": h1, "ratio_C1_C0": ratio,
                   "H3": {"start_vs_mid": [b1, c1, p1, h[0]], "end_vs_mid": [b2, c2, p2, h[1]], "start_vs_end": [b3, c3, p3]},
                   "E": E, "D": D, "Pi": P})
        S["A"][m] = sA
    # scale on common items
    qwen = [m for m in models if "qwen2.5-coder" in m]
    common = None
    for m in models:
        ids = set(complete_items(out[(m, "A")], conds))
        common = ids if common is None else common & ids
    common = sorted(common or [])
    if len(models) >= 2 and common:
        W("### Thang quy mô trên %d mục chung (H2)" % len(common))
        W("")
        W("| Mô hình | C0 | đầu | giữa | cuối | TB(C1) | TB(C1)/C0 | E (cuối−đầu) |")
        W("|---|---|---|---|---|---|---|---|")
        S["scale"] = {"common_items": len(common), "rows": {}, "pairs": {}}
        for m in models:
            cells = out[(m, "A")]
            c0, mc = acc(cells, common, "C0"), mean_c1(cells, common)
            row = [acc(cells, common, c) for c in POS]
            W("| %s | %s | %s | %s | %s | %s | %s | %s |" % (m, f1(c0), f1(row[0]), f1(row[1]), f1(row[2]), f1(mc),
                                                        f1(100 * mc / c0 if c0 else None), "%+.1f" % (row[2] - row[0])))
            S["scale"]["rows"][m] = {"C0": c0, "pos": row, "meanC1": mc}
        W("")
        for big, small in zip(qwen[1:], qwen[:-1]):
            cb, cs = out[(big, "A")], out[(small, "A")]
            d1 = boot(common, lambda s: mean_c1(cb, s) - mean_c1(cs, s))
            d0 = boot(common, lambda s: acc(cb, s, "C0") - acc(cs, s, "C0"))
            dr = boot(common, lambda s: ((mean_c1(cb, s) / acc(cb, s, "C0")) - (mean_c1(cs, s) / acc(cs, s, "C0"))) * 100
                      if acc(cb, s, "C0") and acc(cs, s, "C0") else None)
            bb = sum(1 for i in common if cb[i]["C0"]["correct"] and not cs[i]["C0"]["correct"])
            cc = sum(1 for i in common if cs[i]["C0"]["correct"] and not cb[i]["C0"]["correct"])
            tag = "**chính**" if ("14b" in big and "7b" in small) else "phụ"
            W("- %s − %s (%s): TB(C1) %s đ.p.t.; C0 %s đ.p.t. (McNemar %d/%d, p = %s); tỷ số giữ lại %s đ.p.t." % (
                big, small, tag, ci(d1), ci(d0), bb, cc, pfmt(mcnemar(bb, cc)), ci(dr)))
            S["scale"]["pairs"]["%s-%s" % (big, small)] = {"meanC1": d1, "C0": d0, "ratio": dr, "C0_mcnemar": [bb, cc]}
        W("")


def sec_B(out, items, man, W, S, CSV):
    models = sorted([m for (m, e) in out if e == "B"], key=size_of)
    if not models:
        return
    conds = man["conditions"]["B"]
    W("## 3. Exp B — gọi gián tiếp: khả dụng (a) vs sử dụng (u)")
    W("")
    W("C3call = bao đóng chỉ theo cạnh gọi (thiếu bằng chứng ở 40/40 mục, a = 0); C3ref = bao đóng theo tham chiếu (đủ, a = 1); C1@0.5 = đủ bằng chứng trong ~3,7K token nhiễu.")
    W("")
    S["B"] = {}
    for m in models:
        cells = out[(m, "B")]
        ids = complete_items(cells, conds)
        if not ids:
            continue
        W("### %s — %d mục" % (m, len(ids)))
        W("")
        rows = cond_table(cells, ids, conds, W, m)
        for r in rows:
            CSV.append(dict(r, model=m, exp="B"))

        def disc(a, b, sub=ids):
            return (sum(1 for i in sub if cells[i][a]["correct"] and not cells[i][b]["correct"]),
                    sum(1 for i in sub if cells[i][b]["correct"] and not cells[i][a]["correct"]))
        tests = {}
        for a_, b_ in (("C3ref", "C3call"), ("C3ref", "C1@0.5"), ("C0", "C3ref"), ("C0", "C1@0.5")):
            b, c = disc(a_, b_)
            tests["%s_vs_%s" % (a_, b_)] = [b, c, mcnemar(b, c)]
        t = tests["C3ref_vs_C3call"]
        W("- **H4:** C3ref vs C3call %d/%d, p = %s. Mô tả: C3ref vs C1@0.5 %d/%d (p = %s); C0 vs C3ref %d/%d (p = %s, chỉ khác thứ tự khối)." % (
            t[0], t[1], pfmt(t[2]), tests["C3ref_vs_C1@0.5"][0], tests["C3ref_vs_C1@0.5"][1], pfmt(tests["C3ref_vs_C1@0.5"][2]),
            tests["C0_vs_C3ref"][0], tests["C0_vs_C3ref"][1], pfmt(tests["C0_vs_C3ref"][2])))
        miss = [cells[i]["C3call"] for i in ids]
        halluc = sum(1 for r in miss if r["parsed"] and not r["abstain"])
        W("- **Khi thiếu bằng chứng (C3call):** UNKNOWN %d/%d, đưa ra số (bịa) %d/%d, không có ANSWER %d/%d." % (
            sum(r["abstain"] for r in miss), len(miss), halluc, len(miss), sum(1 for r in miss if not r["parsed"]), len(miss)))
        u_low, u_noise, g = acc(cells, ids, "C3ref"), acc(cells, ids, "C1@0.5"), acc(cells, ids, "C3call")
        W("- **Phân rã Acc = a·u + (1−a)·g:** u (ít nhiễu, C3ref) = %s%%; u (nhiều nhiễu, C1) = %s%%; g (thiếu bằng chứng, C3call) = %s%%." % (
            f1(u_low), f1(u_noise), f1(g)))
        kparts = []
        for kind in ("dispatch", "callback"):
            kid = [i for i in ids if items[("B", i)]["kind"] == kind]
            if kid:
                kparts.append("%s (n=%d): " % (kind, len(kid)) + ", ".join("%s %s" % (c, f1(acc(cells, kid, c))) for c in conds))
        W("- **Theo loại gián tiếp:** " + " · ".join(kparts))
        W("")
        S["B"][m] = {"n": len(ids), "cells": rows, "tests": tests, "hallucinated_C3call": halluc,
                     "u_low": u_low, "u_noise": u_noise, "g": g}


def sec_failures(best, items, W, S):
    W("## 4. Phân tích lỗi (thăm dò)")
    W("")
    W("Bước hỏng đầu tiên = mốc giá trị trung gian đầu tiên (theo thứ tự thực thi) không xuất hiện trong phần suy luận. Nhắc hàm nhiễu = phản hồi có nêu tên ít nhất một hàm nhiễu.")
    W("")
    W("| Mô hình | Exp | Điều kiện | Sai (có số) | Bước hỏng đầu tiên | Nhắc hàm nhiễu (sai / đúng) | Chạm giới hạn |")
    W("|---|---|---|---|---|---|---|")
    groups = {}
    for (m, pid), r in best.items():
        if r["cond"] == "C3call":
            continue
        groups.setdefault((m, r["exp"], r["cond"]), []).append(r)
    S["failures"] = {}
    for key in sorted(groups, key=lambda k: (k[1], size_of(k[0]), k[0], k[2])):
        rs = groups[key]
        wrong = [r for r in rs if not r["correct"] and not r["abstain"]]
        first = {}
        for r in wrong:
            it = items[(r["exp"], r["item"])]
            nums = set(int(x) for x in INT_RE.findall(r.get("response", "")))
            lab = "đủ mốc"
            for name, val in it["checkpoints"]:
                if val not in nums:
                    lab = name
                    break
            first[lab] = first.get(lab, 0) + 1
        def mentions(r):
            text = r.get("response", "")
            return any(d in text for d in items[(r["exp"], r["item"])]["distractors"])
        right = [r for r in rs if r["correct"]]
        mw = sum(1 for r in wrong if mentions(r))
        mr = sum(1 for r in right if mentions(r))
        fs = ", ".join("%s:%d" % kv for kv in sorted(first.items(), key=lambda kv: -kv[1]))
        W("| %s | %s | %s | %d | %s | %d/%d · %d/%d | %d |" % (key[0], key[1], key[2], len(wrong), fs or "–", mw, len(wrong), mr,
                                                         len(right), sum(1 for r in rs if r.get("hit_cap"))))
        S["failures"]["|".join(key)] = {"wrong": len(wrong), "first_fail": first, "distractor_mention_wrong": mw,
                                        "distractor_mention_right": mr}
    W("")


def sec_checks(best, items, prompts, man, W, S):
    W("## 5. Kiểm tra hiệu lực đo")
    W("")
    # token estimate vs measured (first long prompt per item is mostly uncached)
    ratios = {}
    for r in best.values():
        if r.get("prompt_eval_count") and r["cond"] in ("C0", "C1@0.0", "C1@0.5", "C3ref", "C3call"):
            ratios.setdefault((r["model"], r["cond"]), []).append(r["prompt_eval_count"] / r["est_tokens"])
    parts = []
    for (m, c), v in sorted(ratios.items()):
        v.sort()
        parts.append("%s %s: trung vị %.2f (max %.2f)" % (m, c, v[len(v) // 2], v[-1]))
    W("- **Token đo / token ước tính** (Ollama có thể dùng lại KV-cache nên số đo có thể thấp hơn thật): " + "; ".join(parts[:12]))
    viol, checked = 0, 0
    for it in items.values():
        if it["exp"] != "A":
            continue
        fills = set()
        for c in POS:
            p = prompts.get("A%03d-%s" % (it["item"], c))
            if not p:
                continue
            code = p["prompt"].split("```python\n", 1)[1].rsplit("\n```", 1)[0]
            blocks = [b for b in code.split("\n\n") if not any(b.startswith("def %s(" % n) for n in it["needed"])]
            fills.add(hashlib.sha256("\n\n".join(blocks).encode("utf-8")).hexdigest())
        checked += 1
        viol += len(fills) != 1
    W("- **Nhiễu cố định theo mục (V1):** bỏ các khối cần thiết khỏi ba ngữ cảnh C1 của mỗi mục A rồi so băm phần còn lại: %d/%d mục vi phạm." % (viol, checked))
    S["V1_violations"] = [viol, checked]
    W("- **Kiểm tra bao đóng (từ manifest):** %s" % json.dumps(man.get("checks", {}), ensure_ascii=False))
    W("- **Bộ chấm:** `%s`; mọi số trong báo cáo được chấm lại từ phản hồi gốc trong results.jsonl." % SCORER)
    sp = {}
    for r in best.values():
        if r.get("prompt_eval_s") and r.get("eval_s") and r.get("eval_count"):
            d = sp.setdefault(r["model"], [[], []])
            if r.get("prompt_eval_count", 0) > 1000:
                d[0].append(r["prompt_eval_count"] / r["prompt_eval_s"])
            d[1].append(r["eval_count"] / r["eval_s"])
    W("- **Tốc độ đo được:** " + "; ".join("%s đọc %s tok/s, sinh %s tok/s" % (m, f1(avg(v[0])), f1(avg(v[1]))) for m, v in sorted(sp.items())))
    W("")
    S["speed"] = {m: {"prompt_tok_s": avg(v[0]), "gen_tok_s": avg(v[1])} for m, v in sp.items()}


# ------------------------------------------------------------------ main
def main():
    if len(sys.argv) < 2:
        sys.exit("usage: python3 summarize.py outputs/<run>")
    run_dir = sys.argv[1].rstrip("/\\")
    if not os.path.isabs(run_dir) and not os.path.isdir(run_dir):
        run_dir = os.path.join(HERE, run_dir)
    with open(os.path.join(HERE, "data", "manifest.json"), encoding="utf-8") as fh:
        man = json.load(fh)
    meta = {}
    mp = os.path.join(run_dir, "run_meta.json")
    if os.path.exists(mp):
        with open(mp, encoding="utf-8") as fh:
            meta = json.load(fh)
    items, prompts, rows, best, errors, out = load(run_dir)
    lines, S, CSV = [], {"scorer": SCORER, "run": os.path.basename(run_dir)}, []
    W = lines.append
    sec_overview(run_dir, rows, best, errors, meta, W)
    sec_phases(meta, best, out, man, W, S)
    sec_A(out, items, man, W, S, CSV)
    sec_B(out, items, man, W, S, CSV)
    sec_failures(best, items, W, S)
    sec_checks(best, items, prompts, man, W, S)
    if errors:
        W("## 6. Lỗi truy vấn")
        W("")
        for r in errors[:30]:
            W("- %s %s: %s" % (r.get("model"), r.get("pid"), r.get("error")))
        W("")
    report = "\n".join(lines)
    with open(os.path.join(run_dir, "report.md"), "w", encoding="utf-8") as fh:
        fh.write(report + "\n")
    with open(os.path.join(run_dir, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(S, fh, ensure_ascii=False, indent=2, default=str)
    keys = ["model", "exp", "cond", "n", "correct", "acc", "lo", "hi", "abstain", "cap", "noparse", "lenient",
            "mean_in", "mean_out", "mean_wall"]
    with open(os.path.join(run_dir, "cells.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        for r in CSV:
            w.writerow(r)
    # bundle
    name = os.path.basename(run_dir)
    zpath = os.path.join(HERE, "bundle_%s.zip" % name)
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for fn in ("results.jsonl", "run.log", "run_meta.json", "report.md", "summary.json", "cells.csv"):
            p = os.path.join(run_dir, fn)
            if os.path.exists(p):
                z.write(p, "%s/%s" % (name, fn))
        for fn in ("plan.json", "prereg.json", os.path.join("data", "manifest.json"),
                   os.path.join("outputs", "env_latest.json"), os.path.join("outputs", "speed_latest.json")):
            p = os.path.join(HERE, fn)
            if os.path.exists(p):
                z.write(p, "%s/_meta/%s" % (name, os.path.basename(fn)))
        pre = sorted(d for d in os.listdir(os.path.join(HERE, "outputs")) if d.startswith("preflight_")) \
            if os.path.isdir(os.path.join(HERE, "outputs")) else []
        if pre:
            p = os.path.join(HERE, "outputs", pre[-1], "check.log")
            if os.path.exists(p):
                z.write(p, "%s/_meta/preflight_check.log" % name)
    print(report)
    print("\n" + "=" * 70)
    print("Báo cáo : %s" % os.path.relpath(os.path.join(run_dir, "report.md"), HERE))
    print("GỬI LẠI : %s  (%.1f MB)" % (os.path.relpath(zpath, HERE), os.path.getsize(zpath) / 2 ** 20))


if __name__ == "__main__":
    main()
