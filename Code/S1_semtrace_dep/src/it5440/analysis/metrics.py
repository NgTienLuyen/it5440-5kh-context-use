"""Chỉ số của đề cương II.8.2: Acc, biên độ vị trí A, mức giảm ở giữa D, thay đổi tương đối Δ_rel, độ phủ Cov,
và các đối chiếu K1–K5 có ghép cặp theo mục.
"""
from __future__ import annotations

import math
from collections import defaultdict
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from ..util import iter_jsonl, resolve
from . import stats

CellKey = Tuple[str, str, str, Optional[int], str, int, Optional[float]]
# (model_tag, task_name, dataset, digits, cond, L, pos)


def load_run_records(run_name: str, split: str, include_mock: bool = False) -> List[Dict[str, Any]]:
    d = resolve(f"logs/{split}/{run_name}")
    recs: List[Dict[str, Any]] = []
    if not d.exists():
        raise FileNotFoundError(f"Không có nhật ký tại {d}")
    for p in sorted(d.glob("*.jsonl")):
        if p.name.startswith("verify__"):
            continue
        recs.extend(iter_jsonl(p))
    mocks = {r.get("is_mock", False) for r in recs}
    if True in mocks and False in mocks:
        raise RuntimeError("Nhật ký trộn dữ liệu mock và dữ liệu thật: tách ra trước khi phân tích.")
    if True in mocks and not include_mock:
        raise RuntimeError("Nhật ký là dữ liệu MOCK (mô hình giả lập), không phải kết quả thật. Thêm --allow-mock để phân tích thử.")
    return recs


def cell_key(r: Dict[str, Any]) -> CellKey:
    return (r["model_tag"], r["task_name"], r["dataset"], r.get("digits"), r["cond"], r["L"], r["pos"])


def build_cells(records: Iterable[Dict[str, Any]]) -> Dict[CellKey, Dict[str, int]]:
    cells: Dict[CellKey, Dict[str, int]] = defaultdict(dict)
    for r in records:
        cells[cell_key(r)][r["item_id"]] = int(bool(r["correct"]))
    return cells


def _mean(xs: Sequence[float]) -> float:
    return sum(xs) / len(xs) if xs else float("nan")


def cell_rows(records: List[Dict[str, Any]], level: float = 0.95) -> List[Dict[str, Any]]:
    groups: Dict[CellKey, List[Dict[str, Any]]] = defaultdict(list)
    for r in records:
        groups[cell_key(r)].append(r)
    rows = []
    for key, rs in sorted(groups.items(), key=lambda kv: tuple("" if x is None else x for x in kv[0])):
        n = len(rs)
        k = sum(1 for r in rs if r["correct"])
        lo, hi = stats.wilson(k, n, level)
        covs = [r["cov"] for r in rs if r.get("cov") is not None]
        purs = [r["purity"] for r in rs if r.get("purity") is not None]
        real = [r["prompt_tokens_real"] for r in rs if r.get("prompt_tokens_real")]
        rows.append({
            "model": key[0], "task": key[1], "dataset": key[2], "digits": key[3], "cond": key[4], "L": key[5], "pos": key[6],
            "n": n, "correct": k, "acc": k / n, "wilson_lo": lo, "wilson_hi": hi,
            "truncated_rate": sum(1 for r in rs if r["truncated"]) / n,
            "parse_fail_rate": sum(1 for r in rs if not r["parse_ok"]) / n,
            "ctx_overflow_rate": sum(1 for r in rs if r.get("ctx_overflow")) / n,
            "cov_mean": _mean(covs) if covs else None, "purity_mean": _mean(purs) if purs else None,
            "tokens_est_prompt_mean": _mean([r["tokens_est_prompt"] for r in rs]),
            "tokens_real_prompt_mean": _mean(real) if real else None,
            "completion_tokens_mean": _mean([r["completion_tokens"] for r in rs if r.get("completion_tokens") is not None]) if any(r.get("completion_tokens") is not None for r in rs) else None,
            "latency_s_mean": _mean([r["latency_s"] for r in rs if not r.get("cache_hit")]) if any(not r.get("cache_hit") for r in rs) else None,
        })
    return rows


