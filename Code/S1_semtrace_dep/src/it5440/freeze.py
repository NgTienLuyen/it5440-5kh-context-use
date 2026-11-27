"""Đóng băng cấu hình trước khi chạy tập kiểm tra (đề cương II.9.1 bước 5, triết lý khoa học II.7.2).

`freeze` ghi băm SHA-256 của prereg/hypotheses.json, các cấu hình dữ liệu/chạy/kiểm chứng và toàn bộ mã nguồn `src/`
vào prereg/FROZEN.json. `run --split test` từ chối chạy nếu tệp đóng băng thiếu hoặc nội dung đã đổi.
Khuyến nghị: commit Git rồi gắn thẻ (git tag prereg-v1) ngay sau khi freeze.
"""
from __future__ import annotations

import hashlib
import time
from typing import Any, Dict, List, Optional

from .run.runner import git_info
from .util import load_json, project_root, resolve, save_json, sha256_file

DEFAULT_FILES = [
    "prereg/hypotheses.json",
    "configs/seeds.json",
    "configs/data_main.json",
    "configs/data_replication.json",
    "configs/run_main_p0.json",
    "configs/verify_main.json",
]


def src_hash() -> str:
    h = hashlib.sha256()
    root = project_root() / "src"
    for p in sorted(root.rglob("*.py")):
        h.update(str(p.relative_to(root)).encode())
        h.update(sha256_file(p).encode())
    return h.hexdigest()


def freeze(files: Optional[List[str]] = None, note: str = "") -> Dict[str, Any]:
    files = files or DEFAULT_FILES
    missing = [f for f in files if not resolve(f).exists()]
    if missing:
        raise FileNotFoundError(f"Thiếu tệp cần đóng băng: {missing}")
    rec = {
        "frozen_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "note": note,
        "files": {f: sha256_file(resolve(f)) for f in files},
        "src_sha256": src_hash(),
        "git": git_info(),
    }
    save_json("prereg/FROZEN.json", rec)
    return rec


def check_frozen(run_cfg_path: Optional[str] = None) -> List[str]:
    p = resolve("prereg/FROZEN.json")
    if not p.exists():
        return ["Chưa có prereg/FROZEN.json. Chốt ngưỡng trong prereg/hypotheses.json rồi chạy: python run.py freeze"]
    rec = load_json("prereg/FROZEN.json")
    problems = []
    for f, h in rec["files"].items():
        if not resolve(f).exists():
            problems.append(f"{f}: không còn tồn tại")
        elif sha256_file(resolve(f)) != h:
            problems.append(f"{f}: nội dung đã thay đổi sau khi đóng băng")
    if src_hash() != rec["src_sha256"]:
        problems.append("mã nguồn src/ đã thay đổi sau khi đóng băng")
    if run_cfg_path:
        norm = run_cfg_path.replace("\\", "/")
        if not any(norm.endswith(f) for f in rec["files"]):
            problems.append(f"{run_cfg_path} không nằm trong danh sách đã đóng băng")
    return problems
