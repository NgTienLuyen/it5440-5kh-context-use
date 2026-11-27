#!/usr/bin/env python3
"""
Exploratory (post hoc, NOT pre-registered) analyses of a pilot run. Python >= 3.8, stdlib only.

    python3 analysis/exploratory.py results/full_20261116_1027

Writes <run>/exploratory.md and <run>/exploratory.json:
  1. chain survival  - share of responses that contain each gold intermediate value, in execution order
                       (where along the call chain the trace breaks)
  2. invented names  - responses using an fn_/TBL_ identifier that appears nowhere in the prompt
  3. retention by chain length k (Exp A)
  4. behaviour when evidence is missing (Exp B, C3call) and false UNKNOWN when it is present
  5. 7B core items (0-39) vs bonus items (40-59)
  6. cross-study retention table (other studies' numbers copied from the team's draft paper)
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from run_pilot import load_jsonl, parse_answer   # noqa: E402

NAME = re.compile(r"\b(?:fn|TBL)_[0-9a-f]{2,6}\b")
NUM = re.compile(r"-?\d+")
POS = ["C1@0.0", "C1@0.5", "C1@1.0"]

# Numbers of the other studies, copied from the team's draft paper (luyen/paper_khung_vi.pdf, Tables IX, XI) and
# Principles-of-Program-Analysis/README.md. R = retention among items solved without noise, start/mid/end (%).
OTHER = [
    {"study": "S1", "model": "Qwen2.5-Coder-7B (LM Studio, RTX A2000)", "n": 60, "C0": 48.3, "R": [41, 7, 17]},
    {"study": "P", "model": "qwen2.5-coder:7b (Ollama, M2 Pro)", "n": 50, "C0": 68.0, "R": [26, 41, 12]},
    {"study": "S2", "model": "DeepSeek-V4-Flash / Qwen3.6-27B (API, toolz)", "n": 80, "C0": "93.8 / 85.0", "R": "81-92 (mọi vị trí, 4K-32K)"},
]


def size_of(model):
    m = re.search(r"(\d+(?:\.\d+)?)b", model.split(":")[-1].lower())
    return float(m.group(1)) if m else 0.0


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    run = sys.argv[1].rstrip("/\\")
    if not os.path.isdir(run):
        run = os.path.join(ROOT, run)
    items = {(it["exp"], it["item"]): it for it in load_jsonl(os.path.join(ROOT, "data", "items.jsonl"))}
    prompts = {p["pid"]: p for p in load_jsonl(os.path.join(ROOT, "data", "prompts.jsonl"))}
    best = {}
    for r in load_jsonl(os.path.join(run, "results.jsonl")):
        if r.get("status") != "ok":
            continue
        a = parse_answer(r.get("response", ""))
        r.update(pred=a["pred"], parsed=a["parsed"], correct=a["pred"] == r["expected"], abstain=a["pred"] == "UNKNOWN")
        best[(r["model"], r["pid"])] = r
    models = sorted({m for m, _ in best}, key=size_of)
    get = lambda m, pid: best.get((m, pid))
    out, md = {}, []
    W = md.append
    W("# Phân tích thăm dò — `%s`" % os.path.basename(run))
    W("")
    W("Các phân tích dưới đây làm **sau khi xem dữ liệu** (post hoc), không thuộc `prereg.json`.")
    W("")

    # 1 + 2: chain survival and invented identifiers
    W("## 1. Chuỗi tính toán gãy ở đâu")
    W("")
    W("Tỷ lệ (%) phản hồi chứa đúng giá trị trung gian của từng bước, tính liên tiếp theo thứ tự thực thi (Exp A, mục 0–39). "
      "`arg0` = đối số của hàm phụ đầu tiên, `g1` = kết quả hàm phụ 1, `g2` = hàm phụ 2, `v1` = giá trị sau bước 2. "
      "\"Tên bịa\" = phản hồi dùng định danh `fn_…`/`TBL_…` không có ở đâu trong prompt.")
    W("")
    W("| Model | Điều kiện | arg0 | g1 | g2 | v1 | Tên bịa | Token ra (trung vị) |")
    W("|---|---|---|---|---|---|---|---|")
    out["chain_survival"] = {}
    for m in models:
        for c in ["C0"] + POS:
            rs = [get(m, "A%03d-%s" % (i, c)) for i in range(40)]
            rs = [r for r in rs if r]
            if not rs:
                continue
            reach, invented, toks = [0, 0, 0, 0], 0, []
            for r in rs:
                it = items[("A", r["item"])]
                nums = set(int(x) for x in NUM.findall(r["response"]))
                for j, (_, v) in enumerate(it["checkpoints"][:4]):
                    if v not in nums:
                        break
                    reach[j] += 1
                invented += bool(set(NAME.findall(r["response"])) - set(NAME.findall(prompts[r["pid"]]["prompt"])))
                toks.append(r.get("eval_count") or 0)
            pct = [100.0 * x / len(rs) for x in reach]
            toks.sort()
            out["chain_survival"]["%s|%s" % (m, c)] = {"n": len(rs), "reach_pct": pct, "invented_names": invented}
            W("| %s | %s | %.0f | %.0f | %.0f | %.0f | %d/%d | %d |" % (m, c, pct[0], pct[1], pct[2], pct[3], invented, len(rs), toks[len(toks) // 2]))
    W("")

    # 3: retention by k
    W("## 2. Tỷ lệ giữ lại theo độ dài chuỗi k (Exp A, mục 0–39)")
    W("")
    W("| Model | k | Đúng ở C0 | R đầu | R giữa | R cuối |")
    W("|---|---|---|---|---|---|")
    out["retention_by_k"] = {}
    for m in models:
        for k in (2, 3):
            ids = [i for i in range(40) if items[("A", i)]["k"] == k and get(m, "A%03d-C0" % i)]
            if not ids:
                continue
            solved = [i for i in ids if get(m, "A%03d-C0" % i)["correct"]]
            rk = [sum(get(m, "A%03d-%s" % (i, c))["correct"] for i in solved) for c in POS]
            out["retention_by_k"]["%s|k%d" % (m, k)] = {"n": len(ids), "solved": len(solved), "retained": rk}
            W("| %s | %d | %d/%d | %s |" % (m, k, len(solved), len(ids),
                                         " | ".join("%d/%d" % (x, len(solved)) for x in rk)))
    W("")

    # 4: behaviour with / without evidence
    W("## 3. Hành vi khi thiếu và khi đủ bằng chứng")
    W("")
    W("| Model | Exp | Điều kiện | Bằng chứng | Đúng | UNKNOWN | Số sai (đoán) | Không có ANSWER |")
    W("|---|---|---|---|---|---|---|---|")
    out["behaviour"] = {}
    for m in models:
        for exp, conds in (("A", ["C0"] + POS), ("B", ["C0", "C3ref", "C3call", "C1@0.5"])):
            n_items = 40
            for c in conds:
                rs = [get(m, "%s%03d-%s" % (exp, i, c)) for i in range(n_items)]
                rs = [r for r in rs if r]
                if not rs:
                    continue
                row = {"n": len(rs), "correct": sum(r["correct"] for r in rs), "unknown": sum(r["abstain"] for r in rs),
                       "wrong_number": sum(1 for r in rs if r["parsed"] and not r["abstain"] and not r["correct"]),
                       "no_answer": sum(1 for r in rs if not r["parsed"])}
                out["behaviour"]["%s|%s|%s" % (m, exp, c)] = row
                W("| %s | %s | %s | %s | %d | %d | %d | %d |" % (m, exp, c, "thiếu" if c == "C3call" else "đủ",
                                                                row["correct"], row["unknown"], row["wrong_number"], row["no_answer"]))
    W("")

    # 5: 7B core vs bonus
    W("## 4. 7B: mục chính (0–39) so với mục thưởng (40–59)")
    W("")
    W("| Mục | C0 | Đầu | Giữa | Cuối |")
    W("|---|---|---|---|---|")
    m7 = next((m for m in models if size_of(m) == 7), None)
    if m7:
        for lo, hi in ((0, 40), (40, 60)):
            rs = {c: [get(m7, "A%03d-%s" % (i, c)) for i in range(lo, hi)] for c in ["C0"] + POS}
            if all(all(rs[c]) for c in rs):
                W("| %d–%d | %s |" % (lo, hi - 1, " | ".join("%d/%d" % (sum(r["correct"] for r in rs[c]), len(rs[c])) for c in ["C0"] + POS)))
    W("")

    # 6: cross-study retention
    W("## 5. Đối chiếu tỷ lệ giữ lại với các nghiên cứu của nhóm")
    W("")
    W("Số của S1, P, S2 chép từ paper nháp của nhóm (không tính lại ở đây).")
    W("")
    W("| Nghiên cứu | Model | n | C0 (%) | R đầu / giữa / cuối (%) |")
    W("|---|---|---|---|---|")
    for o in OTHER:
        rr = "/".join(str(x) for x in o["R"]) if isinstance(o["R"], list) else o["R"]
        W("| %s | %s | %s | %s | %s |" % (o["study"], o["model"], o["n"], o["C0"], rr))
    out["cross_study"] = {"other": OTHER, "m4": {}}
    for m in models:
        ids = [i for i in range(60) if get(m, "A%03d-C0" % i) and all(get(m, "A%03d-%s" % (i, c)) for c in POS)]
        solved = [i for i in ids if get(m, "A%03d-C0" % i)["correct"]]
        if not ids:
            continue
        c0 = 100.0 * len(solved) / len(ids)
        rr = [100.0 * sum(get(m, "A%03d-%s" % (i, c))["correct"] for i in solved) / len(solved) if solved else None for c in POS]
        out["cross_study"]["m4"][m] = {"n": len(ids), "C0": c0, "R": rr}
        W("| M4 | %s | %d | %.1f | %s |" % (m, len(ids), c0, "/".join("–" if x is None else "%.0f" % x for x in rr)))
    W("")
    with open(os.path.join(run, "exploratory.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(md) + "\n")
    with open(os.path.join(run, "exploratory.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print("\n".join(md))


if __name__ == "__main__":
    main()