# ---------------------------------------------------------------------------
def position_metrics(cells: Dict[CellKey, Dict[str, int]], resamples: int, seed: int, level: float = 0.95) -> List[Dict[str, Any]]:
    """A, D và Δ_rel theo (mô hình, tác vụ, điều kiện, L), ghép cặp theo mục giữa các vị trí."""
    groups: Dict[Tuple, Dict[float, Dict[str, int]]] = defaultdict(dict)
    for (model, task, ds, dg, cond, L, pos), bits in cells.items():
        if pos is None:
            continue
        groups[(model, task, ds, dg, cond, L)][pos] = bits
    rows = []
    for key, bypos in sorted(groups.items(), key=lambda kv: tuple("" if x is None else x for x in kv[0])):
        positions = sorted(bypos)
        common = sorted(set.intersection(*[set(b) for b in bypos.values()]))
        if len(common) == 0 or len(positions) < 2:
            continue
        cols = {p: [bypos[p][i] for i in common] for p in positions}
        n = len(common)

        def acc_at(idx: List[int], p: float) -> float:
            c = cols[p]
            return sum(c[i] for i in idx) / len(idx)

        def amp(idx: List[int]) -> float:
            a = [acc_at(idx, p) for p in positions]
            return max(a) - min(a)

        base_idx = list(range(n))
        accs = {p: acc_at(base_idx, p) for p in positions}
        best = max(accs.values())
        row: Dict[str, Any] = {
            "model": key[0], "task": key[1], "dataset": key[2], "digits": key[3], "cond": key[4], "L": key[5],
            "n_items": n, "positions": ",".join(str(p) for p in positions),
            "acc_by_pos": ";".join(f"{p}:{accs[p]:.3f}" for p in positions),
            "A": amp(base_idx),
            "delta_rel_by_pos_pct": ";".join(f"{p}:{(100 * (accs[p] - best) / best) if best > 0 else float('nan'):.1f}" for p in positions),
        }
        ci = stats.bootstrap(n, amp, resamples, seed, level)
        row.update({"A_lo": ci["lo"], "A_hi": ci["hi"]})
        if all(p in positions for p in (0.0, 0.5, 1.0)):
            def mid_drop(idx: List[int]) -> float:
                return (acc_at(idx, 0.0) + acc_at(idx, 1.0)) / 2 - acc_at(idx, 0.5)

            row["D"] = mid_drop(base_idx)
            cd = stats.bootstrap(n, mid_drop, resamples, seed + 1, level)
            row.update({"D_lo": cd["lo"], "D_hi": cd["hi"]})
        rows.append(row)
    return rows


# ---------------------------------------------------------------------------
def _bits(cells: Dict[CellKey, Dict[str, int]], model: str, task: str, L: int, spec: Dict[str, Any]) -> Optional[Dict[str, int]]:
    """Tìm ô theo (điều kiện, vị trí). Điều kiện không phụ thuộc vị trí có pos=None."""
    cond = spec["cond"]
    pos = spec.get("pos")
    for (m, t, ds, dg, c, l, p), bits in cells.items():
        if m == model and t == task and c == cond and l == L and (p == pos or (p is None and cond != "C1")):
            return bits
    return None


def paired_contrast(a: Dict[str, int], b: Dict[str, int], resamples: int, seed: int, level: float) -> Dict[str, Any]:
    items = sorted(set(a) & set(b))
    av = [a[i] for i in items]
    bv = [b[i] for i in items]
    n = len(items)
    diff = lambda idx: (sum(av[i] for i in idx) - sum(bv[i] for i in idx)) / len(idx)  # noqa: E731
    ci = stats.bootstrap(n, diff, resamples, seed, level)
    mc = stats.mcnemar_exact(av, bv)
    return {"n": n, "acc_a": sum(av) / n, "acc_b": sum(bv) / n, "diff": ci["point"], "diff_lo": ci["lo"], "diff_hi": ci["hi"],
            "better": mc["better"], "worse": mc["worse"], "p": mc["p"], "test": "mcnemar_exact"}


def mid_vs_ends(cells: Dict[CellKey, Dict[str, int]], model: str, task: str, L: int, cond: str, resamples: int, seed: int, level: float) -> Optional[Dict[str, Any]]:
    b0 = _bits(cells, model, task, L, {"cond": cond, "pos": 0.0})
    b5 = _bits(cells, model, task, L, {"cond": cond, "pos": 0.5})
    b1 = _bits(cells, model, task, L, {"cond": cond, "pos": 1.0})
    if not (b0 and b5 and b1):
        return None
    items = sorted(set(b0) & set(b5) & set(b1))
    n = len(items)
    e = [(b0[i] + b1[i]) / 2 for i in items]
    m = [b5[i] for i in items]
    diff = lambda idx: sum(e[i] - m[i] for i in idx) / len(idx)  # noqa: E731
    ci = stats.bootstrap(n, diff, resamples, seed, level)
    return {"n": n, "acc_a": sum(e) / n, "acc_b": sum(m) / n, "diff": ci["point"], "diff_lo": ci["lo"], "diff_hi": ci["hi"],
            "better": None, "worse": None, "p": ci["p_two_sided"], "test": "paired_bootstrap"}


def contrast_rows(cells: Dict[CellKey, Dict[str, int]], hyp: Dict[str, Any], models: List[str], Ls: List[int], resamples: int, seed: int, level: float) -> List[Dict[str, Any]]:
    """K1–K5 theo prereg. Hiệu chỉnh Holm trong từng họ (mô hình, L). Hiệu = acc(a) − acc(b)."""
    task = hyp["contrast_task"]
    rows: List[Dict[str, Any]] = []
    for model in models:
        for L in Ls:
            fam: List[Dict[str, Any]] = []
            for k in hyp["contrasts"]:
                if k["kind"] == "mid_vs_ends":
                    r = mid_vs_ends(cells, model, task, L, k["cond"], resamples, seed, level)
                else:
                    a = _bits(cells, model, task, L, k["a"])
                    b = _bits(cells, model, task, L, k["b"])
                    r = paired_contrast(a, b, resamples, seed, level) if (a and b) else None
                if r is None:
                    continue
                r.update({"model": model, "task": task, "L": L, "id": k["id"], "meaning": k.get("meaning", "")})
                fam.append(r)
            adj = stats.holm({r["id"]: r["p"] for r in fam})
            for r in fam:
                r["p_holm"] = adj[r["id"]]
                r["family_size"] = len(fam)
                rows.append(r)
    return rows
