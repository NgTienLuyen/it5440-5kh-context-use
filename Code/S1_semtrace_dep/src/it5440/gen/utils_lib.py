"""Thư viện hàm tiện ích tổng quát do nhóm tự viết, dùng làm hàm gây nhiễu.

Không lấy từ nguồn ngoài nên không vướng giấy phép (đề cương II.8.3 yêu cầu kiểm tra giấy phép
nếu dùng CodeSearchNet). Hạn chế đã biết: các mẫu lặp lại với hằng số và tên khác nhau, nên
đa dạng thấp hơn CodeSearchNet; điều này cần nêu trong mục Mối đe dọa hợp lệ của bài báo.
Có thể thay bằng nguồn ngoài qua `--distractors-file` (JSONL, trường `code`).
"""
from __future__ import annotations

import random
from typing import List, Tuple

from .names import NamePool

# (tên gốc, mẫu mã). Các placeholder: {name} {a} {b} {c} {s}
_TEMPLATES: List[Tuple[str, str]] = [
    ("clip_over", """def {name}(items, limit):
    out = []
    for it in items:
        if it > limit:
            out.append(it - limit)
        else:
            out.append(it)
    return out"""),
    ("split_clean", """def {name}(text):
    parts = text.split("{s}")
    return [p.strip() for p in parts if p.strip()]"""),
    ("euclid_dist", """def {name}(a, b):
    if len(a) != len(b):
        raise ValueError("length mismatch")
    total = 0
    for x, y in zip(a, b):
        total += (x - y) ** 2
    return total ** 0.5"""),
    ("nested_get", """def {name}(data, path, default=None):
    cur = data
    for key in path:
        if isinstance(cur, dict) and key in cur:
            cur = cur[key]
        else:
            return default
    return cur"""),
    ("fib_upto", """def {name}(n):
    seq = [0, 1]
    while len(seq) < n:
        seq.append(seq[-1] + seq[-2])
    return seq[:n]"""),
    ("is_pal", """def {name}(text):
    cleaned = [ch.lower() for ch in text if ch.isalnum()]
    return cleaned == cleaned[::-1]"""),
    ("flatten_all", """def {name}(values):
    flat = []
    for v in values:
        if isinstance(v, (list, tuple)):
            flat.extend({name}(v))
        else:
            flat.append(v)
    return flat"""),
    ("chunk_list", """def {name}(seq, size={a}):
    if size <= 0:
        raise ValueError("size must be positive")
    return [seq[i:i + size] for i in range(0, len(seq), size)]"""),
    ("moving_avg", """def {name}(xs, window={b}):
    out = []
    for i in range(len(xs) - window + 1):
        out.append(sum(xs[i:i + window]) / window)
    return out"""),
    ("dedupe_keep", """def {name}(items):
    seen = set()
    result = []
    for it in items:
        if it not in seen:
            seen.add(it)
            result.append(it)
    return result"""),
    ("word_freq", """def {name}(text):
    counts = {}
    for w in text.lower().split():
        w = w.strip(".,;:!?")
        if w:
            counts[w] = counts.get(w, 0) + 1
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))"""),
    ("bin_search", """def {name}(arr, target):
    lo, hi = 0, len(arr) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if arr[mid] == target:
            return mid
        if arr[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1"""),
    ("transpose", """def {name}(matrix):
    if not matrix:
        return []
    return [[row[j] for row in matrix] for j in range(len(matrix[0]))]"""),
    ("clamp_val", """def {name}(v, lo={a}, hi={c}):
    if lo > hi:
        lo, hi = hi, lo
    return max(lo, min(hi, v))"""),
    ("join_parts", """def {name}(*parts):
    pieces = []
    for p in parts:
        p = str(p).strip("/")
        if p:
            pieces.append(p)
    return "/".join(pieces)"""),
    ("parse_pairs", """def {name}(line):
    result = {}
    for chunk in line.split("{s}"):
        if "=" in chunk:
            k, v = chunk.split("=", 1)
            result[k.strip()] = v.strip()
    return result"""),
    ("rolling_sum", """def {name}(data):
    h = {c}
    for byte in data:
        h = (h * 31 + byte) % 65521
    return h"""),
    ("merge_maps", """def {name}(base, extra):
    merged = dict(base)
    for k, v in extra.items():
        if k in merged and isinstance(merged[k], dict) and isinstance(v, dict):
            merged[k] = {name}(merged[k], v)
        else:
            merged[k] = v
    return merged"""),
    ("bubble", """def {name}(values):
    arr = list(values)
    n = len(arr)
    for i in range(n):
        for j in range(0, n - i - 1):
            if arr[j] > arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
    return arr"""),
    ("gcd_all", """def {name}(nums):
    g = 0
    for n in nums:
        a, b = g, abs(n)
        while b:
            a, b = b, a % b
        g = a
    return g"""),
    ("shift_text", """def {name}(text, k={b}):
    out = []
    for ch in text:
        if "a" <= ch <= "z":
            out.append(chr((ord(ch) - 97 + k) % 26 + 97))
        else:
            out.append(ch)
    return "".join(out)"""),
    ("count_vowels", """def {name}(text):
    total = 0
    for ch in text.lower():
        if ch in "aeiou":
            total += 1
    return total"""),
    ("rle_encode", """def {name}(text):
    if not text:
        return []
    out = []
    prev, run = text[0], 1
    for ch in text[1:]:
        if ch == prev:
            run += 1
        else:
            out.append((prev, run))
            prev, run = ch, 1
    out.append((prev, run))
    return out"""),
    ("check_mail", """def {name}(addr):
    if addr.count("@") != 1:
        return False
    user, host = addr.split("@")
    return bool(user) and "." in host and not host.startswith(".")"""),
    ("batches", """def {name}(iterable, n={b}):
    batch = []
    for item in iterable:
        batch.append(item)
        if len(batch) == n:
            yield batch
            batch = []
    if batch:
        yield batch"""),
    ("dict_depth", """def {name}(d):
    if not isinstance(d, dict) or not d:
        return 0
    return 1 + max({name}(v) for v in d.values())"""),
    ("title_words", """def {name}(text):
    return " ".join(w[:1].upper() + w[1:].lower() for w in text.split())"""),
    ("prefix_sums", """def {name}(xs):
    acc = 0
    out = []
    for v in xs:
        acc += v
        out.append(acc)
    return out"""),
    ("scale_rows", """def {name}(rows, factor={a}):
    scaled = []
    for row in rows:
        scaled.append([cell * factor for cell in row])
    return scaled"""),
    ("tail_lines", """def {name}(text, count={b}):
    lines = text.splitlines()
    return lines[-count:] if count > 0 else []"""),
    ("median_of", """def {name}(xs):
    s = sorted(xs)
    n = len(s)
    if n == 0:
        raise ValueError("empty")
    mid = n // 2
    return s[mid] if n % 2 else (s[mid - 1] + s[mid]) / 2"""),
]

_SEPS = [",", ";", "|", ":", "&"]


def make_util(rng: random.Random, names: NamePool) -> Tuple[str, str]:
    """Sinh một hàm tiện ích. Trả về (tên hàm, mã nguồn)."""
    base, tpl = rng.choice(_TEMPLATES)
    name = names.descriptive(base)
    # Dùng replace (không dùng str.format) vì mẫu chứa dấu ngoặc nhọn của dict trống.
    src = tpl
    for key, val in (
        ("{name}", name),
        ("{a}", str(rng.randint(2, 9))),
        ("{b}", str(rng.randint(2, 7))),
        ("{c}", str(rng.randint(10, 999))),
        ("{s}", rng.choice(_SEPS)),
    ):
        src = src.replace(key, val)
    return name, src


def n_templates() -> int:
    return len(_TEMPLATES)
