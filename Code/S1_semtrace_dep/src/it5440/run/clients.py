"""Client gọi mô hình. Chỉ dùng urllib (không cần cài thêm gói).

Backend:
  ollama    : POST {base_url}/api/chat (mô hình mở chạy cục bộ; trả về số token thật).
  openai    : POST {base_url}/chat/completions (OpenAI, vLLM, LM Studio, OpenRouter... tương thích).
  anthropic : POST https://api.anthropic.com/v1/messages.
  mock      : mô hình giả lập (kiểm thử đường ống, KHÔNG dùng để báo cáo kết quả).

Khóa API đọc từ biến môi trường tên `api_key_env` trong cấu hình; KHÔNG bao giờ ghi khóa vào cấu hình
hoặc nhật ký.
"""
from __future__ import annotations

import json
import os
import random
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Dict, Optional


@dataclass
class Completion:
    text: str
    prompt_tokens: Optional[int]
    completion_tokens: Optional[int]
    finish_reason: str          # "stop" | "length" | "other"
    latency_s: float
    model_version: str = ""


class _RateLimiter:
    def __init__(self, max_rpm: Optional[float]):
        self.min_interval = 60.0 / max_rpm if max_rpm else 0.0
        self.lock = threading.Lock()
        self.next_time = 0.0

    def wait(self) -> None:
        if not self.min_interval:
            return
        with self.lock:
            now = time.monotonic()
            delay = max(0.0, self.next_time - now)
            self.next_time = max(now, self.next_time) + self.min_interval
        if delay:
            time.sleep(delay)


def post_json(url: str, payload: Dict[str, Any], headers: Dict[str, str], timeout: float = 900.0, retries: int = 4) -> Dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    last: Optional[Exception] = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", **headers})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:400]
            if e.code in (408, 409, 429, 500, 502, 503, 504, 529) and attempt < retries:
                last = RuntimeError(f"HTTP {e.code}: {body}")
            else:
                raise RuntimeError(f"HTTP {e.code} từ {url.split('?')[0]}: {body}") from None
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last = e
            if attempt >= retries:
                raise RuntimeError(f"Không kết nối được {url.split('?')[0]}: {e}") from None
        time.sleep(min(60.0, (2 ** attempt) * (1 + random.random())))
    raise RuntimeError(f"Hết số lần thử: {last}")


class Client:
    def __init__(self, cfg: Dict[str, Any]):
        self.cfg = cfg
        self.limiter = _RateLimiter(cfg.get("max_rpm"))

    def complete(self, prompt: str, *, max_tokens: int, temperature: float, seed: Optional[int]) -> Completion:
        self.limiter.wait()
        return self._complete(prompt, max_tokens=max_tokens, temperature=temperature, seed=seed)

    def _complete(self, prompt: str, *, max_tokens: int, temperature: float, seed: Optional[int]) -> Completion:
        raise NotImplementedError


class OllamaClient(Client):
    def _complete(self, prompt, *, max_tokens, temperature, seed):
        base = self.cfg.get("base_url", "http://localhost:11434").rstrip("/")
        options: Dict[str, Any] = {"temperature": temperature, "num_predict": max_tokens}
        if seed is not None:
            options["seed"] = seed
        if "num_ctx" in self.cfg:
            options["num_ctx"] = self.cfg["num_ctx"]
        payload = {
            "model": self.cfg["model"],
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "options": options,
            "keep_alive": self.cfg.get("keep_alive", "30m"),
        }
        t0 = time.time()
        res = post_json(f"{base}/api/chat", payload, {}, timeout=self.cfg.get("timeout_s", 3600))
        lat = time.time() - t0
        reason = res.get("done_reason", "stop")
        return Completion(
            text=(res.get("message") or {}).get("content", ""),
            prompt_tokens=res.get("prompt_eval_count"),
            completion_tokens=res.get("eval_count"),
            finish_reason="length" if reason == "length" else ("stop" if reason == "stop" else "other"),
            latency_s=lat,
            model_version=res.get("model", self.cfg["model"]),
        )


class OpenAIClient(Client):
    def _complete(self, prompt, *, max_tokens, temperature, seed):
        base = self.cfg.get("base_url", "https://api.openai.com/v1").rstrip("/")
        key = os.environ.get(self.cfg.get("api_key_env", "OPENAI_API_KEY"), "")
        headers = {"Authorization": f"Bearer {key}"} if key else {}
        payload: Dict[str, Any] = {
            "model": self.cfg["model"],
            "messages": [{"role": "user", "content": prompt}],
            self.cfg.get("max_tokens_field", "max_tokens"): max_tokens,
        }
        if not self.cfg.get("omit_temperature"):
            payload["temperature"] = temperature
        if seed is not None and self.cfg.get("send_seed", True):
            payload["seed"] = seed
        t0 = time.time()
        res = post_json(f"{base}/chat/completions", payload, headers, timeout=self.cfg.get("timeout_s", 1800))
        lat = time.time() - t0
        ch = res["choices"][0]
        fr = ch.get("finish_reason")
        usage = res.get("usage") or {}
        return Completion(
            text=(ch.get("message") or {}).get("content") or "",
            prompt_tokens=usage.get("prompt_tokens"),
            completion_tokens=usage.get("completion_tokens"),
            finish_reason="length" if fr == "length" else ("stop" if fr == "stop" else "other"),
            latency_s=lat,
            model_version=res.get("model", self.cfg["model"]),
        )


class AnthropicClient(Client):
    def _complete(self, prompt, *, max_tokens, temperature, seed):
        base = self.cfg.get("base_url", "https://api.anthropic.com").rstrip("/")
        key = os.environ.get(self.cfg.get("api_key_env", "ANTHROPIC_API_KEY"), "")
        headers = {"x-api-key": key, "anthropic-version": self.cfg.get("anthropic_version", "2023-06-01")}
        payload: Dict[str, Any] = {
            "model": self.cfg["model"],
            "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": prompt}],
        }
        if not self.cfg.get("omit_temperature"):
            payload["temperature"] = temperature
        t0 = time.time()
        res = post_json(f"{base}/v1/messages", payload, headers, timeout=self.cfg.get("timeout_s", 1800))
        lat = time.time() - t0
        text = "".join(b.get("text", "") for b in res.get("content", []) if b.get("type") == "text")
        sr = res.get("stop_reason")
        usage = res.get("usage") or {}
        return Completion(
            text=text,
            prompt_tokens=usage.get("input_tokens"),
            completion_tokens=usage.get("output_tokens"),
            finish_reason="length" if sr == "max_tokens" else ("stop" if sr in ("end_turn", "stop_sequence") else "other"),
            latency_s=lat,
            model_version=res.get("model", self.cfg["model"]),
        )


def make_client(cfg: Dict[str, Any]) -> Client:
    backend = cfg["backend"]
    if backend == "ollama":
        return OllamaClient(cfg)
    if backend == "openai":
        return OpenAIClient(cfg)
    if backend == "anthropic":
        return AnthropicClient(cfg)
    if backend == "mock":
        from .mock import MockClient

        return MockClient(cfg)
    raise ValueError(f"backend không hợp lệ: {backend}")
