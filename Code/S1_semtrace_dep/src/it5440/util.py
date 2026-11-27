"""Tiện ích chung: đọc/ghi JSONL, băm, nạp cấu hình, sinh số ngẫu nhiên có hạt giống.

Chỉ dùng thư viện chuẩn của Python (>= 3.9).
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import threading
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List

_LOCKS: Dict[str, threading.Lock] = {}


def project_root() -> Path:
    """Thư mục gốc của dự án (chứa configs/, data/, logs/...)."""
    return Path(__file__).resolve().parents[2]


def resolve(path: str | os.PathLike) -> Path:
    """Đường dẫn tương đối được hiểu theo thư mục gốc dự án."""
    p = Path(path)
    return p if p.is_absolute() else project_root() / p


def sha1(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rng_for(*parts: Any) -> random.Random:
    """Bộ sinh ngẫu nhiên tất định theo chuỗi khóa (khoá kiểu str được băm bằng sha512)."""
    return random.Random("|".join(str(p) for p in parts))


def load_json(path: str | os.PathLike) -> Any:
    with open(resolve(path), "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: str | os.PathLike, obj: Any) -> None:
    p = resolve(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, sort_keys=False)
        f.write("\n")


def iter_jsonl(path: str | os.PathLike) -> Iterator[Dict[str, Any]]:
    p = resolve(path)
    if not p.exists():
        return
    with open(p, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)


def read_jsonl(path: str | os.PathLike) -> List[Dict[str, Any]]:
    return list(iter_jsonl(path))


def write_jsonl(path: str | os.PathLike, rows: Iterable[Dict[str, Any]]) -> int:
    p = resolve(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with open(p, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            n += 1
    return n


def append_jsonl(path: str | os.PathLike, row: Dict[str, Any]) -> None:
    """Ghi thêm một dòng, an toàn khi nhiều luồng cùng ghi."""
    p = resolve(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    lock = _LOCKS.setdefault(str(p), threading.Lock())
    with lock:
        with open(p, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()


def pct(x: float) -> str:
    return f"{100.0 * x:.1f}%"
