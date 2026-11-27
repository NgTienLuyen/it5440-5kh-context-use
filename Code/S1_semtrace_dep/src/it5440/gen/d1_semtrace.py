"""D1: cài đặt lại SemTrace [2] theo mô tả của bài (đề cương II.8.3).

Hàm nhận số nguyên x, khởi tạo danh sách k phần tử (k ngẫu nhiên trong [4, 10]), rồi gán mỗi
phần tử một giá trị x ± y theo thứ tự ngẫu nhiên. Bài [2] dùng y trong [-100, 99] (hai chữ số);
đề cương dùng ba và bốn chữ số để tránh ghi nhớ số học hai chữ số. `digits=2` tái hiện đúng
khoảng của [2] (dùng cho bước kiểm tra tái lập, II.11.1).

Chỉ cài đặt theo mô tả trong bài; không có mã nguồn của tác giả, nên chi tiết khác có thể có.
"""
from __future__ import annotations

from typing import Any, Dict, List

from ..tokens import heuristic_tokens
from ..util import rng_for
from .names import NamePool
from .utils_lib import make_util


def make_d1_item(
    index: int,
    split: str,
    base_seed: int,
    digits: int = 3,
    pool_tokens: int = 17000,
    k_lo: int = 4,
    k_hi: int = 10,
) -> Dict[str, Any]:
    rng = rng_for("d1", split, base_seed, digits, index)
    names = NamePool(rng)
    target = names.hexname()
    k = rng.randint(k_lo, k_hi)
    if digits == 2:
        ys = [rng.randint(-100, 99) for _ in range(k)]
    else:
        lo, hi = 10 ** (digits - 1), 10 ** digits - 1
        ys = [rng.choice([-1, 1]) * rng.randint(lo, hi) for _ in range(k)]
    order = list(range(k))
    rng.shuffle(order)
    lines = [f"def {target}(x):", "    arr = [" + ", ".join(["0"] * k) + "]"]
    for idx in order:
        y = ys[idx]
        lines.append(f"    arr[{idx}] = x {'+' if y >= 0 else '-'} {abs(y)}")
    lines.append("    return arr")
    src = "\n".join(lines)
    x = rng.randint(10, 99)

    pool: List[Dict[str, Any]] = []
    total = 0.0
    while total < pool_tokens:
        nm, s = make_util(rng, names)
        pool.append({"name": nm, "src": s, "kind": "util"})
        total += heuristic_tokens(s) + 2

    return {
        "dataset": "d1",
        "item_id": f"d1d{digits}-{split}-{index:05d}",
        "split": split,
        "task": "output",
        "target": target,
        "call_args": str(x),
        "answer": repr([x + y for y in ys]),
        "necessary": [{"name": target, "src": src, "kind": "target", "layer": 0}],
        "pool": pool,
        "meta": {"digits": digits, "k": k, "n_pool": len(pool)},
    }
