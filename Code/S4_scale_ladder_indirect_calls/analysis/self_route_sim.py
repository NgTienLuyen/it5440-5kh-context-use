#!/usr/bin/env python3
"""
Self-Route-style routing simulated on existing S4 Experiment B logs (post hoc, exploratory; added after
the second review, 15/12/2026, for the second half of RQ5: is abstention a usable signal for retrieving more?).

No new model calls.  For each item and model:
  step 1  answer with the cheap, insufficient context C3call (call-edge closure; a = 0 by construction);
  step 2  only if the model answers UNKNOWN, take its answer with the sufficient context C3ref
          (all-reference closure; a = 1), as a router would after retrieving more.
Both answers come from the same run (temperature 0), scored with the strict scorer of
exploratory.py (parse_answer of run_pilot.py).  Compared with always-C3call and always-C3ref.
Cost = prompt tokens actually sent (prompt_eval_count).  Paired comparison with an exact McNemar test.

    python3 analysis/self_route_sim.py results/full_20261116_1027
Writes <run>/self_route_sim.json and <run>/self_route_sim.md
"""
import json, math, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from run_pilot import load_jsonl, parse_answer   # noqa: E402


def mcnemar_exact(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def main():
    run = sys.argv[1].rstrip("/\\") if len(sys.argv) > 1 else "results/full_20261116_1027"
    if not os.path.isdir(run):
        run = os.path.join(ROOT, run)
    R = {}
    for r in load_jsonl(os.path.join(run, "results.jsonl")):
        if r.get("status") != "ok" or r["exp"] != "B":
            continue
        a = parse_answer(r.get("response", ""))
        r.update(correct=a["pred"] == r["expected"], abstain=a["pred"] == "UNKNOWN")
        R[(r["model"], r["item"], r["cond"])] = r
    out = {}
    md = ["# Mô phỏng định tuyến kiểu Self-Route trên nhật ký S4-B (post hoc, thăm dò)", "",
          "| Mô hình | n | Luôn C3call | Luôn C3ref | Định tuyến | Số câu chuyển sang C3ref | Token TB/câu (định tuyến; luôn C3ref) | McNemar định tuyến vs C3ref |",
          "|---|---|---|---|---|---|---|---|"]
    for m in sorted({k[0] for k in R}):
        items = sorted({k[1] for k in R if k[0] == m and (m, k[1], "C3call") in R and (m, k[1], "C3ref") in R})
        lo = [R[(m, i, "C3call")] for i in items]
        hi = [R[(m, i, "C3ref")] for i in items]
        routed = [h if l["abstain"] else l for l, h in zip(lo, hi)]
        tok_routed = [l["prompt_eval_count"] + (h["prompt_eval_count"] if l["abstain"] else 0) for l, h in zip(lo, hi)]
        b = sum(x["correct"] and not y["correct"] for x, y in zip(routed, hi))
        c = sum(y["correct"] and not x["correct"] for x, y in zip(routed, hi))
        rec = dict(n=len(items), always_low=sum(x["correct"] for x in lo), always_high=sum(x["correct"] for x in hi),
                   routed=sum(x["correct"] for x in routed), routed_to_high=sum(x["abstain"] for x in lo),
                   wrong_without_abstaining=sum((not x["abstain"]) and not x["correct"] for x in lo),
                   tokens_routed_mean=round(sum(tok_routed) / len(items), 1),
                   tokens_high_mean=round(sum(x["prompt_eval_count"] for x in hi) / len(items), 1),
                   mcnemar_routed_vs_high=dict(b=b, c=c, p=round(mcnemar_exact(b, c), 4)))
        out[m] = rec
        md.append(f"| {m} | {rec['n']} | {rec['always_low']} | {rec['always_high']} | {rec['routed']} | {rec['routed_to_high']} | "
                  f"{rec['tokens_routed_mean']}; {rec['tokens_high_mean']} | b={b}, c={c}, p={rec['mcnemar_routed_vs_high']['p']} |")
    md += ["", "Định tuyến: trả lời với C3call (thiếu bằng chứng theo cấu tạo); chỉ khi mô hình trả UNKNOWN mới lấy câu trả lời với C3ref. "
           "Câu trả lời cả hai bước lấy từ cùng lần chạy ở nhiệt độ 0, không gọi mô hình mới; vì vậy đây là mô phỏng, không phải một hệ định tuyến đã chạy thật."]
    json.dump(out, open(os.path.join(run, "self_route_sim.json"), "w", encoding="utf8"), indent=1)
    open(os.path.join(run, "self_route_sim.md"), "w", encoding="utf8").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
