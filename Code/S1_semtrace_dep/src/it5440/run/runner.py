"""Bộ chạy thực nghiệm: lập kế hoạch lưới truy vấn, gọi mô hình, ghi nhật ký JSONL, chạy tiếp được.

Nhật ký mỗi truy vấn (đề cương II.9.1 bước 1): mã băm lời nhắc, mô hình và phiên bản, tham số, đầu ra thô,
đầu ra đã phân tích, token ước lượng và token thật, độ trễ, cờ bị cắt, độ phủ/độ tinh khiết của ngữ cảnh.
Nhật ký chỉ được ghi thêm, không sửa tay. Dừng giữa chừng rồi chạy lại sẽ bỏ qua truy vấn đã có.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import threading
import time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Tuple

from ..context.conditions import ALL_CONDITIONS, P_INDEPENDENT, Context, ContextCfg, build_context
from ..context.retrieval import make_embedder
from ..tokens import make_counter
from ..util import append_jsonl, iter_jsonl, load_json, project_root, read_jsonl, resolve, rng_for, sha1
from .clients import Client, Completion, make_client
from .parser import extract_answer, grade_output, grade_retrieval
from .prompts import PROMPT_VERSION, keyed_code, output_prompt, retrieval_prompt


@dataclass(frozen=True)
class Query:
    qid: str
    model_tag: str
    task_name: str
    dataset: str
    item_id: str
    task: str           # "output" | "retrieval"
    cond: str
    L: int
    pos: Optional[float]


def git_info() -> Dict[str, Any]:
    try:
        root = str(project_root())
        commit = subprocess.run(["git", "-C", root, "rev-parse", "HEAD"], capture_output=True, text=True, timeout=5).stdout.strip()
        dirty = bool(subprocess.run(["git", "-C", root, "status", "--porcelain"], capture_output=True, text=True, timeout=5).stdout.strip())
        return {"commit": commit or None, "dirty": dirty}
    except Exception:  # noqa: BLE001
        return {"commit": None, "dirty": None}


def log_path(run_cfg: Dict[str, Any], model_tag: str) -> str:
    return f"logs/{run_cfg['split']}/{run_cfg['run_name']}/{model_tag}.jsonl"


def load_items(task_cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    items = read_jsonl(task_cfg["data"])
    n = task_cfg.get("n")
    off = task_cfg.get("offset", 0)
    items = items[off:off + n] if n else items[off:]
    if n and len(items) < n:
        raise ValueError(f"{task_cfg['data']} chỉ có {len(items)} mục, cần {n}")
    return items


def make_qid(model_tag: str, task_name: str, item_id: str, task: str, cond: str, L: int, pos: Optional[float], layout: str, mode: str, style: str, scale: float = 1.0) -> str:
    # token_scale nằm trong qid: đổi hệ số hiệu chỉnh thì ngữ cảnh đổi, không được dùng lại kết quả cũ khi chạy tiếp
    return sha1(f"{model_tag}|{task_name}|{item_id}|{task}|{cond}|{L}|{pos}|{layout}|{mode}|{style}|{scale}")


def plan_queries(run_cfg: Dict[str, Any], models: Optional[List[str]] = None) -> Tuple[List[Query], Dict[str, List[Dict[str, Any]]]]:
    queries: List[Query] = []
    items_by_task: Dict[str, List[Dict[str, Any]]] = {}
    layout = run_cfg.get("context", {}).get("layout", "scattered")
    for t in run_cfg["tasks"]:
        items = load_items(t)
        items_by_task[t["name"]] = items
    for m in run_cfg["models"]:
        if models and m["tag"] not in models:
            continue
        mode = m.get("mode", "direct")
        scale = m.get("token_scale", run_cfg.get("token_scale", 1.0))
        for t in run_cfg["tasks"]:
            style = t.get("style", "question")
            kind = t.get("task", "output")
            for it in items_by_task[t["name"]]:
                for cond in (t["conditions"] if kind == "output" else ["C1"]):
                    for L in t.get("lengths", [0]):
                        poss: Iterable[Optional[float]] = t.get("positions", [0.5]) if cond not in P_INDEPENDENT else [None]
                        for pos in poss:
                            qid = make_qid(m["tag"], t["name"], it["item_id"], kind, cond, L, pos, layout, mode, style, scale)
                            queries.append(Query(qid, m["tag"], t["name"], t["dataset"], it["item_id"], kind, cond, L, pos))
    return queries, items_by_task


class _LRU:
    def __init__(self, size: int = 48):
        self.size = size
        self.d: "OrderedDict[Any, Any]" = OrderedDict()
        self.lock = threading.Lock()

    def get_or_build(self, key, fn):
        with self.lock:
            if key in self.d:
                self.d.move_to_end(key)
                return self.d[key]
        val = fn()
        with self.lock:
            self.d[key] = val
            while len(self.d) > self.size:
                self.d.popitem(last=False)
        return val


def context_guard(rec: Dict[str, Any]) -> Optional[str]:
    """Phát hiện dấu hiệu máy chủ đã cắt lời nhắc (đặc biệt LM Studio nạp mô hình với ngữ cảnh ngắn hơn num_ctx
    mà chương trình không thể biết). Trả về thông báo lỗi hoặc None.
      (1) số token thật >= num_ctx - 2: lời nhắc chạm trần cửa sổ.
      (2) số token thật < 0.6 x ước lượng của lời nhắc: lời nhắc thật ngắn hơn nhiều so với đã gửi
          (bộ đếm heuristic thường ước lượng THẤP, nên tình huống này chỉ xảy ra khi bị cắt)."""
    if rec.get("is_mock"):
        return None
    real = rec.get("prompt_tokens_real")
    if not real:
        return None
    if rec.get("ctx_overflow"):
        return f"số token thật ({real}) chạm num_ctx; lời nhắc có thể đã bị cắt"
    est = rec.get("tokens_est_prompt") or 0
    if est >= 1500 and real < 0.6 * est:
        return (f"số token thật ({real}) thấp hơn nhiều so với ước lượng ({est}); nghi máy chủ đã cắt lời nhắc "
                f"(LM Studio: kiểm tra Context Length khi tải mô hình)")
    return None


class Runner:
    def __init__(self, run_cfg: Dict[str, Any]):
        self.cfg = run_cfg
        self.counters = {
            m["tag"]: make_counter(m.get("token_counter", run_cfg.get("token_counter", "heuristic")), m.get("token_scale", run_cfg.get("token_scale", 1.0)))
            for m in run_cfg["models"]
        }
        self.counter = make_counter(run_cfg.get("token_counter", "heuristic"), run_cfg.get("token_scale", 1.0))
        self.ctx_cfg = ContextCfg.from_dict(run_cfg.get("context", {}))
        self.embedder = make_embedder(run_cfg["embedder"]) if run_cfg.get("embedder") else None
        self.cache = _LRU()
        self.tasks = {t["name"]: t for t in run_cfg["tasks"]}
        self.models = {m["tag"]: m for m in run_cfg["models"]}
        self.git = git_info()
        self.cfg_hash = sha1(json.dumps(run_cfg, sort_keys=True))

    # ------------------------------------------------------------------
    def counter_for(self, tag: str):
        return self.counters.get(tag, self.counter)

    def context_for(self, item: Dict[str, Any], q: Query) -> Context:
        key = (q.model_tag, item["item_id"], q.cond, q.L, q.pos)
        return self.cache.get_or_build(
            key, lambda: build_context(item, q.cond, q.L, q.pos, self.ctx_cfg, self.counter_for(q.model_tag), self.embedder)
        )

    def build_prompt(self, item: Dict[str, Any], q: Query) -> Tuple[str, Context, Dict[str, Any]]:
        m = self.models[q.model_tag]
        t = self.tasks[q.task_name]
        ctx = self.context_for(item, q)
        extra: Dict[str, Any] = {}
        if q.task == "output":
            prompt = output_prompt(ctx.text, item["target"], item["call_args"], m.get("mode", "direct"), t.get("style", "question"))
        else:
            rng = rng_for("keys", item["item_id"], q.L, q.pos)
            keyed, start, end, expected = keyed_code(ctx.blocks, item["target"], rng)
            prompt = retrieval_prompt(keyed, start, end)
            extra = {"expected_lines": expected}
        return prompt, ctx, extra

    def preflight(self, queries: List[Query], items_by_task: Dict[str, List[Dict[str, Any]]]) -> List[str]:
        """Kiểm tra lời nhắc dài nhất có vừa cửa sổ ngữ cảnh (num_ctx) không. Trả về danh sách lỗi."""
        problems: List[str] = []
        probes: Dict[Tuple[str, str, str, int], Query] = {}
        for q in queries:
            probes.setdefault((q.model_tag, q.task_name, q.cond, q.L), q)
        worst: Dict[Tuple[str, str], Tuple[int, Query]] = {}
        for (tag, tname, cond, L), q in probes.items():
            m = self.models[tag]
            if not m.get("num_ctx"):
                continue
            item = items_by_task[tname][0]
            probe = Query(q.qid, tag, tname, q.dataset, item["item_id"], q.task, cond, L, q.pos)
            prompt, _, _ = self.build_prompt(item, probe)
            est = self.counter_for(tag)(prompt) + m.get("max_out", 1024)
            if (tag, tname) not in worst or est > worst[(tag, tname)][0]:
                worst[(tag, tname)] = (est, probe)
        for (tag, tname), (est, probe) in worst.items():
            n_ctx = self.models[tag]["num_ctx"]
            if est > n_ctx:
                problems.append(
                    f"[{tag}/{tname}] lời nhắc dài nhất ({probe.cond}, L={probe.L}) ước lượng ≈{est} token (gồm max_out) "
                    f"> num_ctx={n_ctx}. Ollama sẽ CẮT ÂM THẦM đầu lời nhắc. Tăng num_ctx hoặc giảm lengths/max_out."
                )
        return problems

    # ------------------------------------------------------------------
    def run_query(self, q: Query, item: Dict[str, Any], client: Client, cached: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        m = self.models[q.model_tag]
        t = self.tasks[q.task_name]
        prompt, ctx, extra = self.build_prompt(item, q)
        psha = sha1(prompt)
        params_key = sha1(json.dumps({k: m.get(k) for k in ("model", "temperature", "seed", "max_out", "mode", "num_ctx")}, sort_keys=True))
        hit = cached.get(psha + params_key)
        if hit is not None:
            comp = Completion(hit["raw"], hit["prompt_tokens_real"], hit["completion_tokens"], hit["finish_reason"], 0.0, hit.get("model_version", ""))
            cache_hit = True
        else:
            comp = client.complete(prompt, max_tokens=m.get("max_out", 1024), temperature=m.get("temperature", 0.0), seed=m.get("seed"))
            cache_hit = False
        truncated = comp.finish_reason == "length"
        if q.task == "output":
            parsed, ok = extract_answer(comp.text)
            if truncated and "ANSWER" not in comp.text.upper():
                parsed, ok = None, False
            correct = grade_output(parsed, item["answer"])
        else:
            parsed, ok = None, True
            correct = (not truncated) and grade_retrieval(comp.text, extra["expected_lines"])
        n_ctx = m.get("num_ctx")
        return {
            "qid": q.qid, "run": self.cfg["run_name"], "split": self.cfg["split"], "task_name": q.task_name,
            "model_tag": q.model_tag, "backend": m["backend"], "is_mock": m["backend"] == "mock",
            "model": m.get("model"), "model_version": comp.model_version,
            "params": {k: m.get(k) for k in ("temperature", "seed", "max_out", "mode", "num_ctx")},
            "dataset": q.dataset, "item_id": q.item_id, "task": q.task, "cond": q.cond,
            "L": q.L, "pos": q.pos, "layout": self.ctx_cfg.layout if q.cond == "C1" else None,
            "style": t.get("style", "question"), "mode": m.get("mode", "direct"),
            "digits": item.get("meta", {}).get("digits"),
            "prompt_sha": psha, "prompt_version": PROMPT_VERSION,
            "tokens_est_ctx": ctx.tokens_est, "tokens_est_prompt": self.counter_for(q.model_tag)(prompt), "token_scale": m.get("token_scale", self.cfg.get("token_scale", 1.0)),
            "prompt_tokens_real": comp.prompt_tokens, "completion_tokens": comp.completion_tokens,
            "ctx_overflow": bool(n_ctx and comp.prompt_tokens and comp.prompt_tokens >= n_ctx - 2),
            "latency_s": comp.latency_s, "cache_hit": cache_hit,
            "finish_reason": comp.finish_reason, "truncated": truncated,
            "raw": comp.text, "parsed": parsed, "parse_ok": ok, "correct": bool(correct),
            "answer": item["answer"] if q.task == "output" else None,
            "cov": ctx.cov, "purity": ctx.purity, "n_blocks": len(ctx.blocks),
            "ctx_meta": ctx.meta, "cfg_hash": self.cfg_hash, "git": self.git, "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        }

    def run(self, only_models: Optional[List[str]] = None, limit: Optional[int] = None, progress_every: int = 10) -> Dict[str, Any]:
        queries, items_by_task = plan_queries(self.cfg, only_models)
        item_idx = {(t, it["item_id"]): it for t, its in items_by_task.items() for it in its}
        for tag in dict.fromkeys(q.model_tag for q in queries):
            m = self.models[tag]
            if m["backend"] != "mock" and "token_scale" not in m:
                msg = (f"Mô hình '{tag}' chưa có `token_scale` đã hiệu chỉnh. Bộ đếm heuristic có thể ước lượng thấp "
                       f"(pilot: ~1,85 lần), làm độ dài ngữ cảnh thật khác L. Chạy thử `run --limit 20` rồi `calibrate --apply`.")
                if self.cfg["split"] == "test":
                    raise RuntimeError(msg)
                print("CẢNH BÁO: " + msg, flush=True)
        problems = self.preflight(queries, items_by_task)
        if problems:
            raise RuntimeError("Kiểm tra trước khi chạy thất bại:\n  " + "\n  ".join(problems))
        summary: Dict[str, Any] = {}
        for tag in dict.fromkeys(q.model_tag for q in queries):
            m = self.models[tag]
            path = log_path(self.cfg, tag)
            done = {r["qid"] for r in iter_jsonl(path)}
            cached: Dict[str, Dict[str, Any]] = {}
            for r in iter_jsonl(path):
                pk = sha1(json.dumps({"model": r["model"], **{k: r["params"].get(k) for k in ("temperature", "seed", "max_out", "mode", "num_ctx")}}, sort_keys=True))
                cached[r["prompt_sha"] + pk] = r
            todo = [q for q in queries if q.model_tag == tag and q.qid not in done]
            if limit:
                todo = todo[:limit]
            client = make_client(m)
            workers = int(m.get("workers", 1))
            stats = {"n": 0, "ok": 0, "t0": time.time()}
            lock = threading.Lock()
            stop = threading.Event()
            total = len(todo)
            print(f"[{tag}] {total} truy vấn cần chạy ({len(done)} đã có) -> {path}", flush=True)

            def work(q: Query) -> None:
                if stop.is_set():
                    return
                rec = self.run_query(q, item_idx[(q.task_name, q.item_id)], client, cached)
                bad = context_guard(rec)
                if bad:
                    stop.set()
                    raise RuntimeError(f"[{tag}] DỪNG ({q.qid}): {bad}. Bản ghi này không được lưu; sửa rồi chạy lại cùng lệnh.")
                append_jsonl(path, rec)
                with lock:
                    stats["n"] += 1
                    stats["ok"] += int(rec["correct"])
                    if stats["n"] % progress_every == 0 or stats["n"] == total:
                        el = time.time() - stats["t0"]
                        eta = el / stats["n"] * (total - stats["n"])
                        print(f"  [{tag}] {stats['n']}/{total}  đúng {stats['ok']}/{stats['n']}  đã {el/60:.1f} phút, còn ≈{eta/60:.1f} phút", flush=True)

            try:
                if workers <= 1:
                    for q in todo:
                        work(q)
                else:
                    with ThreadPoolExecutor(max_workers=workers) as ex:
                        list(ex.map(work, todo))
            except KeyboardInterrupt:
                stop.set()
                print("Đã dừng theo yêu cầu; chạy lại cùng lệnh để tiếp tục.", flush=True)
                raise
            summary[tag] = {"ran": stats["n"], "correct": stats["ok"], "log": path}
        return summary


def estimate_budget(run_cfg: Dict[str, Any], sample_items: int = 3) -> List[Dict[str, Any]]:
    """Ước lượng số truy vấn và token đầu vào (không gọi mô hình). So với Bảng 13 của đề cương."""
    r = Runner(run_cfg)
    queries, items_by_task = plan_queries(run_cfg)
    item_idx = {(t, it["item_id"]): it for t, its in items_by_task.items() for it in its}
    rows: Dict[Tuple[str, str, str, int], List[float]] = {}
    for q in queries:
        rows.setdefault((q.model_tag, q.task_name, q.cond, q.L), []).append(0.0)
    out = []
    for (tag, tname, cond, L), lst in rows.items():
        n_q = len(lst)
        sample = [q for q in queries if (q.model_tag, q.task_name, q.cond, q.L) == (tag, tname, cond, L)][:sample_items]
        toks = [r.counter_for(q.model_tag)(r.build_prompt(item_idx[(q.task_name, q.item_id)], q)[0]) for q in sample]
        avg = sum(toks) / max(1, len(toks))
        out.append({"model": tag, "task": tname, "cond": cond, "L": L, "queries": n_q, "avg_prompt_tokens": round(avg), "total_Mtokens": round(n_q * avg / 1e6, 3)})
    return out
