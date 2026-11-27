#!/usr/bin/env python3
"""Tái lập số liệu chính của S1 (SemTrace-Dep, Qwen2.5-Coder-7B qua LM Studio) và P (pilot Ollama) từ nhật ký thô.

Chỉ dùng thư viện chuẩn Python >= 3.9. Chạy từ thư mục gốc của gói:

    python phan_tich/tai_lap_so_lieu.py

- S1: chấm lại phản hồi thô (`raw`) bằng bộ phân tích hiện hành `src/it5440/run/parser.py` (đã sửa lỗi dấu huyền),
  rồi tính độ chính xác theo điều kiện, Wilson 95%, McNemar chính xác, Holm, D = (đầu+cuối)/2 - giữa, E = cuối - đầu
  (bootstrap theo mục, 10.000 lần, hạt giống 7).
- P: đọc `05_Pilot_Ollama/pilot/results/qwen2.5-coder_7b_20261111_071717.jsonl` (cột `correct` do pilot.py ghi).
Khoảng tin cậy bootstrap dùng bộ sinh số ngẫu nhiên khởi tạo lại cho từng đại lượng, nên có thể lệch vài phần mười điểm
phần trăm so với bài báo (trong bài, một bộ sinh dùng chung chạy liên tiếp qua nhiều đại lượng).
"""
import json
import random
import sys
from collections import defaultdict
from math import comb, sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parent            # analysis/01_reproduce_S1_numbers
BASE = ROOT.parent.parent                          # project_experiment
CODE = BASE / "S1_semtrace_dep"
sys.path.insert(0, str(CODE / "src"))
from it5440.run.parser import extract_answer, grade_output  # noqa: E402


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return 100 * (c - h), 100 * (c + h)


def mcnemar(b, c):
    n = b + c
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def boot_ci(vals, nb=10000, seed=7):
    rnd = random.Random(seed)
    n = len(vals)
    res = sorted(sum(vals[rnd.randrange(n)] for _ in range(n)) / n for _ in range(nb))
    return 100 * res[int(0.025 * nb)], 100 * res[int(0.975 * nb)]


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj = [0.0] * len(ps)
    run = 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = run
    return adj


def fmt_p(p):
    return "<0,0001" if p < 1e-4 else f"{p:.4f}".replace(".", ",")


def vn(x, d=1):
    return f"{x:.{d}f}".replace(".", ",")


