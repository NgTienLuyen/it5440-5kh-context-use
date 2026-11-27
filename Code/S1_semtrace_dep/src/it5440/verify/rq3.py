"""RQ3: so sánh ba bộ kiểm chứng trên các dự đoán đã có (đề cương II.8.7).

  exec  : chạy f(x) cùng ngữ cảnh kiểm chứng (mặc định C3) trong tiến trình con có giới hạn; nếu khác dự đoán thì
          đưa giá trị thực thi và dấu vết vào lượt thử lại, tối đa `max_retries` lần.
  judge : LLM nhận ngữ cảnh + dự đoán, trả lời đúng/sai, không thực thi; nếu "sai" thì thử lại tối đa `max_retries` lần.
  sc    : biểu quyết đa số trên `sc_k` mẫu (nhiệt độ > 0).
Ghi nhận cho từng (mục, phương pháp): cờ nghi sai, đáp án cuối, token, số lần gọi.

Lưu ý hợp lệ (đề cương II.8.7): `exec` đúng theo cấu tạo trên bộ dữ liệu này vì đáp án cũng lấy bằng thực thi; kết quả
chỉ hỗ trợ tuyên bố ở mức bằng chứng E2 cho hàm thuần thực thi được, không khái quát sang mã không thực thi được.
"""
from __future__ import annotations

import json
import time
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

from ..context.conditions import Context
from ..run.clients import Completion
from ..run.parser import extract_answer, extract_verdict, grade_output
from ..run.prompts import judge_prompt, output_prompt, retry_prompt
from ..run.runner import Query, Runner, load_items, log_path
from ..sandbox import run_python
from ..util import append_jsonl, iter_jsonl, load_json, resolve, sha1


def _tok(c: Completion, prompt: str, counter) -> Tuple[int, int]:
    tin = c.prompt_tokens if c.prompt_tokens is not None else counter(prompt)
    tout = c.completion_tokens if c.completion_tokens is not None else counter(c.text)
    return int(tin), int(tout)


