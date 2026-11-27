"""Phân tích đầu ra của mô hình và chấm điểm khớp chính xác.

Quy ước (đề cương II.8.2, II.8.5): câu trả lời không phân tích được hoặc bị cắt tính là SAI, nhưng
được ghi nhận riêng (`parse_ok`, `truncated`) để báo cáo tỷ lệ; pilot ghi 32/300 câu bị cắt.
Thứ tự ưu tiên khi tìm đáp án:
  1. dòng cuối dạng `ANSWER: ...`
  2. `assert ... == X` (khuôn tái lập)
  3. nội dung khối mã ``` cuối cùng
  4. literal cân bằng ngoặc cuối cùng trong văn bản
  5. toàn bộ văn bản nếu ngắn
Mọi ứng viên phải qua `ast.literal_eval`; kết quả chuẩn hóa thành `repr(giá trị)`.
"""
from __future__ import annotations

import ast
import re
from typing import Any, List, Optional, Tuple

from ..gen.build import strict_eq

# Cho phép ký tự định dạng (dấu huyền, dấu sao, gạch dưới, dấu nháy, ">") quanh từ khóa: lời nhắc ghi `ANSWER: ...` trong dấu huyền
# và mô hình hay chép nguyên cặp dấu đó. Phiên bản cũ (r"^\s*\**ANSWER\**...") bỏ sót các dòng này.
_ANSWER = re.compile(r"^[\s`*_>\"']*ANSWER[\s`*_\"']*:[\s*_]*(.+?)\s*$", re.IGNORECASE | re.MULTILINE)
_ASSERT = re.compile(r"assert\s+.+?==\s*(.+?)\s*$", re.MULTILINE)
_FENCE = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.DOTALL)
_KEY_PREFIX = re.compile(r"^\s*[0-9a-f]{6}:\s?")
_OPEN = {"[": "]", "(": ")", "{": "}"}


def _try_literal(s: str) -> Optional[Any]:
    s = s.strip().strip("`").strip()
    if s.lower().startswith("assert") and "==" in s:
        s = s.split("==")[-1].strip()
    s = s.rstrip(".").strip()
    if not s:
        return None
    try:
        return ast.literal_eval(s)
    except Exception:  # noqa: BLE001
        return None


def _balanced_spans(text: str) -> List[str]:
    """Các đoạn ngoặc cân bằng cấp ngoài cùng, theo thứ tự xuất hiện."""
    spans = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch in _OPEN:
            stack = [_OPEN[ch]]
            j = i + 1
            in_str: Optional[str] = None
            while j < n and stack:
                c = text[j]
                if in_str:
                    if c == "\\":
                        j += 1
                    elif c == in_str:
                        in_str = None
                elif c in ("'", '"'):
                    in_str = c
                elif c in _OPEN:
                    stack.append(_OPEN[c])
                elif c == stack[-1]:
                    stack.pop()
                j += 1
            if not stack:
                spans.append(text[i:j])
                i = j
                continue
        i += 1
    return spans


def extract_answer(text: str) -> Tuple[Optional[str], bool]:
    """Trả về (repr của đáp án hoặc None, parse_ok)."""
    if not text:
        return None, False
    m = _ANSWER.findall(text)
    if m:
        v = _try_literal(m[-1])
        if v is not None or m[-1].strip() in ("None",):
            return repr(v), True
    a = _ASSERT.findall(text)
    if a:
        v = _try_literal(a[-1])
        if v is not None:
            return repr(v), True
    fences = _FENCE.findall(text)
    if fences:
        v = _try_literal(fences[-1])
        if v is not None:
            return repr(v), True
    for span in reversed(_balanced_spans(text)):
        v = _try_literal(span)
        if v is not None:
            return repr(v), True
    if len(text) <= 400:
        v = _try_literal(text.strip().splitlines()[-1] if text.strip() else "")
        if v is not None:
            return repr(v), True
    return None, False


def grade_output(parsed: Optional[str], answer: str) -> bool:
    if parsed is None:
        return False
    try:
        return strict_eq(ast.literal_eval(parsed), ast.literal_eval(answer))
    except Exception:  # noqa: BLE001
        return False


# ---- truy xuất hàm (lexical recall) ----------------------------------------
def extract_function_lines(text: str) -> List[str]:
    fences = _FENCE.findall(text or "")
    body = fences[0] if fences else (text or "")
    lines = []
    for ln in body.splitlines():
        ln = _KEY_PREFIX.sub("", ln).rstrip()
        if ln.strip():
            lines.append(ln)
    return lines


def grade_retrieval(text: str, expected: List[str]) -> bool:
    return extract_function_lines(text) == [ln.rstrip() for ln in expected if ln.strip()]


def extract_verdict(text: str) -> Optional[bool]:
    """True nếu giám khảo kết luận CORRECT, False nếu INCORRECT, None nếu không có kết luận."""
    m = re.findall(r"VERDICT\s*:\s*\**\s*(CORRECT|INCORRECT)", text or "", re.IGNORECASE)
    if not m:
        return None
    return m[-1].upper() == "CORRECT"