def load_s1(path):
    """Trả về {(cond, pos): {item_id: 0/1}} sau khi chấm lại từ `raw`."""
    out = defaultdict(dict)
    n_changed = 0
    with open(path, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            parsed, _ = extract_answer(r.get("raw") or "")
            ok = bool(grade_output(parsed, r["answer"]))
            if ok != bool(r.get("correct")):
                n_changed += 1
            out[(r["cond"], r["pos"])][r["item_id"]] = int(ok)
    return out, n_changed


def contrast(V, a, b):
    ids = sorted(set(V[a]) & set(V[b]))
    x = sum(1 for i in ids if V[a][i] and not V[b][i])
    y = sum(1 for i in ids if V[b][i] and not V[a][i])
    return x, y, mcnemar(x, y)


def report_stage(title, V, ref="C0", pos_keys=None):
    print(f"\n=== {title} ===")
    print(f"{'điều kiện':<14}{'đúng/n':>9}{'Acc %':>8}   Wilson 95%")
    for key in sorted(V, key=lambda k: (k[0], -1 if k[1] is None else k[1])):
        v = V[key]
        k, n = sum(v.values()), len(v)
        lo, hi = wilson(k, n)
        name = key[0] if key[1] is None else f"{key[0]}@{key[1]}"
        print(f"{name:<14}{k:>4}/{n:<4}{vn(100 * k / n):>8}   [{vn(lo)}; {vn(hi)}]")


def position_stats(s, m, e, ids):
    """s, m, e: dict item -> 0/1 cho C1 ở đầu, giữa, cuối."""
    D = [((s[i] + e[i]) / 2 - m[i]) for i in ids]
    E = [(e[i] - s[i]) for i in ids]
    return D, E


def main():
    results = {}
    # ---------------- S1 ----------------
    log = CODE / "logs" / "dev"
    for name, title in [("night_qwen7b", "S1 giai đoạn 1 (thăm dò, 48 mục, đầu ra là danh sách)"),
                        ("scalar_qwen7b", "S1 giai đoạn 2 (xác nhận, 60 mục, đầu ra là một số)")]:
        p = log / name / "qwen7b.jsonl"
        if not p.exists():
            print(f"Không thấy {p}")
            continue
        V, changed = load_s1(p)
        report_stage(title + f"  [chấm lại: {changed} bản ghi đổi kết quả so với điểm cũ]", V)
        results[name] = {f"{k[0]}@{k[1]}" if k[1] is not None else k[0]: [sum(v.values()), len(v)] for k, v in V.items()}
        if name == "scalar_qwen7b":
            s, m, e = V[("C1", 0)], V[("C1", 0.5)], V[("C1", 1)]
            ids = sorted(s)
            print("\nSo sánh ghi trước (Holm, hai phép):")
            pa = contrast(V, ("C1", 0), ("C1", 0.5))
            pb = contrast(V, ("C1", 1), ("C1", 0.5))
            hp = holm([pa[2], pb[2]])
            print(f"  đầu vs giữa: {pa[0]} chỉ-đầu / {pa[1]} chỉ-giữa, p={fmt_p(pa[2])}, Holm={fmt_p(hp[0])}")
            print(f"  cuối vs giữa: {pb[0]} chỉ-cuối / {pb[1]} chỉ-giữa, p={fmt_p(pb[2])}, Holm={fmt_p(hp[1])}")
            D, E = position_stats(s, m, e, ids)
            print(f"  D (thăm dò) = {vn(100 * sum(D) / len(D))} đ.p.t. [bootstrap {vn(boot_ci(D)[0])}; {vn(boot_ci(D)[1])}]")
            print(f"  E (thăm dò) = {vn(100 * sum(E) / len(E))} đ.p.t. [bootstrap {vn(boot_ci(E)[0])}; {vn(boot_ci(E)[1])}]")
            c0 = V[("C0", None)]
            noise = [c0[i] - (s[i] + m[i] + e[i]) / 3 for i in ids]
            print(f"  chi phí nhiễu C0 - trung bình C1 = {vn(100 * sum(noise) / len(noise))} đ.p.t. "
                  f"[bootstrap {vn(boot_ci(noise)[0])}; {vn(boot_ci(noise)[1])}]")
            ok = [i for i in ids if c0[i]]
            print("  tỷ lệ giữ lại R (đúng ở C1 | đúng ở C0): "
                  + ", ".join(f"{nm} {sum(V[('C1', p)][i] for i in ok)}/{len(ok)}" for nm, p in [("đầu", 0), ("giữa", 0.5), ("cuối", 1)]))

    # ---------------- P ----------------
    pf = BASE / "P_replication_ollama" / "results" / "qwen2.5-coder_7b_20261111_071717.jsonl"
    if pf.exists():
        rows = [json.loads(l) for l in open(pf, encoding="utf-8")]
        V = defaultdict(dict)
        for r in rows:
            key = ("C1", r["pos"]) if r["cond"] == "C1" else (r["cond"], None)
            V[key][r["i"]] = int(bool(r["correct"]))
        report_stage("P: pilot Ollama / M2 Pro, n=50, đầu ra là danh sách", V)
        s, m, e = V[("C1", 0.0)], V[("C1", 0.5)], V[("C1", 1.0)]
        ids = sorted(s)
        D, E = position_stats(s, m, e, ids)
        print(f"\n  D = {vn(100 * sum(D) / len(D))} đ.p.t. [bootstrap {vn(boot_ci(D)[0])}; {vn(boot_ci(D)[1])}]")
        print(f"  E = {vn(100 * sum(E) / len(E))} đ.p.t. [bootstrap {vn(boot_ci(E)[0])}; {vn(boot_ci(E)[1])}]")
        c0 = V[("C0", None)]
        noise = [c0[i] - (s[i] + m[i] + e[i]) / 3 for i in ids]
        print(f"  chi phí nhiễu = {vn(100 * sum(noise) / len(noise))} đ.p.t. [bootstrap {vn(boot_ci(noise)[0])}; {vn(boot_ci(noise)[1])}]")
        ok = [i for i in ids if c0[i]]
        print(f"  C3 giữ lại {sum(V[('C3', None)][i] for i in ok)}/{len(ok)}; C2 giữ lại {sum(V[('C2', None)][i] for i in ok)}/{len(ok)}")
        for a, b in [(("C3", None), ("C0", None)), (("C0", None), ("C2", None)), (("C1", 0.0), ("C1", 1.0))]:
            x, y, p = contrast(V, a, b)
            print(f"  McNemar {a[0]}{'' if a[1] is None else '@' + str(a[1])} vs {b[0]}{'' if b[1] is None else '@' + str(b[1])}: {x}/{y}, p={fmt_p(p)} (thăm dò, chưa hiệu chỉnh)")
        results["P"] = {f"{k[0]}@{k[1]}" if k[1] is not None else k[0]: [sum(v.values()), len(v)] for k, v in V.items()}
    else:
        print(f"Không thấy {pf}")

    out = ROOT / "ket_qua_tai_lap.json"
    out.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nĐã ghi {out}")


if __name__ == "__main__":
    main()
