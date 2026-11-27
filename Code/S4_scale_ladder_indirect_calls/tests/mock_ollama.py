"""Minimal mock of the Ollama HTTP API for tests (SIMULATED answers, never real results).

It answers /api/chat by executing the code in the prompt: correct on short prompts, wrong on long ones,
UNKNOWN when the code is incomplete. Used only by tests/test_pipeline.py.
"""
import json, re, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODELS = ["qwen2.5-coder:3b", "qwen2.5-coder:7b", "qwen2.5-coder:14b"]


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/api/version":
            return self._send({"version": "mock"})
        if self.path == "/api/tags":
            return self._send({"models": [{"name": m} for m in MODELS]})
        self._send({"error": "not found"}, 404)

    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        if self.path == "/api/generate":
            return self._send({"done": True})
        if d.get("model") not in MODELS:
            return self._send({"error": "model not found"}, 404)
        prompt = d["messages"][0]["content"]
        f, x = re.search(r"What does (\w+)\((\d+)\) return", prompt).groups()
        code = prompt.split("```python\n", 1)[1].rsplit("\n```", 1)[0]
        try:
            ns = {}
            exec(code, ns)
            y = ns[f](int(x))
            ans = "ANSWER: %d" % (y if len(prompt) < 3000 else y + 1)
        except NameError:
            ans = "ANSWER: UNKNOWN"
        self._send({"model": d["model"], "message": {"role": "assistant", "content": "trace...\n" + ans},
                    "done": True, "done_reason": "stop", "prompt_eval_count": int(17 + len(prompt) / 2.3),
                    "eval_count": 50, "total_duration": 10 ** 7, "load_duration": 0,
                    "prompt_eval_duration": 10 ** 6, "eval_duration": 10 ** 6})


def start():
    """Start on a free port in a daemon thread; returns (server, base_url)."""
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d" % srv.server_address[1]
