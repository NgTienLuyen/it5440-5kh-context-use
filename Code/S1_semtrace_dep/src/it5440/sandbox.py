"""Thực thi mã trong tiến trình con có giới hạn (đề cương II.8.7, II.9.2).

Biện pháp: tiến trình riêng (`python -I`), giới hạn thời gian (timeout), giới hạn bộ nhớ và CPU
(chỉ POSIX, qua `resource`), chặn `socket` trong tiến trình con, loại biến môi trường chứa
KEY/TOKEN/SECRET.

CẢNH BÁO: đây KHÔNG phải ranh giới bảo mật. Mã chạy ở đây do bộ sinh của nhóm và bộ CRUXEval
(đã được kiểm tra bởi tác giả) tạo ra. Nếu dùng nguồn mã không tin cậy, chạy toàn bộ dự án trong
container không mạng (Docker `--network none`, giới hạn bộ nhớ/CPU).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from typing import Any, Dict, Optional

_MARK = "@@IT5440_RESULT@@"

_RUNNER = r'''
import sys, json, io
_real_stdout = sys.stdout
data = json.loads(sys.stdin.read())
try:
    import resource
    mem = int(data["mem_mb"]) * 1024 * 1024
    resource.setrlimit(resource.RLIMIT_AS, (mem, mem))
    cpu = int(data["cpu_s"])
    resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu + 1))
except Exception:
    pass
try:
    import socket
    def _blocked(*a, **k):
        raise OSError("network disabled in sandbox")
    socket.socket = _blocked
    socket.create_connection = _blocked
    socket.getaddrinfo = _blocked
except Exception:
    pass
events = []
maxe = int(data["max_trace"])
def _short(v):
    s = repr(v)
    return s if len(s) <= 80 else s[:77] + "..."
def tracer(frame, event, arg):
    if frame.f_code.co_filename != "<ctx>":
        return None
    co = frame.f_code
    if event == "call":
        if len(events) < maxe:
            args = ", ".join(_short(frame.f_locals.get(n)) for n in co.co_varnames[:co.co_argcount])
            events.append("call %s(%s)" % (co.co_name, args))
        return tracer
    if event == "return":
        if len(events) < maxe:
            events.append("return %s -> %s" % (co.co_name, _short(arg)))
    return tracer
out = {}
sys.stdout = io.StringIO()
try:
    ns = {"__name__": "__sandbox__"}
    exec(compile(data["code"], "<ctx>", "exec"), ns)
    if data["trace"]:
        sys.settrace(tracer)
    val = eval(data["expr"], ns)
    sys.settrace(None)
    out = {"ok": True, "value": repr(val), "trace": events}
except BaseException as e:
    sys.settrace(None)
    out = {"ok": False, "error": type(e).__name__ + ": " + str(e)[:200], "trace": events}
sys.stdout = _real_stdout
print("@@IT5440_RESULT@@" + json.dumps(out))
'''


def _clean_env() -> Dict[str, str]:
    bad = ("KEY", "TOKEN", "SECRET", "PASSWORD")
    return {k: v for k, v in os.environ.items() if not any(b in k.upper() for b in bad)}


def run_python(
    code: str,
    expr: str,
    timeout: float = 10.0,
    mem_mb: int = 1024,
    trace: bool = False,
    max_trace: int = 200,
) -> Dict[str, Any]:
    """Chạy `code` rồi tính `expr` (vd. "fn_92be(81)"). Trả về dict:
    {"ok": bool, "value": repr hoặc None, "error": str|None, "trace": [...], "timeout": bool}
    """
    payload = json.dumps(
        {
            "code": code,
            "expr": expr,
            "trace": bool(trace),
            "max_trace": max_trace,
            "mem_mb": mem_mb,
            "cpu_s": max(1, int(timeout)),
        }
    )
    try:
        proc = subprocess.run(
            [sys.executable, "-I", "-c", _RUNNER],
            input=payload,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=timeout,
            env=_clean_env(),
        )
    except subprocess.TimeoutExpired:
        return {"ok": False, "value": None, "error": "timeout", "trace": [], "timeout": True}
    for line in reversed(proc.stdout.splitlines()):
        if line.startswith(_MARK):
            res = json.loads(line[len(_MARK):])
            res.setdefault("value", None)
            res.setdefault("error", None)
            res["timeout"] = False
            return res
    err = (proc.stderr or "").strip().splitlines()
    return {
        "ok": False,
        "value": None,
        "error": "sandbox crashed: " + (err[-1][:200] if err else f"returncode={proc.returncode}"),
        "trace": [],
        "timeout": False,
    }
