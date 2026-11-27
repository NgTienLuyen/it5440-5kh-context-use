"""Thống kê (đề cương II.8.6), chỉ dùng thư viện chuẩn.

  * khoảng tin cậy Wilson cho một tỷ lệ;
  * bootstrap theo mục (mặc định 10.000 lần) cho thống kê bất kỳ trên ma trận mục × cột;
  * McNemar chính xác (hai phía) cho cặp điều kiện trên cùng tập mục;
  * hiệu chỉnh Holm;
  * tính cỡ mẫu theo xấp xỉ chuẩn (tái hiện các số 385/167/160 trong đề cương).
"""
from __future__ import annotations

import math
import random
from statistics import NormalDist
from typing import Callable, Dict, List, Optional, Sequence, Tuple


def wilson(k: int, n: int, level: float = 0.95) -> Tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    z = NormalDist().inv_cdf(0.5 + level / 2)
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    lo = 0.0 if k == 0 else max(0.0, centre - half)
    hi = 1.0 if k == n else min(1.0, centre + half)
    return (lo, hi)


def binom_two_sided_exact(b: int, c: int) -> float:
    """McNemar chính xác: p hai phía của Binomial(b+c, 0.5) cho min(b, c)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    # tổng P(X <= k) tính bằng số nguyên lớn để tránh tràn số
    tail = sum(math.comb(n, i) for i in range(k + 1))
    p = 2.0 * tail / (2 ** n)
    return min(1.0, p)


def mcnemar_exact(a: Sequence[int], b: Sequence[int]) -> Dict[str, float]:
    """a, b là vector 0/1 cùng độ dài (cùng thứ tự mục). `better` = số mục a đúng, b sai; `worse` = ngược lại."""
    better = sum(1 for x, y in zip(a, b) if x == 1 and y == 0)
    worse = sum(1 for x, y in zip(a, b) if x == 0 and y == 1)
    return {"better": better, "worse": worse, "p": binom_two_sided_exact(better, worse)}


def holm(pvals: Dict[str, float]) -> Dict[str, float]:
    """Hiệu chỉnh Holm-Bonferroni; trả về p đã hiệu chỉnh theo khóa."""
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    m = len(items)
    adj: Dict[str, float] = {}
    running = 0.0
    for i, (k, p) in enumerate(items):
        val = min(1.0, (m - i) * p)
        running = max(running, val)
        adj[k] = running
    return adj


def bootstrap(
    n_items: int,
    stat: Callable[[List[int]], float],
    resamples: int = 10000,
    seed: int = 5441,
    level: float = 0.95,
) -> Dict[str, float]:
    """Bootstrap theo mục. `stat` nhận danh sách chỉ số mục (có lặp) và trả về một số."""
    rng = random.Random(seed)
    base = list(range(n_items))
    point = stat(base)
    vals: List[float] = []
    for _ in range(resamples):
        idx = [rng.randrange(n_items) for _ in range(n_items)]
        v = stat(idx)
        if not math.isnan(v):
            vals.append(v)
    vals.sort()
    if not vals:
        return {"point": point, "lo": float("nan"), "hi": float("nan"), "p_two_sided": float("nan")}
    lo = vals[int((1 - level) / 2 * len(vals))]
    hi = vals[min(len(vals) - 1, int((1 + level) / 2 * len(vals)))]
    below = sum(1 for v in vals if v <= 0) / len(vals)
    above = sum(1 for v in vals if v >= 0) / len(vals)
    p = min(1.0, 2 * min(below, above))
    return {"point": point, "lo": lo, "hi": hi, "p_two_sided": p}


def sample_size_two_props(p1: float, p2: float, alpha: float = 0.05, power: float = 0.80) -> int:
    """Số mục mỗi nhóm để phát hiện p1 so với p2 (xấp xỉ chuẩn, hai nhóm độc lập, hai phía)."""
    nd = NormalDist()
    za = nd.inv_cdf(1 - alpha / 2)
    zb = nd.inv_cdf(power)
    n = (za + zb) ** 2 * (p1 * (1 - p1) + p2 * (1 - p2)) / (p1 - p2) ** 2
    return int(math.ceil(n))
