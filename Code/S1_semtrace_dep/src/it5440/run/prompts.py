"""Khuôn lời nhắc (đề cương II.8.5, Phụ lục B). Câu hỏi đặt cả TRƯỚC và SAU mã như [2].

Chế độ trả lời:
  direct : "chỉ trả về literal Python" (thiết lập của [2] và đề cương).
  cot    : suy luận từng bước rồi ghi `ANSWER: <literal>` ở dòng cuối (biến thể P1; pilot với mô hình 7B
           đạt 0% khi trả lời trực tiếp nên đã dùng chế độ này, cần nêu rõ khi so sánh với [2]).
Kiểu lời nhắc (`style`):
  question  : khuôn của đề cương.
  assertion : khuôn dạng điền assert theo Hình 13 của [2], dùng cho bước kiểm tra tái lập. Không dùng
              assistant prefill (không phải backend nào cũng hỗ trợ); bộ phân tích chấp nhận cả `assert ... == X`.
"""
from __future__ import annotations

import random
from typing import List, Tuple

PROMPT_VERSION = "v1"


def output_prompt(code: str, target: str, call_args: str, mode: str = "direct", style: str = "question") -> str:
    call = f"{target}({call_args})"
    if style == "assertion":
        instr = (
            "You are given a number of Python functions and an assertion containing an input to one of the "
            "functions. Complete the assertion with a literal (no unsimplified expressions, no function calls) "
            "containing the output when executing the provided code on the given input, even if the function is "
            "incorrect or incomplete. Do NOT output any extra information."
        )
        if mode == "cot":
            instr = instr.replace(
                "Do NOT output any extra information.",
                "Reason step by step first, then give the completed assertion on the last line as "
                "`ANSWER: assert ... == <literal>`.",
            )
        asr = f"[ASSERTION]\nassert {call} == ??\n[/ASSERTION]"
        return f"{instr}\n\n{asr}\n\n[FUNCTIONS]\n{code}\n[/FUNCTIONS]\n\n{asr}\n\n{instr}"
    if mode == "cot":
        ask = f"What does {call} return? Trace the execution step by step, then write the final answer as the last line in the form `ANSWER: <python literal>`."
    else:
        ask = f"What does {call} return? Answer with the Python literal only."
    return (
        "You are given Python source code. Read it carefully and answer the question.\n"
        f"Question: {ask}\n\n<code>\n{code}\n</code>\n\n"
        f"Question (repeated): {ask}"
    )


def make_keys(rng: random.Random, n: int) -> List[str]:
    keys = set()
    while len(keys) < n:
        keys.add(f"{rng.getrandbits(24):06x}")
    out = list(keys)
    rng.shuffle(out)
    return out


def keyed_code(blocks: List[dict], target: str, rng: random.Random) -> Tuple[str, str, str, List[str]]:
    """Gắn khóa 6 chữ số thập lục phân duy nhất vào mỗi dòng khác rỗng (chỉ định tác vụ truy xuất hàm, [2] Hình 14).
    Trả về (mã có khóa, khóa đầu, khóa cuối, các dòng đúng của hàm đích)."""
    total = sum(1 for b in blocks for ln in b["src"].splitlines() if ln.strip())
    keys = make_keys(rng, total)
    out_lines: List[str] = []
    start = end = ""
    expected: List[str] = []
    k = 0
    for bi, b in enumerate(blocks):
        lines = [ln for ln in b["src"].splitlines() if ln.strip()]
        first = last = None
        for ln in lines:
            key = keys[k]
            k += 1
            out_lines.append(f"{key}: {ln}")
            if first is None:
                first = key
            last = key
        if b["name"] == target:
            start, end = first or "", last or ""
            expected = [ln.rstrip() for ln in lines]
        if bi < len(blocks) - 1:
            out_lines.append("")
    return "\n".join(out_lines), start, end, expected


def retrieval_prompt(keyed: str, start: str, end: str) -> str:
    q = (
        f"Each line in the code block starts with a random key. I'm looking for a function starting at key "
        f"`{start}` and ending at key `{end}` in the code snippet. Can you help me find it? "
        f"Reproduce the full function verbatim."
    )
    return f"{q}\n\n```python\n{keyed}\n```\n\n{q}"


def judge_prompt(code: str, target: str, call_args: str, proposed: str) -> str:
    call = f"{target}({call_args})"
    return (
        "You are a careful code reviewer. You are given Python source code and a proposed answer to the question "
        f"'What does {call} return?'. Decide whether the proposed answer is correct. You may reason briefly, "
        "but the last line must be exactly `VERDICT: CORRECT` or `VERDICT: INCORRECT`.\n\n"
        f"<code>\n{code}\n</code>\n\nProposed answer: {proposed}\n"
        f"Question: What does {call} return?"
    )


def retry_prompt(base_prompt: str, previous: str, feedback: str) -> str:
    """Lượt thử lại sau kiểm chứng: giữ nguyên lời nhắc gốc, thêm đáp án trước và phản hồi."""
    return (
        f"{base_prompt}\n\nYour previous answer was: {previous}\n{feedback}\n"
        "Give the corrected final answer. Answer with the Python literal only, in the form `ANSWER: <python literal>`."
    )
