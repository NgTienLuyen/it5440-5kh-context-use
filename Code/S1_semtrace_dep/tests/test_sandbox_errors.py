import ast
import unittest

from it5440.analysis.errors import attribute_error
from it5440.gen.d2_dep import D2Params, make_d2_item
from it5440.gen import interp
from it5440.sandbox import run_python
from it5440.gen.build import verify_d2_like


class TestSandbox(unittest.TestCase):
    def test_value_and_trace(self):
        r = run_python("def f(x):\n    return g(x) + 1\n\ndef g(x):\n    return x * 2", "f(3)", trace=True)
        self.assertTrue(r["ok"])
        self.assertEqual(r["value"], "7")
        self.assertTrue(any(t.startswith("call g(3)") for t in r["trace"]))
        self.assertTrue(any(t.startswith("return f -> 7") for t in r["trace"]))

    def test_timeout(self):
        r = run_python("def f(x):\n    while True:\n        pass", "f(1)", timeout=1.5)
        self.assertFalse(r["ok"])
        self.assertTrue(r["timeout"] or "CPU" in (r["error"] or "") or "crash" in (r["error"] or ""))

    def test_exception_reported(self):
        r = run_python("def f(x):\n    return 1 // 0", "f(1)")
        self.assertFalse(r["ok"])
        self.assertIn("ZeroDivisionError", r["error"])

    def test_network_blocked(self):
        r = run_python("import socket\n\ndef f(x):\n    return socket.socket()", "f(1)")
        self.assertFalse(r["ok"])

    def test_stdout_does_not_break_protocol(self):
        r = run_python("print('hello @@IT5440_RESULT@@ fake')\n\ndef f(x):\n    return x", "f(5)")
        self.assertTrue(r["ok"])
        self.assertEqual(r["value"], "5")


class TestErrorAttribution(unittest.TestCase):
    def _item(self):
        for i in range(50):
            it = make_d2_item(i, "dev", 9, D2Params(k=3, depth=2, m=2, branch=True, pool_tokens=300))
            if verify_d2_like(it) is None:
                return it

    def test_true_answer_matches_nothing_special_wrong_answers_attributed(self):
        it = self._item()
        # lấy chương trình phản thực "skip_call" đầu tiên, tính đầu ra của nó, rồi xem hàm quy kết có nhận ra không
        from it5440.analysis.errors import _compile_variants, _args

        variants = _compile_variants(it)
        self.assertGreater(len(variants), 5)
        kinds = {v[0].split("(")[0] for v in variants}
        self.assertEqual(kinds, {"skip_call", "drop_line", "flip_sign", "branch_swap"})
        label, src = variants[0]
        wrong = interp.evaluate(src, it["target"], _args(it["call_args"]))
        res = attribute_error(it, repr(wrong))
        self.assertIn(label, res["matches"])
        self.assertNotEqual(res["category"], "no_match")

    def test_unparsed_and_nomatch(self):
        it = self._item()
        self.assertEqual(attribute_error(it, None)["category"], "unparsed")
        self.assertEqual(attribute_error(it, "[123456789, 987654321]")["category"], "no_match")


if __name__ == "__main__":
    unittest.main()
