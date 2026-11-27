"""Mô hình GIẢ LẬP để kiểm thử đường ống (sinh dữ liệu → dựng ngữ cảnh → chạy → phân tích).

KHÔNG phải LLM. Nó đọc lời nhắc, tính đáp án đúng bằng thông dịch AST rồi trả lời đúng hoặc sai theo
một xác suất có cài đặt sẵn (hiệu ứng vị trí hình chữ U, pha loãng theo số hàm). Nhờ biết trước hiệu ứng
được cài, bài kiểm thử đầu-cuối kiểm tra được rằng khâu phân tích khôi phục đúng hiệu ứng đó.
Mọi bản ghi do mock sinh ra mang `is_mock=true`; công cụ phân tích từ chối trộn với dữ liệu thật.

Hồ sơ (`profile`):
  u_shape : đúng với xác suất base - harm*pha_loãng - a*pha_loãng*bump(p), bump đỉnh ở p≈0,6.
  perfect : luôn đúng.     random : luôn sai (đáp án lệch 1).
"""
from __future__ import annotations

import math
import random
import re
from typing import Any, Dict, Optional

from ..gen import interp
from ..tokens import heuristic_tokens
from ..util import sha1
from .clients import Client, Completion

_CALL = re.compile(r"What does (\w+)\((.*?)\) return\?")
_ASSERT_CALL = re.compile(r"assert (\w+)\((.*?)\) == \?\?")


def _truth(code: str, target: str, args_src: str) -> Any:
    import ast

    args = [ast.literal_eval(a) for a in ast.parse(f"f({args_src})", mode="eval").body.args]  # type: ignore[attr-defined]
    try:
        return interp.evaluate(code, target, args)
    except interp.Unsupported:
        from ..sandbox import run_python

        res = run_python(code, f"{target}({args_src})", timeout=10)
        if not res["ok"]:
            return None  # mã không đủ để thực thi (vd. thiếu hàm phụ thuộc)
        return ast.literal_eval(res["value"])


def _wrong(value: Any, rng: random.Random) -> Any:
    if isinstance(value, bool):
        return not value
    if isinstance(value, int):
        return value + rng.choice([-1, 1]) * rng.randint(1, 9)
    if isinstance(value, list) and value:
        v = list(value)
        i = rng.randrange(len(v))
        v[i] = _wrong(v[i], rng)
        return v
    if isinstance(value, str):
        return value + "x"
    return None


