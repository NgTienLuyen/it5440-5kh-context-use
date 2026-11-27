"""Phân tích sai bằng chương trình phản thực (đề cương II.8.6, mục "Phân tích sai").

Với mỗi dự đoán sai trên D2, tạo các chương trình phản thực từ mã cần thiết của mục rồi xem dự đoán khớp kịch
bản nào (theo tinh thần phép đối chứng của [2]):
  skip_call(g)  : bỏ lời gọi tới hàm phụ thuộc g (coi g(a) = a)  -> mô hình "bỏ qua" hàm phụ thuộc;
  drop_line(g,i): bỏ dòng thứ i trong hàm g                      -> mô hình "quên" một dòng;
  flip_sign(g,i): đổi dấu phép cộng/trừ ở dòng i của g            -> nhầm dấu;
  branch_swap(g): đảo nhánh chẵn/lẻ                               -> nhầm nhánh.
Chương trình phản thực được tính bằng bộ thông dịch AST (không `exec`). Nếu nhiều kịch bản cùng khớp, ghi nhận
tất cả; nếu không khớp, nhãn "no_match". Đây là gán nguyên nhân gần đúng, không phải bằng chứng cơ chế.
"""
from __future__ import annotations

import ast
import copy
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

from ..gen import interp
from ..gen.build import strict_eq


def _compile_variants(item: Dict[str, Any]) -> List[Tuple[str, str]]:
    """Trả về [(nhãn, mã nguồn biến đổi)] từ các hàm cần thiết của mục."""
    nec = item["necessary"]
    srcs = {n["name"]: n["src"] for n in nec}
    names = [n["name"] for n in nec]
    deps = [n["name"] for n in nec if n.get("kind") == "dep"]
    out: List[Tuple[str, str]] = []

    def full(replacement: Dict[str, str]) -> str:
        return "\n\n".join(replacement.get(n, srcs[n]) for n in names)

    # skip_call(g): thay mọi lời gọi g(arg) bằng arg
    class Skip(ast.NodeTransformer):
        def __init__(self, g: str):
            self.g = g

        def visit_Call(self, node: ast.Call):  # noqa: N802
            self.generic_visit(node)
            if isinstance(node.func, ast.Name) and node.func.id == self.g and len(node.args) == 1:
                return node.args[0]
            return node

    for g in deps:
        mod = {}
        for n in names:
            tree = ast.parse(srcs[n])
            tree = Skip(g).visit(tree)
            ast.fix_missing_locations(tree)
            mod[n] = ast.unparse(tree)
        out.append((f"skip_call({g})", full(mod)))

    # drop_line / flip_sign / branch_swap trong từng hàm phụ thuộc
    for g in deps:
        tree = ast.parse(srcs[g])
        fn = tree.body[0]
        assert isinstance(fn, ast.FunctionDef)
        for i, stmt in enumerate(fn.body):
            if isinstance(stmt, ast.Assign):
                t2 = copy.deepcopy(tree)
                f2 = t2.body[0]
                # thay dòng i bằng gán biến = giá trị biến trước (bỏ phép tính) - giữ nguyên vế trái
                prev = None
                for s in f2.body[:i][::-1]:
                    if isinstance(s, ast.Assign) and isinstance(s.targets[0], ast.Name):
                        prev = s.targets[0].id
                        break
                src_expr = ast.Name(id=prev if prev else "x", ctx=ast.Load())
                f2.body[i] = ast.Assign(targets=stmt.targets, value=src_expr)
                ast.fix_missing_locations(t2)
                out.append((f"drop_line({g},{i})", full({g: ast.unparse(t2)})))
                # flip_sign
                t3 = copy.deepcopy(tree)
                s3 = t3.body[0].body[i]
                if isinstance(s3.value, ast.BinOp) and isinstance(s3.value.op, (ast.Add, ast.Sub)):
                    s3.value.op = ast.Sub() if isinstance(s3.value.op, ast.Add) else ast.Add()
                    ast.fix_missing_locations(t3)
                    out.append((f"flip_sign({g},{i})", full({g: ast.unparse(t3)})))
            if isinstance(stmt, ast.If):
                t4 = copy.deepcopy(tree)
                s4 = t4.body[0].body[i]
                s4.body, s4.orelse = s4.orelse, s4.body
                ast.fix_missing_locations(t4)
                out.append((f"branch_swap({g})", full({g: ast.unparse(t4)})))
    return out


def _args(call_args: str) -> List[Any]:
    node = ast.parse(f"f({call_args})", mode="eval").body
    return [ast.literal_eval(a) for a in node.args]  # type: ignore[attr-defined]


def attribute_error(item: Dict[str, Any], pred_repr: Optional[str]) -> Dict[str, Any]:
    if pred_repr is None:
        return {"category": "unparsed", "matches": []}
    try:
        pred = ast.literal_eval(pred_repr)
    except Exception:  # noqa: BLE001
        return {"category": "unparsed", "matches": []}
    matches: List[str] = []
    for label, src in _compile_variants(item):
        try:
            val = interp.evaluate(src, item["target"], _args(item["call_args"]))
        except Exception:  # noqa: BLE001
            continue
        if strict_eq(val, pred):
            matches.append(label)
    if not matches:
        return {"category": "no_match", "matches": []}
    kinds = sorted({m.split("(")[0] for m in matches})
    return {"category": kinds[0] if len(kinds) == 1 else "ambiguous", "matches": matches}


def error_table(records: List[Dict[str, Any]], items: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    rows = []
    for r in records:
        if r["correct"] or r["dataset"] != "d2" or r["task"] != "output":
            continue
        a = attribute_error(items[r["item_id"]], r["parsed"])
        if r.get("truncated"):
            a = {"category": "truncated", "matches": []}
        rows.append({"model": r["model_tag"], "cond": r["cond"], "L": r["L"], "pos": r["pos"], "item_id": r["item_id"],
                     "category": a["category"], "matches": ";".join(a["matches"])})
    return rows


def summarize_errors(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    cnt: Dict[Tuple, Counter] = {}
    for r in rows:
        cnt.setdefault((r["model"], r["cond"], r["L"], r["pos"]), Counter())[r["category"]] += 1
    out = []
    for (m, c, L, p), ctr in sorted(cnt.items(), key=lambda kv: tuple("" if x is None else x for x in kv[0])):
        total = sum(ctr.values())
        row = {"model": m, "cond": c, "L": L, "pos": p, "n_wrong": total}
        for cat, v in sorted(ctr.items()):
            row[cat] = v
        out.append(row)
    return out
