"""D2: SemTrace-Dep (đề cương II.8.3, Phụ lục A).

Một hàm đích `f` gọi k hàm phụ thuộc xếp theo độ sâu d. Mỗi hàm gồm m phép cộng/trừ với hằng
số ba chữ số ngẫu nhiên; tùy chọn có nhánh chẵn/lẻ để hàm không rút gọn được thành
"đầu vào + hằng số" (khắc phục điểm yếu nêu ở Phụ lục A và đã áp dụng trong pilot).
Hàm gây nhiễu gồm hai loại: `struct` (cùng mẫu, khác hằng số, không được gọi) và `util`
(hàm tiện ích tổng quát). Biến thể gọi gián tiếp (P1, rủi ro R4) làm cho phân tích tĩnh theo
tên bỏ sót một hàm cần thiết.
"""
from __future__ import annotations

import random
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional

from ..tokens import heuristic_tokens
from ..util import rng_for
from .names import NamePool
from .utils_lib import make_util

_VARS = list("abcdefghijklmnopqrstuvw")


@dataclass
class D2Params:
    k: int = 3                 # số hàm phụ thuộc
    depth: int = 2             # độ sâu chuỗi gọi
    m: int = 2                 # số phép cộng/trừ mỗi hàm
    branch: bool = True        # thêm nhánh if chẵn/lẻ
    const_lo: int = 100
    const_hi: int = 999
    noise_mix: float = 0.5     # tỷ lệ hàm gây nhiễu loại `struct`
    pool_tokens: int = 17000   # kích thước kho hàm gây nhiễu (>= độ dài tối đa cần dùng)
    indirect: bool = False     # P1: một lời gọi đi qua bảng điều phối (phân tích tĩnh theo tên bỏ sót)
    x_lo: int = 10
    x_hi: int = 99
    ret: str = "list"         # "list": trả về [v0..vn-1]; "last": chỉ trả về giá trị cuối (một số nguyên, như SemTrace)

    @staticmethod
    def from_dict(d: Dict[str, Any]) -> "D2Params":
        base = D2Params()
        for k, v in d.items():
            if not hasattr(base, k):
                raise ValueError(f"Tham số D2 không hợp lệ: {k}")
            setattr(base, k, v)
        return base


def _sign(rng: random.Random) -> str:
    return rng.choice(["+", "-"])


def _const(rng: random.Random, p: D2Params) -> int:
    return rng.randint(p.const_lo, p.const_hi)


def layer_sizes(k: int, depth: int) -> List[int]:
    """Chia k hàm phụ thuộc vào `depth` tầng, tầng thấp (lá) nhiều hơn."""
    depth = max(1, min(depth, k))
    base, rem = divmod(k, depth)
    return [base + (1 if i < rem else 0) for i in range(depth)]


def make_arith_function(name: str, callee: Optional[str], p: D2Params, rng: random.Random) -> str:
    """Hàm một đối số x: chuỗi m phép cộng/trừ hằng số (+ nhánh chẵn/lẻ), có thể gọi `callee(x)`."""
    lines = [f"def {name}(x):"]
    first = f"{callee}(x)" if callee else "x"
    prev = _VARS[0]
    lines.append(f"    {prev} = {first} {_sign(rng)} {_const(rng, p)}")
    for i in range(1, max(1, p.m)):
        cur = _VARS[i % len(_VARS)]
        lines.append(f"    {cur} = {prev} {_sign(rng)} {_const(rng, p)}")
        prev = cur
    if p.branch:
        nxt = _VARS[max(1, p.m) % len(_VARS)]
        lines.append(f"    if {prev} % 2 == 0:")
        lines.append(f"        {nxt} = {prev} {_sign(rng)} {_const(rng, p)}")
        lines.append("    else:")
        lines.append(f"        {nxt} = {prev} {_sign(rng)} {_const(rng, p)}")
        prev = nxt
    lines.append(f"    return {prev}")
    return "\n".join(lines)


