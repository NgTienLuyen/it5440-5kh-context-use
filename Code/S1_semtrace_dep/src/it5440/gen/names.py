"""Cấp tên hàm duy nhất cho một mục dữ liệu.

Bài học từ pilot: một hàm gây nhiễu nhận ngẫu nhiên cùng tên với hàm đích (fn_810b) làm
đáp án lưu sẵn sai. Mọi tên trong một mục (hàm đích, hàm phụ thuộc, hàm gây nhiễu) đều đi
qua cùng một `NamePool`, không bao giờ cấp lại tên đã dùng.
"""
from __future__ import annotations

import keyword
import random
from typing import Set

_RESERVED = set(keyword.kwlist) | {"f", "x", "arr", "self"}


class NamePool:
    def __init__(self, rng: random.Random):
        self.rng = rng
        self.used: Set[str] = set()

    def reserve(self, name: str) -> None:
        self.used.add(name)

    def hexname(self, prefix: str = "fn_", width: int = 4) -> str:
        while True:
            name = f"{prefix}{self.rng.getrandbits(4 * width):0{width}x}"
            if name not in self.used and name not in _RESERVED:
                self.used.add(name)
                return name

    def descriptive(self, base: str) -> str:
        """Tên mô tả (vd. clamp_values_9c1e) có hậu tố ngẫu nhiên để không trùng."""
        while True:
            name = f"{base}_{self.rng.getrandbits(16):04x}"
            if name not in self.used and name not in _RESERVED:
                self.used.add(name)
                return name
