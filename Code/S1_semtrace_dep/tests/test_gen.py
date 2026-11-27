import ast
import unittest

from it5440.gen import interp
from it5440.gen.build import strict_eq, verify_d1, verify_d2_like
from it5440.gen.d1_semtrace import make_d1_item
from it5440.gen.d2_dep import D2Params, layer_sizes, make_d2_item, necessary_source
from it5440.gen.utils_lib import make_util, n_templates
from it5440.gen.names import NamePool
from it5440.util import rng_for


def _args(call_args):
    node = ast.parse(f"f({call_args})", mode="eval").body
    return [ast.literal_eval(a) for a in node.args]


class TestNames(unittest.TestCase):
    def test_unique_names_within_item(self):
        # Bài học pilot: không được trùng tên hàm đích với hàm gây nhiễu (fn_810b).
        for i in range(60):
            it = make_d2_item(i, "dev", 1, D2Params(pool_tokens=6000))
            names = [n["name"] for n in it["necessary"]] + [p["name"] for p in it["pool"]]
            self.assertEqual(len(names), len(set(names)), f"trùng tên ở mục {i}")


class TestD2(unittest.TestCase):
    def test_layer_sizes(self):
        self.assertEqual(layer_sizes(3, 2), [2, 1])
        self.assertEqual(layer_sizes(5, 2), [3, 2])
        self.assertEqual(sum(layer_sizes(7, 3)), 7)

    def test_necessary_closure_and_answer(self):
        for i in range(40):
            p = D2Params(k=[3, 5][i % 2], depth=[1, 2][(i // 2) % 2], m=2 + i % 2, branch=bool(i % 3), pool_tokens=1500)
            it = make_d2_item(i, "dev", 7, p)
            self.assertIsNone(verify_d2_like(it), f"mục {i}")
            self.assertEqual(len([n for n in it["necessary"] if n["kind"] == "dep"]), p.k)
            ans = ast.literal_eval(it["answer"])
            self.assertTrue(isinstance(ans, list) and all(isinstance(v, int) for v in ans))

    def test_interp_matches_exec(self):
        for i in range(30):
            it = make_d2_item(i, "dev", 11, D2Params(pool_tokens=800, indirect=bool(i % 2), k=5))
            src = necessary_source(it)
            ns = {}
            exec(compile(src, "<t>", "exec"), ns)  # mã do chính bộ sinh tạo ra
            real = ns[it["target"]](*_args(it["call_args"]))
            self.assertTrue(strict_eq(real, interp.evaluate(src, it["target"], _args(it["call_args"]))))

    def test_branch_prevents_pure_offset(self):
        # Có nhánh chẵn/lẻ: hai đầu vào cùng tính chẵn lẻ khác nhau 1 đơn vị không nhất thiết lệch đúng 1 đơn vị.
        it = make_d2_item(0, "dev", 3, D2Params(m=2, branch=True, k=3, depth=1, pool_tokens=500))
        self.assertIn("% 2 == 0", necessary_source(it))

    def test_deterministic(self):
        a = make_d2_item(5, "dev", 3, D2Params(pool_tokens=1500))
        b = make_d2_item(5, "dev", 3, D2Params(pool_tokens=1500))
        self.assertEqual(a, b)
        c = make_d2_item(5, "test", 3, D2Params(pool_tokens=1500))
        self.assertNotEqual(a["target"], c["target"])  # dev/test dùng chuỗi ngẫu nhiên khác nhau


class TestD1(unittest.TestCase):
    def test_semtrace_digits(self):
        for digits in (2, 3, 4):
            for i in range(20):
                it = make_d1_item(i, "dev", 1, digits=digits, pool_tokens=300)
                self.assertIsNone(verify_d1(it))
                src = it["necessary"][0]["src"]
                consts = [abs(int(tok)) for ln in src.splitlines() if "arr[" in ln for tok in ln.split("=")[-1].split() if tok.isdigit()]
                if digits == 2:
                    self.assertTrue(all(c <= 100 for c in consts))
                else:
                    self.assertTrue(all(10 ** (digits - 1) <= c < 10 ** digits for c in consts), consts)


class TestUtils(unittest.TestCase):
    def test_all_templates_parse(self):
        rng = rng_for("t")
        names = NamePool(rng)
        for _ in range(n_templates() * 6):
            nm, src = make_util(rng, names)
            ast.parse(src)
            self.assertIn(f"def {nm}(", src)

    def test_strict_eq(self):
        self.assertFalse(strict_eq(1, True))
        self.assertFalse(strict_eq([1], [1.0]))
        self.assertTrue(strict_eq([1, [2, "a"]], [1, [2, "a"]]))
        self.assertFalse(strict_eq((1, 2), [1, 2]))


if __name__ == "__main__":
    unittest.main()


class TestD2Grid(unittest.TestCase):
    def test_k_depth_grid_balanced(self):
        from it5440.gen.build import _d2_params_for
        seen = {}
        for i in range(8):
            q = _d2_params_for({"k": [3, 5], "depth": [1, 2], "m": 3}, i)
            seen[(q["k"], q["depth"])] = seen.get((q["k"], q["depth"]), 0) + 1
        self.assertEqual(seen, {(3, 1): 2, (3, 2): 2, (5, 1): 2, (5, 2): 2})
        self.assertEqual(_d2_params_for({"k": 3, "depth": 2}, 7)["k"], 3)


class TestD2Ret(unittest.TestCase):
    def test_ret_last_returns_int_and_list_is_default(self):
        import json
        import os
        import tempfile
        from it5440.gen.build import build
        base = {"dataset": "d2", "n": 4, "params": {"k": 3, "depth": 1, "m": 2, "pool_tokens": 4500}}
        with tempfile.TemporaryDirectory() as td:
            pa, pb = os.path.join(td, "a.jsonl"), os.path.join(td, "b.jsonl")
            build(dict(base, name="a"), "dev", out=pa)
            build(dict(base, name="b", params=dict(base["params"], ret="last")), "dev", out=pb)
            A = [json.loads(l) for l in open(pa, encoding="utf-8")]
            B = [json.loads(l) for l in open(pb, encoding="utf-8")]
        self.assertEqual(len(A), len(B))
        for a, b in zip(A, B):
            self.assertTrue(str(a["answer"]).startswith("["))
            self.assertEqual(a["target"], b["target"])
            self.assertEqual(int(b["answer"]), json.loads(a["answer"])[-1])
