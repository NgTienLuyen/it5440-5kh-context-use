"""D3: tập con CRUXEval (dự đoán đầu ra) làm đối chứng độ nhạy thấp (đề cương II.8.3, ưu tiên P1).

Cần tệp `cruxeval.jsonl` (trường `code`, `input`, `output`, `id`). Tải bằng
`python run.py fetch-crux` (nguồn: github.com/facebookresearch/cruxeval, giấy phép MIT theo
kho của tác giả; nhóm cần tự xác nhận trước khi phân phối lại).

Hàm đích và hàm gây nhiễu (các hàm CRUXEval khác) được đổi tên từ `f` sang `fn_xxxx` duy nhất
để cùng một khuôn lời nhắc dùng được cho D1/D2/D3. Chỉ giữ hàm đơn lẻ không import.
"""
from __future__ import annotations

import ast
from typing import Any, Dict, List, Optional

from ..tokens import heuristic_tokens
from ..util import read_jsonl, rng_for
from .names import NamePool


class _Rename(ast.NodeTransformer):
    def __init__(self, new: str):
        self.new = new

    def visit_FunctionDef(self, node: ast.FunctionDef):  # noqa: N802
        if node.name == "f":
            node.name = self.new
        self.generic_visit(node)
        return node

    def visit_Name(self, node: ast.Name):  # noqa: N802
        if node.id == "f":
            node.id = self.new
        return node


def rename_f(code: str, new: str) -> str:
    tree = ast.parse(code)
    tree = _Rename(new).visit(tree)
    ast.fix_missing_locations(tree)
    return ast.unparse(tree)


def load_valid_records(path: str) -> List[Dict[str, Any]]:
    out = []
    for rec in read_jsonl(path):
        code = rec.get("code", "")
        try:
            tree = ast.parse(code)
        except SyntaxError:
            continue
        if len(tree.body) != 1 or not isinstance(tree.body[0], ast.FunctionDef) or tree.body[0].name != "f":
            continue
        try:
            ast.literal_eval(rec["output"])
        except Exception:
            continue
        out.append(rec)
    return out


def split_ids(records: List[Dict[str, Any]], split: str, partition_seed: int, dev_fraction: float = 0.30) -> List[Dict[str, Any]]:
    """Chia cố định theo hạt giống: dev và test không giao nhau (cùng một hàm không xuất hiện ở cả hai)."""
    rng = rng_for("d3-partition", partition_seed)
    idx = list(range(len(records)))
    rng.shuffle(idx)
    cut = int(len(idx) * dev_fraction)
    chosen = idx[:cut] if split == "dev" else idx[cut:]
    return [records[i] for i in chosen]


def make_d3_item(
    index: int,
    split: str,
    base_seed: int,
    targets: List[Dict[str, Any]],
    all_records: List[Dict[str, Any]],
    pool_tokens: int = 17000,
) -> Optional[Dict[str, Any]]:
    if index >= len(targets):
        return None
    rng = rng_for("d3", split, base_seed, index)
    names = NamePool(rng)
    rec = targets[index]
    target = names.hexname()
    tsrc = rename_f(rec["code"], target)

    others = [r for r in all_records if r["id"] != rec["id"]]
    rng.shuffle(others)
    pool: List[Dict[str, Any]] = []
    total = 0.0
    for r in others:
        if total >= pool_tokens:
            break
        nm = names.hexname()
        s = rename_f(r["code"], nm)
        pool.append({"name": nm, "src": s, "kind": "crux"})
        total += heuristic_tokens(s) + 2
    return {
        "dataset": "d3",
        "item_id": f"d3-{split}-{index:05d}",
        "split": split,
        "task": "output",
        "target": target,
        "call_args": rec["input"],
        "answer": rec["output"],
        "necessary": [{"name": target, "src": tsrc, "kind": "target", "layer": 0}],
        "pool": pool,
        "meta": {"crux_id": rec["id"], "n_pool": len(pool)},
    }
