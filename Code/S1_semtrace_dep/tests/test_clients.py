"""Kiểm thử các client HTTP với máy chủ giả (Ollama, OpenAI-compatible, Anthropic) chạy cục bộ."""
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

from it5440.run.clients import make_client


class _H(BaseHTTPRequestHandler):
    calls = []
    fail_first = {"n": 0}

    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        _H.calls.append((self.path, body, dict(self.headers)))
        if self.path == "/flaky/v1/chat/completions" and _H.fail_first["n"] < 2:
            _H.fail_first["n"] += 1
            self.send_response(503); self.end_headers(); self.wfile.write(b'{"error":"busy"}'); return
        if self.path == "/api/chat":
            out = {"model": body["model"], "message": {"content": "ANSWER: [1, 2]"}, "done_reason": "length" if body["options"]["num_predict"] < 10 else "stop",
                   "prompt_eval_count": 1234, "eval_count": 7}
        elif self.path.endswith("/chat/completions"):
            out = {"model": body["model"], "choices": [{"message": {"content": "ANSWER: [3]"}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 55, "completion_tokens": 4}}
        elif self.path == "/v1/messages":
            out = {"model": body["model"], "content": [{"type": "text", "text": "ANSWER: [4]"}], "stop_reason": "max_tokens", "usage": {"input_tokens": 66, "output_tokens": 5}}
        else:
            self.send_response(404); self.end_headers(); return
        data = json.dumps(out).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(data)


class TestClients(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = HTTPServer(("127.0.0.1", 0), _H)
        cls.base = f"http://127.0.0.1:{cls.srv.server_port}"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def test_ollama(self):
        c = make_client({"backend": "ollama", "model": "qwen2.5-coder:7b", "base_url": self.base, "num_ctx": 8192})
        r = c.complete("hi", max_tokens=100, temperature=0.0, seed=3)
        self.assertEqual((r.text, r.prompt_tokens, r.completion_tokens, r.finish_reason), ("ANSWER: [1, 2]", 1234, 7, "stop"))
        path, body, _ = _H.calls[-1]
        self.assertEqual(body["options"], {"temperature": 0.0, "num_predict": 100, "seed": 3, "num_ctx": 8192})
        self.assertFalse(body["stream"])
        r2 = c.complete("hi", max_tokens=5, temperature=0.0, seed=3)
        self.assertEqual(r2.finish_reason, "length")

    def test_openai_and_no_key_leak(self):
        import os
        os.environ["TEST_KEY_X"] = "sk-secret"
        c = make_client({"backend": "openai", "model": "m", "base_url": self.base + "/v1", "api_key_env": "TEST_KEY_X", "max_tokens_field": "max_completion_tokens"})
        r = c.complete("hi", max_tokens=50, temperature=0.0, seed=1)
        self.assertEqual((r.prompt_tokens, r.completion_tokens, r.finish_reason), (55, 4, "stop"))
        path, body, headers = _H.calls[-1]
        self.assertEqual(body["max_completion_tokens"], 50)
        self.assertNotIn("max_tokens", body)
        self.assertEqual(headers["Authorization"], "Bearer sk-secret")
        self.assertNotIn("sk-secret", json.dumps(r.__dict__))   # khóa không lọt vào kết quả trả về (và do đó không vào nhật ký)

    def test_retry_on_503(self):
        _H.fail_first["n"] = 0
        c = make_client({"backend": "openai", "model": "m", "base_url": self.base + "/flaky/v1"})
        import it5440.run.clients as cl
        orig = cl.time.sleep
        cl.time.sleep = lambda s: None
        try:
            r = c.complete("hi", max_tokens=5, temperature=0.0, seed=None)
        finally:
            cl.time.sleep = orig
        self.assertEqual(r.text, "ANSWER: [3]")

    def test_anthropic(self):
        c = make_client({"backend": "anthropic", "model": "x", "base_url": self.base, "api_key_env": "NOPE"})
        r = c.complete("hi", max_tokens=9, temperature=0.0, seed=None)
        self.assertEqual((r.text, r.finish_reason, r.prompt_tokens), ("ANSWER: [4]", "length", 66))
        self.assertEqual(_H.calls[-1][1]["max_tokens"], 9)

    def test_http_error_message_has_no_headers(self):
        c = make_client({"backend": "anthropic", "model": "m", "base_url": self.base + "/zzz", "api_key_env": "TEST_KEY_X"})
        with self.assertRaises(RuntimeError) as cm:
            c.complete("hi", max_tokens=5, temperature=0.0, seed=None)
        self.assertNotIn("sk-secret", str(cm.exception))


class TestContextGuard(unittest.TestCase):
    def test_guard(self):
        from it5440.run.runner import context_guard
        self.assertIsNone(context_guard({"is_mock": True, "prompt_tokens_real": 5, "tokens_est_prompt": 9000}))
        self.assertIsNone(context_guard({"prompt_tokens_real": 7000, "tokens_est_prompt": 3800}))      # ước lượng thấp: bình thường
        self.assertIsNone(context_guard({"prompt_tokens_real": 7000, "tokens_est_prompt": 7500}))
        self.assertIn("cắt", context_guard({"prompt_tokens_real": 4090, "tokens_est_prompt": 16000}))    # ngữ cảnh nạp 4096
        self.assertIn("chạm", context_guard({"prompt_tokens_real": 8190, "ctx_overflow": True, "tokens_est_prompt": 8000}))
        self.assertIsNone(context_guard({"prompt_tokens_real": None, "tokens_est_prompt": 9000}))


if __name__ == "__main__":
    unittest.main()
