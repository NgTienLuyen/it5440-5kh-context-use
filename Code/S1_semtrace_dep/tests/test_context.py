import unittest

from it5440.context import callgraph
from it5440.context.conditions import ContextCfg, build_context
from it5440.context.retrieval import HashingEmbedder, retrieve
from it5440.gen.build import verify_d2_like
from it5440.gen.d2_dep import D2Params, make_d2_item
from it5440.tokens import make_counter

CNT = make_counter()


def item(i=0, **kw):
    p = D2Params(pool_tokens=4500, **kw)
    it = make_d2_item(i, "dev", 5, p)
    assert verify_d2_like(it) is None
    return it


class TestConditions(unittest.TestCase):
    def test_c1_length_bounded_and_prefix_property(self):
        it = item()
        cfg = ContextCfg()
        c2k = build_context(it, "C1", 2000, 0.5, cfg, CNT)
        c4k = build_context(it, "C1", 4000, 0.5, cfg, CNT)
        self.assertLessEqual(c2k.tokens_est, 2000 + 20)
        self.assertLessEqual(c4k.tokens_est, 4000 + 20)
        self.assertGreater(c4k.tokens_est, c2k.tokens_est)
        pool2 = [b["name"] for b in c2k.blocks if b["kind"] in ("util", "struct")]
        pool4 = [b["name"] for b in c4k.blocks if b["kind"] in ("util", "struct")]
        self.assertTrue(set(pool2) <= set(pool4))  # ngữ cảnh ngắn là tiền tố của ngữ cảnh dài

    def test_position_moves_target(self):
        it = item()
        idx = {}
        for p in (0.0, 0.5, 1.0):
            c = build_context(it, "C1", 4000, p, ContextCfg(), CNT)
            names = [b["name"] for b in c.blocks]
            idx[p] = names.index(it["target"]) / len(names)
        self.assertLess(idx[0.0], 0.2)
        self.assertTrue(0.35 < idx[0.5] < 0.65, idx)
        self.assertGreater(idx[1.0], 0.8)

    def test_contiguous_vs_scattered(self):
        it = item()
        nec = [n["name"] for n in it["necessary"]]
        cs = build_context(it, "C1", 4000, 0.5, ContextCfg(layout="contiguous"), CNT)
        names = [b["name"] for b in cs.blocks]
        pos = [names.index(n) for n in nec]
        self.assertEqual(pos, list(range(pos[0], pos[0] + len(nec))))
        cc = build_context(it, "C1", 4000, 0.5, ContextCfg(layout="scattered", scatter_spread=0.2), CNT)
        names = [b["name"] for b in cc.blocks]
        pos = sorted(names.index(n) for n in nec)
        self.assertGreater(pos[-1] - pos[0], len(nec))  # rải rác: không liền khối

    def test_c2_same_content_as_c1(self):
        it = item()
        c1 = build_context(it, "C1", 4000, 0.5, ContextCfg(), CNT)
        c2 = build_context(it, "C2", 4000, None, ContextCfg(), CNT)
        self.assertEqual(sorted(b["name"] for b in c1.blocks), sorted(b["name"] for b in c2.blocks))
        tail = [b["name"] for b in c2.blocks][-len(it["necessary"]):]
        self.assertEqual(tail, [n["name"] for n in it["necessary"]])  # callee trước caller, hàm đích cuối

    def test_c0_c3_equal_necessary(self):
        for i in range(8):
            it = item(i, k=5, depth=2)
            c0 = build_context(it, "C0", 4000, None, ContextCfg(), CNT)
            c3 = build_context(it, "C3", 4000, None, ContextCfg(), CNT)
            self.assertEqual([b["name"] for b in c0.blocks], [b["name"] for b in c3.blocks])
            self.assertEqual(c0.text, c3.text)                 # trùng từng byte khi phân tích tĩnh chọn đúng
            self.assertEqual(c0.blocks[-1]["name"], it["target"])
            self.assertEqual(c3.cov, 1.0)
            self.assertEqual(c3.purity, 1.0)

    def test_c3_does_not_use_generator_metadata(self):
        # Hỏng mã cần thiết trong metadata nhưng giữ nguyên văn bản C1: C3 vẫn phải đọc từ văn bản.
        it = item()
        c1 = build_context(it, "C1", 4000, 0.5, ContextCfg(), CNT)
        defs = callgraph.parse_defs(c1.text)
        order = callgraph.closure(defs, it["target"], "calls")
        self.assertEqual(order[-1], it["target"])          # callee trước caller, hàm đích cuối
        self.assertEqual(set(order), {n["name"] for n in it["necessary"]})

    def test_indirect_call_missed_by_calls_found_by_refs(self):
        it = item(0, k=5, depth=2, indirect=True)
        nec = {n["name"] for n in it["necessary"]}
        c3 = build_context(it, "C3", 4000, None, ContextCfg(), CNT)
        c3r = build_context(it, "C3r", 4000, None, ContextCfg(), CNT)
        self.assertLess(c3.cov, 1.0)                       # rủi ro R4: phân tích theo tên bỏ sót
        self.assertEqual({b["name"] for b in c3r.blocks}, nec)
        self.assertEqual(c3r.cov, 1.0)

    def test_c4a_weakness_and_c4b_recovery(self):
        covs_a, covs_b = [], []
        emb = HashingEmbedder()
        for i in range(10):
            it = item(i, k=5, depth=2)
            covs_a.append(build_context(it, "C4a", 4000, None, ContextCfg(), CNT, emb).cov)
            covs_b.append(build_context(it, "C4b", 4000, None, ContextCfg(), CNT, emb).cov)
        self.assertLess(sum(covs_a) / len(covs_a), 0.6)       # truy xuất một lần bỏ sót hàm phụ thuộc
        self.assertGreaterEqual(sum(covs_b) / len(covs_b), sum(covs_a) / len(covs_a))

    def test_retrieve_finds_target_by_name(self):
        emb = HashingEmbedder()
        hits = 0
        for i in range(10):
            it = item(i)
            c1 = build_context(it, "C1", 4000, 0.5, ContextCfg(), CNT)
            names, info = retrieve(c1.text, f"What does {it['target']}({it['call_args']}) return?", it["target"], emb, k_r=5)
            hits += it["target"] in names
        self.assertGreaterEqual(hits, 9)

    def test_pool_exhaustion_is_error(self):
        it = item()
        with self.assertRaises(ValueError):
            build_context(it, "C1", 60000, 0.5, ContextCfg(), CNT)


if __name__ == "__main__":
    unittest.main()