class MockClient(Client):
    def _complete(self, prompt: str, *, max_tokens: int, temperature: float, seed: Optional[int]) -> Completion:
        cfg = self.cfg
        profile = cfg.get("profile", "u_shape")
        salt = f"{cfg.get('model', 'mock')}|{seed}|{temperature}"
        rng = random.Random(sha1(prompt + salt))

        # ---- truy xuất hàm (lexical recall) ----
        if "Each line in the code block starts with a random key" in prompt:
            return self._retrieval(prompt, rng, cfg)

        # ---- giám khảo ----
        if "You are a careful code reviewer" in prompt:
            return self._judge(prompt, rng, cfg)

        m = _CALL.search(prompt) or _ASSERT_CALL.search(prompt)
        if not m:
            return Completion("I cannot parse the question.", heuristic_tokens(prompt), 8, "stop", 0.0, "mock")
        target, args_src = m.group(1), m.group(2)
        if "<code>" in prompt:
            code = prompt.split("<code>\n", 1)[1].split("\n</code>", 1)[0]
        else:
            code = prompt.split("[FUNCTIONS]\n", 1)[1].split("\n[/FUNCTIONS]", 1)[0]
        truth = _truth(code, target, args_src)
        incomplete = truth is None
        if incomplete:  # ngữ cảnh thiếu hàm cần thiết: mô hình đoán
            truth = [rng.randint(-999, 999), rng.randint(-999, 999)]
        n_tok = heuristic_tokens(code)
        n_funcs = code.count("def ")
        idx = code.find(f"def {target}(")
        p = idx / max(1, len(code))

        # xác suất đúng
        dil = min(1.0, math.log(1 + n_funcs) / math.log(1 + 300))
        bump = math.exp(-(((p - 0.6) / 0.25) ** 2))
        base, harm, a = cfg.get("base", 0.92), cfg.get("harm", 0.10), cfg.get("a", 0.65)
        if profile == "perfect":
            p_ok = 1.0
        elif profile == "random":
            p_ok = 0.0
        else:
            p_ok = max(0.02, base - harm * dil - a * dil * bump)
        # bám theo phản hồi thực thi trong lượt thử lại
        fb = re.search(r"Execution result: (.+)", prompt)
        if fb and "Your previous answer was" in prompt:
            p_ok = cfg.get("retry_follow_exec", 0.95)
            truth_shown = fb.group(1).strip()
            ans = truth_shown
            return self._reply(prompt, ans, rng, cfg, n_tok)
        if "reviewer says incorrect" in prompt.lower():
            p_ok = max(p_ok, cfg.get("retry_after_judge", 0.6))

        ok = (rng.random() < p_ok) and not incomplete
        if rng.random() < cfg.get("p_truncate", 0.02) and "step by step" in prompt:
            return Completion("Let me trace... " * 40, int(n_tok), max_tokens, "length", 0.0, "mock")
        value = truth if ok else _wrong(truth, rng)
        return self._reply(prompt, repr(value), rng, cfg, n_tok)

    def _reply(self, prompt: str, answer_repr: str, rng: random.Random, cfg: Dict[str, Any], n_tok: float) -> Completion:
        if "step by step" in prompt or "ANSWER:" in prompt:
            text = "Tracing the calls one by one...\n" + f"ANSWER: {answer_repr}"
        elif "assert " in prompt and "== ??" in prompt:
            tgt = _ASSERT_CALL.search(prompt)
            text = f"assert {tgt.group(1)}({tgt.group(2)}) == {answer_repr}" if tgt else answer_repr
        else:
            text = answer_repr
        return Completion(text, int(n_tok) + 60, max(1, len(text) // 3), "stop", 0.0, "mock")

    def _retrieval(self, prompt: str, rng: random.Random, cfg: Dict[str, Any]) -> Completion:
        m = re.search(r"starting at key `([0-9a-f]{6})` and ending at key `([0-9a-f]{6})`", prompt)
        block = prompt.split("```python\n", 1)[1].split("\n```", 1)[0]
        lines = block.splitlines()
        s, e = m.group(1), m.group(2)
        i0 = next(i for i, ln in enumerate(lines) if ln.startswith(s + ":"))
        i1 = next(i for i, ln in enumerate(lines) if ln.startswith(e + ":"))
        seg = lines[i0:i1 + 1]
        if rng.random() > cfg.get("lexical_ok", 0.98):
            seg = seg[:-1]
        text = "```python\n" + "\n".join(seg) + "\n```"
        return Completion(text, int(heuristic_tokens(block)), len(text) // 3, "stop", 0.0, "mock")

    def _judge(self, prompt: str, rng: random.Random, cfg: Dict[str, Any]) -> Completion:
        m = _CALL.search(prompt)
        target, args_src = m.group(1), m.group(2)
        code = prompt.split("<code>\n", 1)[1].split("\n</code>", 1)[0]
        proposed = re.search(r"Proposed answer: (.+)", prompt).group(1).strip()
        truth = _truth(code, target, args_src)
        import ast

        try:
            correct = repr(ast.literal_eval(proposed)) == repr(truth)
        except Exception:  # noqa: BLE001
            correct = False
        if correct:
            says_correct = rng.random() > cfg.get("judge_false_reject", 0.05)
        else:
            says_correct = rng.random() < cfg.get("judge_false_accept", 0.40)
        verdict = "CORRECT" if says_correct else "INCORRECT"
        return Completion(f"Checking the code...\nVERDICT: {verdict}", int(heuristic_tokens(code)) + 80, 12, "stop", 0.0, "mock")
