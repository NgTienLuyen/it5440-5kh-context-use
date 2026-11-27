"""Đánh giá giả thuyết H1–H3 theo ngưỡng đã ghi trong prereg/hypotheses.json (đề cương Bảng RQ).

Ba kết luận có thể có: "ủng hộ", "bác bỏ", "chưa kết luận" (nằm giữa hai ngưỡng) hoặc "không đánh giá được"
(thiếu dữ liệu). Ngưỡng 15/10/5 điểm phần trăm là đề xuất của người soạn, không có cơ sở từ tài liệu; chúng chỉ có
giá trị nếu nhóm chốt trước khi chạy tập kiểm tra (xem `python run.py freeze`).
"""
from __future__ import annotations

import math
from collections import defaultdict
from typing import Any, Dict, List, Optional

from . import stats
from .metrics import CellKey, _bits, paired_contrast


def verdict_h1(hyp: Dict[str, Any], pos_rows: List[Dict[str, Any]], cells: Dict[CellKey, Dict[str, int]]) -> Dict[str, Any]:
    h = hyp["H1"]
    rows = [r for r in pos_rows if r["task"] == h["task_name"] and r["cond"] == h["cond"] and r["L"] == h["L"]]
    per_model = []
    for r in rows:
        # lexical recall: min theo vị trí của độ chính xác truy xuất hàm cùng mô hình, cùng L
        lex = [sum(b.values()) / len(b) for (m, t, ds, dg, c, L, p), b in cells.items()
               if m == r["model"] and t == h["lexical_task_name"] and L == h["L"] and b]
        lex_min = min(lex) if lex else None
        thr = h["amplitude_min_pp"] / 100.0
        ok_a = r["A"] >= thr
        ok_lex = (lex_min is not None) and (lex_min >= h["lexical_min"])
        per_model.append({
            "model": r["model"], "A": r["A"], "A_lo": r["A_lo"], "A_hi": r["A_hi"], "lexical_min": lex_min,
            "meets_A": ok_a, "meets_lexical": ok_lex, "supports": ok_a and ok_lex,
            "rejects": r["A_hi"] < h["reject_if_upper_ci_below_pp"] / 100.0,
        })
    return _decide(per_model, h["min_models"], "supports", "rejects")


def verdict_h2(hyp: Dict[str, Any], cells: Dict[CellKey, Dict[str, int]], models: List[str], resamples: int, seed: int, level: float) -> Dict[str, Any]:
    h = hyp["H2"]
    per_model = []
    for m in models:
        a = _bits(cells, m, h["task_name"], h["L"], {"cond": h["a"], "pos": None})
        b = _bits(cells, m, h["task_name"], h["L"], {"cond": h["b"], "pos": h["pos"]})
        if not (a and b):
            continue
        r = paired_contrast(a, b, resamples, seed, level)
        per_model.append({
            "model": m, "diff": r["diff"], "diff_lo": r["diff_lo"], "diff_hi": r["diff_hi"], "p": r["p"],
            "supports": r["diff"] >= h["diff_min_pp"] / 100.0,
            "rejects": r["diff_hi"] < h["reject_if_upper_ci_below_pp"] / 100.0,
        })
    return _decide(per_model, h["min_models"], "supports", "rejects")


def _decide(per_model: List[Dict[str, Any]], min_models: int, sup_key: str, rej_key: str) -> Dict[str, Any]:
    if len(per_model) < min_models:
        return {"verdict": "không đánh giá được", "reason": f"chỉ có {len(per_model)} mô hình có dữ liệu, cần ≥ {min_models}", "per_model": per_model}
    n_sup = sum(1 for r in per_model if r[sup_key])
    if n_sup >= min_models:
        return {"verdict": "ủng hộ", "reason": f"{n_sup}/{len(per_model)} mô hình đạt ngưỡng (cần ≥ {min_models})", "per_model": per_model}
    if all(r[rej_key] for r in per_model):
        return {"verdict": "bác bỏ", "reason": "cận trên khoảng tin cậy dưới ngưỡng bác bỏ ở mọi mô hình", "per_model": per_model}
    return {"verdict": "chưa kết luận", "reason": f"{n_sup}/{len(per_model)} mô hình đạt ngưỡng; không đủ để bác bỏ", "per_model": per_model}


# ---------------------------------------------------------------------------
def verification_rows(vrecs: List[Dict[str, Any]], level: float = 0.95) -> List[Dict[str, Any]]:
    """Chỉ số RQ3 cho từng phương pháp (none, exec, judge, sc)."""
    by: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in vrecs:
        by[r["method"]].append(r)
    out = []
    for meth, rs in by.items():
        n = len(rs)
        wrong = [r for r in rs if not r["pred_correct"]]
        right = [r for r in rs if r["pred_correct"]]
        acc0 = sum(1 for r in rs if r["pred_correct"]) / n
        acc1 = sum(1 for r in rs if r["final_correct"]) / n
        flagged = [r for r in rs if r["flagged"]]
        tp = sum(1 for r in wrong if r["flagged"])
        far_k = sum(1 for r in wrong if not r["flagged"])      # chấp nhận sai
        frr_k = sum(1 for r in right if r["flagged"])          # từ chối đúng
        far_lo, far_hi = stats.wilson(far_k, len(wrong), level)
        out.append({
            "method": meth, "n": n, "n_wrong_pred": len(wrong), "acc_before": acc0, "acc_after": acc1,
            "gain_pp": 100 * (acc1 - acc0),
            "flag_precision": (tp / len(flagged)) if flagged else None,
            "flag_recall": (tp / len(wrong)) if wrong else None,
            "false_accept_rate": (far_k / len(wrong)) if wrong else None, "false_accept_lo": far_lo, "false_accept_hi": far_hi,
            "false_reject_rate": (frr_k / len(right)) if right else None,
            "tokens_mean": sum(r["tokens_total"] for r in rs) / n,
            "tokens_total": sum(r["tokens_total"] for r in rs),
            "calls_mean": sum(r["n_calls"] for r in rs) / n,
        })
    order = {"none": 0, "exec": 1, "judge": 2, "sc": 3}
    return sorted(out, key=lambda r: order.get(r["method"], 9))


def verdict_h3(hyp: Dict[str, Any], vrows: List[Dict[str, Any]]) -> Dict[str, Any]:
    h = hyp["H3"]
    row = next((r for r in vrows if r["method"] == h["method"]), None)
    if row is None or row["false_accept_rate"] is None:
        return {"verdict": "không đánh giá được", "reason": "thiếu dữ liệu kiểm chứng hoặc không có dự đoán sai"}
    far, lo, hi = row["false_accept_rate"], row["false_accept_lo"], row["false_accept_hi"]
    if far >= h["false_accept_min"] and lo > h["lower_ci_min"]:
        v = "ủng hộ"
    elif hi < h["reject_if_upper_ci_below"]:
        v = "bác bỏ"
    else:
        v = "chưa kết luận"
    return {"verdict": v, "false_accept_rate": far, "ci": [lo, hi], "n_wrong": row["n_wrong_pred"],
            "note": "H3 không dùng để khẳng định lợi ích thực tế của kiểm chứng bằng thực thi (đúng theo cấu tạo, xem II.8.7)."}
