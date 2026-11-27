"""Phân tích tĩnh trên cây cú pháp trừu tượng: đồ thị gọi hàm theo tên và bao đóng (C3).

Hai chế độ:
  * "calls": cạnh f -> g khi trong thân f có lời gọi `g(...)` với g là tên trực tiếp.
             Đây là đường cơ sở của đề cương (đồ thị gọi hàm tĩnh theo tên).
             Bỏ sót lời gọi gián tiếp (qua bảng điều phối, hàm truyền như đối số).
  * "refs":  cạnh f -> g khi tên g xuất hiện bất kỳ đâu trong thân f (kể cả không phải lời gọi),
             và bao gồm cả biến cấp module (vd. bảng điều phối). Bắt được gián tiếp theo tên,
             nhưng vẫn bỏ sót tra cứu bằng chuỗi (getattr, eval).
Ngữ cảnh đầu vào là chuỗi mã, KHÔNG dùng metadata của bộ sinh (tránh rò rỉ đáp án; pilot cũng làm vậy).
"""
from __future__ import annotations

import ast
from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class Defn:
    name: str
    kind: str  # "func" | "var"
    src: str
    call_refs: List[str] = field(default_factory=list)
    name_refs: List[str] = field(default_factory=list)


def _ordered_unique(seq) -> List[str]:
    return list(dict.fromkeys(seq))


def parse_defs(text: str) -> Dict[str, Defn]:
    """Các định nghĩa cấp module theo thứ tự xuất hiện. Ném SyntaxError nếu mã không hợp lệ."""
    tree = ast.parse(text)
    lines = text.splitlines()
    defs: Dict[str, Defn] = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            name, kind = node.name, "func"
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name, kind = node.targets[0].id, "var"
        else:
            continue
        src = "\n".join(lines[node.lineno - 1: node.end_lineno])
        calls: List[str] = []
        refs: List[str] = []
        for sub in ast.walk(node):
            if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name):
                calls.append(sub.func.id)
            if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Load):
                refs.append(sub.id)
        defs[name] = Defn(name, kind, src, _ordered_unique(calls), _ordered_unique(refs))
    return defs


def closure(defs: Dict[str, Defn], start: str, mode: str = "calls") -> List[str]:
    """Các định nghĩa đạt tới từ `start`, theo thứ tự callee trước caller (duyệt hậu thứ tự)."""
    if mode not in ("calls", "refs"):
        raise ValueError(f"mode không hợp lệ: {mode}")
    order: List[str] = []
    seen = set()

    def visit(n: str) -> None:
        if n in seen or n not in defs:
            return
        seen.add(n)
        d = defs[n]
        refs = d.call_refs if mode == "calls" else d.name_refs
        for r in refs:
            if r != n:
                visit(r)
        order.append(n)

    visit(start)
    return order
