"""Bộ đánh giá thứ hai, viết độc lập: thông dịch tập con Python dựa trên cây cú pháp.

Mục đích (đề cương II.8.3): đối chiếu đáp án lấy bằng `exec` với một bộ đánh giá không dùng
`exec`, để phát hiện lỗi của bộ sinh. Cũng dùng cho phân tích sai bằng chương trình phản thực
(không cần chạy mã lạ). Tập con hỗ trợ đủ cho D1/D2:
  gán (tên, phần tử danh sách/từ điển), gán tăng cường, if/else, return, biểu thức số học,
  so sánh, danh sách/tuple/từ điển, truy cập phần tử, gọi hàm theo tên hoặc qua phần tử.
Nếu gặp cú pháp ngoài tập con, ném `Unsupported`.
"""
from __future__ import annotations

import ast
import operator
from typing import Any, Dict, List, Optional

_BIN = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
}
_CMP = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
}


class Unsupported(Exception):
    pass


class StepLimit(Exception):
    pass


class _Return(Exception):
    def __init__(self, value: Any):
        self.value = value


class Interp:
    def __init__(self, source: str, max_steps: int = 200000):
        self.tree = ast.parse(source)
        self.funcs: Dict[str, ast.FunctionDef] = {}
        self.globals: Dict[str, Any] = {}
        self.steps = 0
        self.max_steps = max_steps
        for node in self.tree.body:
            if isinstance(node, ast.FunctionDef):
                self.funcs[node.name] = node
        # biến toàn cục (vd. bảng điều phối) được tính theo thứ tự xuất hiện
        for node in self.tree.body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                self.globals[node.targets[0].id] = self._eval(node.value, self.globals)
            elif isinstance(node, (ast.FunctionDef, ast.Import, ast.ImportFrom)):
                continue
            elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
                continue
            else:
                raise Unsupported(f"câu lệnh cấp module: {type(node).__name__}")

    # ------------------------------------------------------------------
    def call(self, name: str, args: List[Any]) -> Any:
        fn = self.funcs.get(name)
        if fn is None:
            raise Unsupported(f"hàm chưa định nghĩa: {name}")
        params = [a.arg for a in fn.args.args]
        if len(params) != len(args):
            raise Unsupported(f"sai số đối số khi gọi {name}")
        env = dict(zip(params, args))
        try:
            for stmt in fn.body:
                self._exec(stmt, env)
        except _Return as r:
            return r.value
        return None

    def _tick(self) -> None:
        self.steps += 1
        if self.steps > self.max_steps:
            raise StepLimit("vượt giới hạn số bước")

    def _exec(self, node: ast.stmt, env: Dict[str, Any]) -> None:
        self._tick()
        if isinstance(node, ast.Assign):
            if len(node.targets) != 1:
                raise Unsupported("gán nhiều đích")
            value = self._eval(node.value, env)
            self._store(node.targets[0], value, env)
        elif isinstance(node, ast.AugAssign):
            op = _BIN.get(type(node.op))
            if op is None:
                raise Unsupported("toán tử gán tăng cường")
            cur = self._eval(node.target, env)
            self._store(node.target, op(cur, self._eval(node.value, env)), env)
        elif isinstance(node, ast.If):
            body = node.body if self._eval(node.test, env) else node.orelse
            for s in body:
                self._exec(s, env)
        elif isinstance(node, ast.Return):
            raise _Return(self._eval(node.value, env) if node.value is not None else None)
        elif isinstance(node, ast.Expr):
            if not isinstance(node.value, ast.Constant):
                self._eval(node.value, env)
        elif isinstance(node, ast.Pass):
            return
        else:
            raise Unsupported(f"câu lệnh: {type(node).__name__}")

    def _store(self, target: ast.expr, value: Any, env: Dict[str, Any]) -> None:
        if isinstance(target, ast.Name):
            env[target.id] = value
        elif isinstance(target, ast.Subscript):
            container = self._eval(target.value, env)
            container[self._eval(target.slice, env)] = value
        else:
            raise Unsupported(f"đích gán: {type(target).__name__}")

    def _eval(self, node: ast.expr, env: Dict[str, Any]) -> Any:
        self._tick()
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            if node.id in env:
                return env[node.id]
            if node.id in self.globals:
                return self.globals[node.id]
            if node.id in self.funcs:
                return ("__fn__", node.id)
            raise Unsupported(f"tên chưa định nghĩa: {node.id}")
        if isinstance(node, ast.BinOp):
            op = _BIN.get(type(node.op))
            if op is None:
                raise Unsupported("toán tử hai ngôi")
            return op(self._eval(node.left, env), self._eval(node.right, env))
        if isinstance(node, ast.UnaryOp):
            v = self._eval(node.operand, env)
            if isinstance(node.op, ast.USub):
                return -v
            if isinstance(node.op, ast.UAdd):
                return +v
            if isinstance(node.op, ast.Not):
                return not v
            raise Unsupported("toán tử một ngôi")
        if isinstance(node, ast.Compare):
            left = self._eval(node.left, env)
            for op, comp in zip(node.ops, node.comparators):
                f = _CMP.get(type(op))
                if f is None:
                    raise Unsupported("toán tử so sánh")
                right = self._eval(comp, env)
                if not f(left, right):
                    return False
                left = right
            return True
        if isinstance(node, ast.BoolOp):
            vals = [self._eval(v, env) for v in node.values]
            return all(vals) if isinstance(node.op, ast.And) else any(vals)
        if isinstance(node, ast.List):
            return [self._eval(e, env) for e in node.elts]
        if isinstance(node, ast.Tuple):
            return tuple(self._eval(e, env) for e in node.elts)
        if isinstance(node, ast.Dict):
            return {self._eval(k, env): self._eval(v, env) for k, v in zip(node.keys, node.values)}
        if isinstance(node, ast.Subscript):
            return self._eval(node.value, env)[self._eval(node.slice, env)]
        if isinstance(node, ast.Call):
            if node.keywords:
                raise Unsupported("đối số từ khóa")
            args = [self._eval(a, env) for a in node.args]
            if isinstance(node.func, ast.Name):
                fname: Optional[str] = node.func.id
                if fname in env and isinstance(env[fname], tuple) and env[fname][:1] == ("__fn__",):
                    fname = env[fname][1]
                return self.call(fname, args)  # type: ignore[arg-type]
            callee = self._eval(node.func, env)
            if isinstance(callee, tuple) and callee[:1] == ("__fn__",):
                return self.call(callee[1], args)
            raise Unsupported("lời gọi hàm không xác định được")
        raise Unsupported(f"biểu thức: {type(node).__name__}")


def evaluate(source: str, fname: str, args: List[Any], max_steps: int = 200000) -> Any:
    return Interp(source, max_steps=max_steps).call(fname, args)