class Verifier:
    def __init__(self, vcfg: Dict[str, Any]):
        self.v = vcfg
        self.base_cfg = load_json(vcfg["base_run_cfg"])
        self.runner = Runner(self.base_cfg)
        self.model_cfg = self.runner.models[vcfg["model_tag"]]
        from ..run.clients import make_client

        self.client = make_client(self.model_cfg)
        self.items = {
            it["item_id"]: it
            for t in self.base_cfg["tasks"]
            if t["name"] == vcfg["source"]["task_name"]
            for it in load_items(t)
        }

    # ---- tiện ích -----------------------------------------------------------
    def _ask(self, prompt: str, temperature: Optional[float] = None, seed_shift: int = 0) -> Tuple[Completion, int, int]:
        m = self.model_cfg
        seed = m.get("seed")
        comp = self.client.complete(
            prompt,
            max_tokens=m.get("max_out", 1024),
            temperature=m.get("temperature", 0.0) if temperature is None else temperature,
            seed=(seed + seed_shift) if seed is not None else None,
        )
        tin, tout = _tok(comp, prompt, self.runner.counter_for(self.v["model_tag"]))
        return comp, tin, tout

    def _vctx(self, item: Dict[str, Any]) -> Context:
        src = self.v["source"]
        q = Query("v", self.v["model_tag"], src["task_name"], item["dataset"], item["item_id"], "output",
                  self.v.get("verify_context", "C3"), src["L"], src.get("pos", 0.5))
        return self.runner.context_for(item, q)

    def _parse(self, text: str, truncated: bool) -> Optional[str]:
        parsed, _ = extract_answer(text)
        if truncated and "ANSWER" not in text.upper():
            return None
        return parsed

    # ---- ba phương pháp -------------------------------------------------------
    def verify_exec(self, item, ctx, pred: Optional[str], base_prompt: str) -> Dict[str, Any]:
        expr = f"{item['target']}({item['call_args']})"
        tin = tout = calls = retries = 0
        cur = pred
        first_flag = None
        exec_value = None
        for r in range(int(self.v.get("max_retries", 2)) + 1):
            res = run_python(ctx.text, expr, timeout=self.v.get("exec_timeout_s", 10), trace=True)
            exec_value = res["value"] if res["ok"] else None
            matches = res["ok"] and cur is not None and grade_output(cur, res["value"])
            if first_flag is None:
                first_flag = not matches
            if matches or r == int(self.v.get("max_retries", 2)):
                break
            fb = (f"Execution result: {res['value']}\nExecution trace:\n" + "\n".join(res["trace"][:60])) if res["ok"] \
                else f"Execution failed: {res['error']}"
            prompt = retry_prompt(base_prompt, cur if cur is not None else "(none)", fb)
            comp, a, b = self._ask(prompt, seed_shift=r + 1)
            tin, tout, calls, retries = tin + a, tout + b, calls + 1, retries + 1
            cur = self._parse(comp.text, comp.finish_reason == "length")
        return {"flagged": bool(first_flag), "final_pred": cur, "tokens_in": tin, "tokens_out": tout,
                "n_calls": calls, "retries": retries, "exec_value": exec_value}

    def verify_judge(self, item, ctx, pred: Optional[str], base_prompt: str) -> Dict[str, Any]:
        tin = tout = calls = retries = 0
        cur = pred
        first_flag = None
        no_verdict = 0
        for r in range(int(self.v.get("max_retries", 2)) + 1):
            if cur is None:
                accepted = False
            else:
                comp, a, b = self._ask(judge_prompt(ctx.text, item["target"], item["call_args"], cur), seed_shift=100 + r)
                tin, tout, calls = tin + a, tout + b, calls + 1
                verdict = extract_verdict(comp.text)
                if verdict is None:
                    no_verdict += 1
                accepted = verdict is not False  # không có kết luận: coi như chấp nhận (và ghi nhận riêng)
            if first_flag is None:
                first_flag = not accepted
            if accepted or r == int(self.v.get("max_retries", 2)):
                break
            prompt = retry_prompt(base_prompt, cur if cur is not None else "(none)",
                                  "A reviewer says incorrect: your previous answer is wrong. Recompute carefully.")
            comp, a, b = self._ask(prompt, seed_shift=r + 1)
            tin, tout, calls, retries = tin + a, tout + b, calls + 1, retries + 1
            cur = self._parse(comp.text, comp.finish_reason == "length")
        return {"flagged": bool(first_flag), "final_pred": cur, "tokens_in": tin, "tokens_out": tout,
                "n_calls": calls, "retries": retries, "no_verdict": no_verdict}

    def verify_sc(self, item, ctx, pred: Optional[str], base_prompt: str) -> Dict[str, Any]:
        k = int(self.v.get("sc_k", 5))
        temp = float(self.v.get("sc_temperature", 0.7))
        tin = tout = 0
        votes: List[str] = []
        for j in range(k):
            comp, a, b = self._ask(base_prompt, temperature=temp, seed_shift=1000 + j)
            tin, tout = tin + a, tout + b
            p = self._parse(comp.text, comp.finish_reason == "length")
            if p is not None:
                votes.append(p)
        if votes:
            cnt = Counter(votes)
            top = max(cnt.values())
            final = next(v for v in votes if cnt[v] == top)
        else:
            final = pred
        return {"flagged": final != pred, "final_pred": final, "tokens_in": tin, "tokens_out": tout,
                "n_calls": k, "retries": 0, "n_votes": len(votes)}

    # ---- vòng chính -----------------------------------------------------------
    def run(self) -> Dict[str, Any]:
        v = self.v
        src = v["source"]
        base_path = log_path(self.base_cfg, v["model_tag"])
        preds = [r for r in iter_jsonl(base_path)
                 if r["task_name"] == src["task_name"] and r["cond"] == src["cond"] and r["L"] == src["L"]
                 and (src.get("pos") is None or r["pos"] == src.get("pos")) and r["task"] == "output"]
        if v.get("n_max"):
            preds = preds[: v["n_max"]]
        if not preds:
            raise RuntimeError(f"Không có dự đoán nào trong {base_path} khớp ô nguồn {src}. Chạy `run` trước.")
        out_path = f"logs/{self.base_cfg['split']}/{self.base_cfg['run_name']}/verify__{v['name']}.jsonl"
        done = {(r["item_id"], r["method"]) for r in iter_jsonl(out_path)}
        methods = v.get("methods", ["exec", "judge", "sc"])
        fns = {"exec": self.verify_exec, "judge": self.verify_judge, "sc": self.verify_sc}
        n = 0
        for rec in preds:
            item = self.items[rec["item_id"]]
            ctx = self._vctx(item)
            base_prompt = output_prompt(ctx.text, item["target"], item["call_args"], self.model_cfg.get("mode", "direct"))
            pred = rec["parsed"]
            for meth in ["none"] + methods:
                if (rec["item_id"], meth) in done:
                    continue
                if meth == "none":
                    r = {"flagged": False, "final_pred": pred, "tokens_in": 0, "tokens_out": 0, "n_calls": 0, "retries": 0}
                else:
                    r = fns[meth](item, ctx, pred, base_prompt)
                r.update({
                    "verify": v["name"], "method": meth, "item_id": rec["item_id"], "model_tag": v["model_tag"],
                    "is_mock": rec.get("is_mock", False), "source": src, "verify_context": v.get("verify_context", "C3"),
                    "pred": pred, "pred_correct": bool(rec["correct"]),
                    "final_correct": grade_output(r["final_pred"], item["answer"]),
                    "tokens_total": r["tokens_in"] + r["tokens_out"], "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                })
                append_jsonl(out_path, r)
                n += 1
        return {"written": n, "out": out_path}
