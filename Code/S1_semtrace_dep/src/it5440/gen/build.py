"""Dựng tập dữ liệu từ cấu hình, kiểm chéo đáp án bằng hai bộ đánh giá (exec và thông dịch AST).

Quy tắc (đề cương II.8.3): mọi mục có đáp án exec khác đáp án thông dịch bị loại và ghi nhật ký
(`<out>.dropped.jsonl`). Hai tập dev/test dùng hạt giống khác nhau (configs/seeds.json).
"""
from __future__ import annotations

import ast
import json
import os
from typing import Any, Dict, List, Optional

from ..sandbox import run_python
from ..util import append_jsonl, load_json, resolve, write_jsonl
from . import interp
from .d1_semtrace import make_d1_item
from .d2_dep import D2Params, make_d2_item, necessary_source
from .d3_crux import load_valid_records, make_d3_item, split_ids


def _literal(s: str) -> Any:
    return ast.literal_eval(s)


def strict_eq(a: Any, b: Any) -> bool:
    """So sánh chặt: cùng kiểu và cùng giá trị (1 != True, 1 != 1.0), đệ quy trong list/tuple/dict."""
    if type(a) is not type(b):
        return False
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(strict_eq(x, y) for x, y in zip(a, b))
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(strict_eq(a[k], b[k]) for k in a)
    return a == b


def _eval_args(call_args: str) -> List[Any]:
    node = ast.parse(f"f({call_args})", mode="eval").body
    return [ast.literal_eval(a) for a in node.args]  # type: ignore[attr-defined]


def verify_d2_like(item: Dict[str, Any]) -> Optional[str]:
    """Điền `answer` bằng exec, đối chiếu thông dịch AST. Trả về lý do loại hoặc None nếu đạt."""
    src = necessary_source(item)
    expr = f"{item['target']}({item['call_args']})"
    res = run_python(src, expr, timeout=10)
    if not res["ok"]:
        return f"exec lỗi: {res['error']}"
    try:
        v_interp = interp.evaluate(src, item["target"], _eval_args(item["call_args"]))
    except Exception as e:  # noqa: BLE001
        return f"thông dịch lỗi: {type(e).__name__}: {e}"
    if not strict_eq(_literal(res["value"]), v_interp):
        return f"exec={res['value']} khác thông dịch={v_interp!r}"
    item["answer"] = res["value"]
    return None


def verify_d1(item: Dict[str, Any]) -> Optional[str]:
    src = item["necessary"][0]["src"]
    expr = f"{item['target']}({item['call_args']})"
    res = run_python(src, expr, timeout=10)
    if not res["ok"]:
        return f"exec lỗi: {res['error']}"
    try:
        v_interp = interp.evaluate(src, item["target"], _eval_args(item["call_args"]))
    except Exception as e:  # noqa: BLE001
        return f"thông dịch lỗi: {type(e).__name__}: {e}"
    ans = _literal(item["answer"])
    if not (strict_eq(_literal(res["value"]), ans) and strict_eq(v_interp, ans)):
        return f"đáp án sinh={item['answer']} exec={res['value']} thông dịch={v_interp!r}"
    return None


def verify_d3(item: Dict[str, Any]) -> Optional[str]:
    src = item["necessary"][0]["src"]
    expr = f"{item['target']}({item['call_args']})"
    res = run_python(src, expr, timeout=10)
    if not res["ok"]:
        return f"exec lỗi: {res['error']}"
    if not strict_eq(_literal(res["value"]), _literal(item["answer"])):
        return f"exec={res['value']} khác đầu ra CRUXEval={item['answer']}"
    return None


def _d2_params_for(params: Dict[str, Any], idx: int) -> Dict[str, Any]:
    """`k` và `depth` có thể là danh sách (đề cương II.8.3: k∈{3,5}, d∈{1,2}). Khi đó mục thứ idx lấy tổ hợp
    thứ (idx mod số tổ hợp) của tích Descartes, nên các tổ hợp cân bằng trong mỗi tập dữ liệu."""
    ks = params.get("k", 3)
    ds = params.get("depth", 2)
    ks = ks if isinstance(ks, list) else [ks]
    ds = ds if isinstance(ds, list) else [ds]
    combos = [(k, d) for k in ks for d in ds]
    k, d = combos[idx % len(combos)]
    out = dict(params)
    out["k"], out["depth"] = k, d
    return out


def build(cfg: Dict[str, Any], split: str, out: Optional[str] = None, n: Optional[int] = None) -> Dict[str, Any]:
    """cfg: {"dataset": "d1"|"d2"|"d3", "n": 50, "params": {...}, "out": "data/{split}/x.jsonl"}"""
    seeds = load_json("configs/seeds.json")
    base_seed = seeds[split]
    dataset = cfg["dataset"]
    n = n or cfg["n"]
    out_path = out or cfg["out"].replace("{split}", split)
    drop_path = str(out_path) + ".dropped.jsonl"
    if resolve(drop_path).exists():
        os.remove(resolve(drop_path))
    params = cfg.get("params", {})
    items: List[Dict[str, Any]] = []
    dropped = 0
    idx = 0

    targets = all_records = None
    if dataset == "d3":
        crux_path = cfg.get("crux_file", "data/external/cruxeval.jsonl")
        if not resolve(crux_path).exists():
            raise FileNotFoundError(f"Thiếu {crux_path}. Chạy: python run.py fetch-crux")
        all_records = load_valid_records(crux_path)
        targets = split_ids(all_records, split, seeds["d3_partition"])

    while len(items) < n:
        if dataset == "d2":
            item = make_d2_item(idx, split, base_seed, D2Params.from_dict(_d2_params_for(params, idx)))
            reason = verify_d2_like(item)
        elif dataset == "d1":
            item = make_d1_item(
                idx, split, base_seed, digits=params.get("digits", 3),
                pool_tokens=params.get("pool_tokens", 17000),
            )
            reason = verify_d1(item)
        elif dataset == "d3":
            item = make_d3_item(idx, split, base_seed, targets, all_records, pool_tokens=params.get("pool_tokens", 17000))
            if item is None:
                raise RuntimeError(f"Hết hàm CRUXEval hợp lệ cho split={split} sau {len(items)} mục")
            reason = verify_d3(item)
        else:
            raise ValueError(f"dataset không hợp lệ: {dataset}")
        idx += 1
        if reason:
            dropped += 1
            append_jsonl(drop_path, {"item_id": item["item_id"], "reason": reason})
            continue
        items.append(item)
    write_jsonl(out_path, items)
    return {"out": str(out_path), "n": len(items), "dropped": dropped, "generated": idx}
