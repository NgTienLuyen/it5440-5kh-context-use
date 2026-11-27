"""Unit + integration tests (stdlib unittest, no model, no network).

    python3 -m unittest discover -s tests -v
"""
import glob, json, os, shutil, subprocess, sys, unittest

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import build_dataset  # noqa: E402
import mock_ollama  # noqa: E402
from run_pilot import parse_answer  # noqa: E402
from summarize import holm, mcnemar, wilson  # noqa: E402


class TestParse(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(parse_answer("v0 = 12\nANSWER: 1047")["pred"], 1047)

    def test_markdown_and_commas(self):
        self.assertEqual(parse_answer("**ANSWER:** 1,234")["pred"], 1234)
        self.assertEqual(parse_answer("ANSWER: `-17`")["pred"], -17)

    def test_last_answer_wins(self):
        self.assertEqual(parse_answer("ANSWER: 5\nwait, recheck\nANSWER: 7")["pred"], 7)

    def test_unknown(self):
        self.assertEqual(parse_answer("ANSWER: UNKNOWN")["pred"], "UNKNOWN")

    def test_no_answer_line_is_wrong_but_lenient_keeps_last_int(self):
        a = parse_answer("x = 1 + 81 = 82\nx = 82 + 81 = 163")
        self.assertIsNone(a["pred"])
        self.assertFalse(a["parsed"])
        self.assertEqual(a["lenient"], 163)

    def test_template_echo_is_not_an_answer(self):
        self.assertIsNone(parse_answer("ANSWER: <integer>")["pred"])


DISPATCH = '''def fn_aaaa(x):
    return x + 1

def fn_bbbb(x):
    return x - 1

TBL_cccc = {"p": fn_aaaa, "q": fn_bbbb}

def fn_dddd(x):
    return x * 2

def fn_eeee(x):
    key = "p" if x % 2 == 0 else "q"
    v0 = TBL_cccc[key](x + 3)
    return fn_dddd(v0)'''

CALLBACK = '''def fn_aaaa(x):
    return x + 1

def fn_hhhh(f, x):
    return f(x - 2)

def fn_eeee(x):
    return fn_hhhh(fn_aaaa, x)'''


class TestClosure(unittest.TestCase):
    def test_call_edges_miss_dispatch(self):
        names, _ = build_dataset.closure(DISPATCH, "fn_eeee", "call")
        self.assertEqual(sorted(names), ["fn_dddd", "fn_eeee"])

    def test_reference_closure_follows_table(self):
        names, code = build_dataset.closure(DISPATCH, "fn_eeee", "ref")
        self.assertEqual(sorted(names), ["TBL_cccc", "fn_aaaa", "fn_bbbb", "fn_dddd", "fn_eeee"])
        self.assertEqual(build_dataset.run_module(code, "fn_eeee", 4), 16)

    def test_callback(self):
        self.assertEqual(sorted(build_dataset.closure(CALLBACK, "fn_eeee", "call")[0]), ["fn_eeee", "fn_hhhh"])
        self.assertIn("fn_aaaa", build_dataset.closure(CALLBACK, "fn_eeee", "ref")[0])

    def test_position_window_keeps_filler_and_order(self):
        filler = ["f%d" % i for i in range(20)]
        for p in (0.0, 0.5, 1.0):
            out = build_dataset.insert_needed(filler, ["A", "B", "C"], [0, 2, 4], 5, p)
            self.assertEqual([b for b in out if b.startswith("f")], filler)
            self.assertLess(out.index("A"), out.index("B"))
        self.assertEqual(build_dataset.insert_needed(filler, ["A", "B"], [0, 3], 4, 0.0)[0], "A")
        self.assertEqual(build_dataset.insert_needed(filler, ["A", "B"], [0, 3], 4, 1.0)[-1], "B")


class TestStats(unittest.TestCase):
    def test_mcnemar(self):
        self.assertEqual(mcnemar(0, 0), 1.0)
        self.assertAlmostEqual(mcnemar(12, 0), 2 / 2 ** 12)
        self.assertAlmostEqual(mcnemar(3, 3), 1.0)

    def test_wilson(self):
        lo, hi = wilson(0, 40)
        self.assertEqual(lo, 0.0)
        self.assertAlmostEqual(hi, 8.76, places=1)

    def test_holm(self):
        self.assertEqual(holm([0.01, 0.04]), [0.02, 0.04])


class TestData(unittest.TestCase):
    def test_sha_and_ground_truth(self):
        self.assertTrue(build_dataset.verify())


class TestIntegration(unittest.TestCase):
    """End-to-end on the mock server: run 1 item of every core phase, summarise, check the outputs."""

    def test_run_and_summarize(self):
        srv, url = mock_ollama.start()
        tag = "selftest"
        try:
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
            subprocess.run([sys.executable, "run_pilot.py", "--host", url, "run", "--max-items", "1", "--core-only",
                            "--tag", tag, "--hours", "1"], cwd=ROOT, check=True, capture_output=True, env=env)
            runs = glob.glob(os.path.join(ROOT, "outputs", tag + "_*"))
            self.assertEqual(len(runs), 1)
            with open(os.path.join(runs[0], "results.jsonl"), encoding="utf-8") as fh:
                rows = [json.loads(l) for l in fh]
            self.assertEqual(len(rows), 16)                      # 4 core phases x 4 conditions x 1 item
            self.assertTrue(all(r["status"] == "ok" for r in rows))
            byc = {r["cond"]: r for r in rows if r["exp"] == "B"}
            self.assertEqual(byc["C3call"]["pred"], "UNKNOWN")  # evidence missing -> mock says UNKNOWN
            self.assertTrue(byc["C0"]["correct"])
            subprocess.run([sys.executable, "summarize.py", runs[0]], cwd=ROOT, check=True, capture_output=True, env=env)
            self.assertTrue(os.path.exists(os.path.join(runs[0], "report.md")))
        finally:
            srv.shutdown()
            srv.server_close()
            for d in glob.glob(os.path.join(ROOT, "outputs", tag + "_*")):
                shutil.rmtree(d, ignore_errors=True)
            for z in glob.glob(os.path.join(ROOT, "bundle_%s_*.zip" % tag)):
                os.remove(z)


if __name__ == "__main__":
    unittest.main()
