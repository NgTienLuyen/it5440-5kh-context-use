"""Đếm token.

Bài học từ pilot: bộ đếm ước lượng thấp (tham số 2000 token thực tế sinh lời nhắc ~3,7k token).
Vì vậy:
  * bộ đếm mặc định là ước lượng theo mẫu (heuristic) có hệ số `scale` có thể hiệu chỉnh;
  * mỗi truy vấn ghi cả số token ước lượng lẫn số token THẬT do máy chủ trả về;
  * lệnh `python run.py calibrate` đề xuất `token_scale` từ nhật ký thật.

Nếu cài được `tiktoken`, có thể dùng "tiktoken:cl100k_base" (chỉ là xấp xỉ cho mô hình khác).
"""
from __future__ import annotations

import math
import re
from typing import Callable

# từ (chữ cái), số, xuống dòng + thụt lề, dấu câu đơn lẻ; khoảng trắng giữa các token
# không tính (BPE thường gộp khoảng trắng vào token đứng sau).
_PIECE = re.compile(r"[A-Za-z]+|\d+|\n[ \t]*|[^\sA-Za-z\d]")


def heuristic_tokens(text: str) -> float:
    n = 0.0
    for m in _PIECE.finditer(text):
        t = m.group(0)
        c = t[0]
        if c.isalpha():
            n += max(1, math.ceil(len(t) / 5.0))
        elif c.isdigit():
            n += math.ceil(len(t) / 3.0)
        else:
            n += 1
    return n


def make_counter(spec: str = "heuristic", scale: float = 1.0) -> Callable[[str], int]:
    """Trả về hàm đếm token. spec: 'heuristic' | 'chars:<k>' | 'tiktoken:<tên bộ mã hoá>'."""
    if spec == "heuristic":
        return lambda s: int(math.ceil(heuristic_tokens(s) * scale))
    if spec.startswith("chars:"):
        k = float(spec.split(":", 1)[1])
        return lambda s: int(math.ceil(len(s) / k * scale))
    if spec.startswith("tiktoken:"):
        import tiktoken  # type: ignore

        enc = tiktoken.get_encoding(spec.split(":", 1)[1])
        return lambda s: int(math.ceil(len(enc.encode(s, disallowed_special=())) * scale))
    raise ValueError(f"Bộ đếm token không hợp lệ: {spec}")
