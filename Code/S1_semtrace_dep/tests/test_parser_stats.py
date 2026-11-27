import math
import unittest

from it5440.analysis import stats
from it5440.run.parser import extract_answer, extract_function_lines, extract_verdict, grade_output, grade_retrieval
from it5440.run.prompts import keyed_code, output_prompt
from it5440.util import rng_for


class TestParser(unittest.TestCase):
    def test_answer_line(self):
        self.assertEqual(extract_answer("steps...\nANSWER: [127, 1048]"), ("[127, 1048]", True))
        self.assertEqual(extract_answer("x\nANSWER: [1, 2]\nmore\nANSWER: [3, 4]")[0], "[3, 4]")  # lấy dòng cuối
        # ANSWER được bọc trong ký tự định dạng (lỗi chấm sai ở lần chạy scalar 15/11/2026)
        self.assertEqual(extract_answer("so\n\n`ANSWER: 159`")[0], "159")
        self.assertEqual(extract_answer("so\n**ANSWER:** -1001")[0], "-1001")
        self.assertEqual(extract_answer("so\n> ANSWER: [1, 2]")[0], "[1, 2]")

    def test_plain_and_fenced(self):
        self.assertEqual(extract_answer("[1, -2]")[0], "[1, -2]")
        self.assertEqual(extract_answer("Here:\n```python\n[5, 6]\n```")[0], "[5, 6]")
        self.assertEqual(extract_answer("The result is [7, 8].")[0], "[7, 8]")

    def test_assertion_style(self):
        self.assertEqual(extract_answer("```python\nassert fn_ab12(81) == [3, 4]\n```")[0], "[3, 4]")
        self.assertEqual(extract_answer("assert f('a') == 'bc'")[0], "'bc'")

    def test_unparseable(self):
        self.assertEqual(extract_answer("I think it is around two hundred"), (None, False))
        self.assertEqual(extract_answer(""), (None, False))

    def test_nested_literal(self):
        self.assertEqual(extract_answer("ANSWER: [(1, 'a'), (2, 'b')]")[0], "[(1, 'a'), (2, 'b')]")

    def test_grade_is_strict(self):
        self.assertTrue(grade_output("[1, 2]", "[1, 2]"))
        self.assertFalse(grade_output("[1, 2.0]", "[1, 2]"))
        self.assertFalse(grade_output(None, "[1]"))

    def test_verdict(self):
        self.assertTrue(extract_verdict("ok\nVERDICT: CORRECT"))
        self.assertFalse(extract_verdict("VERDICT: INCORRECT"))
        self.assertIsNone(extract_verdict("no verdict"))

    def test_retrieval_roundtrip(self):
        blocks = [{"name": "a", "src": "def a():\n    return 1"}, {"name": "b", "src": "def b(x):\n    y = x + 1\n    return y"}]
        keyed, s, e, exp = keyed_code(blocks, "b", rng_for("k"))
        self.assertEqual(exp, ["def b(x):", "    y = x + 1", "    return y"])
        lines = keyed.splitlines()
        seg = lines[lines.index(next(l for l in lines if l.startswith(s))):]
        self.assertTrue(grade_retrieval("```python\n" + "\n".join(seg) + "\n```", exp))          # có khóa
        self.assertTrue(grade_retrieval("def b(x):\n    y = x + 1\n    return y", exp))           # không khóa
        self.assertFalse(grade_retrieval("def b(x):\n    return x + 1", exp))

    def test_prompt_has_question_twice(self):
        p = output_prompt("def f(x):\n    return [x]", "f", "3")
        self.assertEqual(p.count("What does f(3) return?"), 2)


class TestStats(unittest.TestCase):
    def test_wilson_known(self):
        lo, hi = stats.wilson(50, 100)
        self.assertAlmostEqual(lo, 0.4038, places=3)
        self.assertAlmostEqual(hi, 0.5962, places=3)
        self.assertEqual(stats.wilson(0, 10)[0], 0.0)

    def test_mcnemar_exact(self):
        self.assertAlmostEqual(stats.binom_two_sided_exact(0, 14), 2 / 2 ** 14)  # pilot: 14 tốt hơn, 0 kém hơn
        self.assertEqual(stats.binom_two_sided_exact(5, 5), 1.0)
        self.assertAlmostEqual(stats.binom_two_sided_exact(3, 24), 2 * sum(math.comb(27, i) for i in range(4)) / 2 ** 27)
        self.assertLess(stats.binom_two_sided_exact(3, 24), 1e-4)  # khớp "p < 0,0001" trong báo cáo pilot (C3 vs C1 giữa: 24/3)
        self.assertAlmostEqual(stats.binom_two_sided_exact(11, 12), 1.0)  # pilot: "C1 đầu so với C1 giữa" 11/12, p = 1,0

    def test_pilot_values_reproduced(self):
        self.assertAlmostEqual(stats.binom_two_sided_exact(5, 15), 0.0414, places=3)   # "C1 cuối so với C1 giữa", p = 0,041
        self.assertAlmostEqual(stats.binom_two_sided_exact(8, 11), 0.6476, places=3)   # "C2 so với C1 giữa", p = 0,65
        self.assertAlmostEqual(stats.binom_two_sided_exact(13, 4), 0.0490, places=3)   # "C1 đầu so với C1 cuối", p = 0,049

    def test_holm(self):
        adj = stats.holm({"a": 0.01, "b": 0.04, "c": 0.03})
        self.assertAlmostEqual(adj["a"], 0.03)
        self.assertAlmostEqual(adj["c"], 0.06)
        self.assertAlmostEqual(adj["b"], 0.06)   # đơn điệu: không nhỏ hơn giá trị trước
        self.assertTrue(all(0 <= v <= 1 for v in adj.values()))

    def test_sample_sizes_match_proposal(self):
        self.assertEqual(stats.sample_size_two_props(0.5, 0.6), 385)
        self.assertEqual(stats.sample_size_two_props(0.5, 0.65), 167)
        self.assertEqual(stats.sample_size_two_props(0.3, 0.45), 160)

    def test_bootstrap_ci_covers_truth(self):
        bits = [1] * 70 + [0] * 30
        r = stats.bootstrap(100, lambda idx: sum(bits[i] for i in idx) / len(idx), 2000, 1)
        self.assertAlmostEqual(r["point"], 0.7)
        self.assertTrue(r["lo"] < 0.7 < r["hi"])
        self.assertTrue(0.55 < r["lo"] and r["hi"] < 0.85)


if __name__ == "__main__":
    unittest.main()