def make_d2_item(index: int, split: str, base_seed: int, params: D2Params) -> Dict[str, Any]:
    rng = rng_for("d2", split, base_seed, index)
    names = NamePool(rng)
    p = params

    # ---- hàm cần thiết ------------------------------------------------------
    sizes = layer_sizes(p.k, p.depth)
    layers: List[List[str]] = []
    deps: List[Dict[str, Any]] = []
    necessary: List[Dict[str, Any]] = []
    called = set()
    for li, size in enumerate(sizes):
        layer_names: List[str] = []
        for j in range(size):
            nm = names.hexname()
            callee = None
            if li > 0:
                prev_layer = layers[li - 1]
                uncalled = [c for c in prev_layer if c not in called]
                callee = uncalled[0] if uncalled else prev_layer[j % len(prev_layer)]
                called.add(callee)
            src = make_arith_function(nm, callee, p, rng)
            layer_names.append(nm)
            deps.append({"name": nm, "layer": li + 1, "callee": callee})
            necessary.append({"name": nm, "src": src, "kind": "dep", "layer": li + 1})
        layers.append(layer_names)
    all_deps = [d["name"] for d in deps]
    roots = [n for n in all_deps if n not in called]

    # ---- hàm đích -----------------------------------------------------------
    target = names.hexname()
    table_name: Optional[str] = None
    table_key: Optional[str] = None
    if p.indirect:
        table_name = names.hexname("tbl_")
        table_key = f"k{rng.getrandbits(12):03x}"
    body = []
    n_roots = len(roots)
    indirect_idx = n_roots - 1 if p.indirect else -1
    for i, r in enumerate(roots):
        callee_expr = f'{table_name}["{table_key}"]' if i == indirect_idx else r
        if i == 0:
            arg = f"x {_sign(rng)} {_const(rng, p)}"
            body.append(f"    v{i} = {callee_expr}({arg})")
        else:
            body.append(f"    v{i} = {callee_expr}(v{i-1}) {_sign(rng)} {_const(rng, p)}")
    if p.ret not in ("list", "last"):
        raise ValueError(f"Tham số D2 'ret' không hợp lệ: {p.ret}")
    if p.ret == "last":
        ret_expr = f"v{n_roots - 1}"
    else:
        ret_expr = "[" + ", ".join(f"v{i}" for i in range(n_roots)) + "]"
    target_src = f"def {target}(x):\n" + "\n".join(body) + f"\n    return {ret_expr}"
    if p.indirect:
        necessary.append(
            {"name": table_name, "src": f'{table_name} = {{"{table_key}": {roots[indirect_idx]}}}', "kind": "table", "layer": 0}
        )
    necessary.append({"name": target, "src": target_src, "kind": "target", "layer": 0})

    # ---- hàm gây nhiễu --------------------------------------------------------
    pool: List[Dict[str, Any]] = []
    struct_names: List[str] = []
    total = 0.0
    while total < p.pool_tokens:
        if rng.random() < p.noise_mix:
            nm = names.hexname()
            callee = rng.choice(struct_names) if struct_names and rng.random() < 0.4 else None
            src = make_arith_function(nm, callee, p, rng)
            struct_names.append(nm)
            kind = "struct"
        else:
            nm, src = make_util(rng, names)
            kind = "util"
        pool.append({"name": nm, "src": src, "kind": kind})
        total += heuristic_tokens(src) + 2

    x = rng.randint(p.x_lo, p.x_hi)
    return {
        "dataset": "d2",
        "item_id": f"d2-{split}-{index:05d}",
        "split": split,
        "task": "output",
        "target": target,
        "call_args": str(x),
        "answer": None,  # được bộ dựng tập dữ liệu điền sau khi thực thi và kiểm chéo
        "necessary": necessary,
        "pool": pool,
        "meta": {
            "params": asdict(p),
            "deps": deps,
            "roots": roots,
            "table": table_name,
            "n_pool": len(pool),
        },
    }


def necessary_source(item: Dict[str, Any]) -> str:
    return "\n\n".join(n["src"] for n in item["necessary"])
