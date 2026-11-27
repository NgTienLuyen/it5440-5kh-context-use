"""Kiểm thử đầu-cuối bằng mô hình giả lập có hiệu ứng vị trí cài sẵn: phân tích phải khôi phục đúng hiệu ứng đó."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from it5440 import util
from it5440.analysis.report import generate_report
from it5440.gen.build import build
from it5440.run.runner import Runner
from it5440.verify.rq3 import Verifier


class TestPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="it5440_test_"))
        cls.rel = f"logs/dev/_test_{cls.tmp.name}"

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)
        for d in (util.resolve(f"logs/dev/_t_{cls.tmp.name}"), util.resolve(f"results/dev/_t_{cls.tmp.name}")):
            shutil.rmtree(d, ignore_errors=True)

    def test_end_to_end(self):
        name = f"_t_{self.tmp.name}"
        d2 = str(self.tmp / "d2.jsonl")
        d1 = str(self.tmp / "d1.jsonl")
        build({"dataset": "d2", "n": 30, "params": {"pool_tokens": 4500}, "out": d2}, "dev")
        build({"dataset": "d1", "n": 30, "params": {"digits": 4, "pool_tokens": 4500}, "out": d1}, "dev")
        mock = {"tag": "m", "backend": "mock", "model": "mock", "profile": "u_shape", "temperature": 0, "seed": 1, "max_out": 256, "mode": "cot", "workers": 1, "p_truncate": 0.0, "lexical_ok": 1.0}
        cfg = {
            "run_name": name, "split": "dev", "context": {}, "embedder": {"kind": "hashing"}, "models": [mock],
            "tasks": [
                {"name": "d2_main", "dataset": "d2", "data": d2, "task": "output", "n": 30, "conditions": ["C0", "C1", "C2", "C3", "C4a"], "lengths": [4000], "positions": [0, 0.5, 1]},
                {"name": "d1_sem4", "dataset": "d1", "data": d1, "task": "output", "n": 30, "conditions": ["C1"], "lengths": [4000], "positions": [0, 0.5, 1]},
                {"name": "d1_lex4", "dataset": "d1", "data": d1, "task": "retrieval", "n": 30, "conditions": ["C1"], "lengths": [4000], "positions": [0, 0.5, 1]},
            ],
        }
        cfg_path = self.tmp / "run.json"
        cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
        Runner(cfg).run(progress_every=1000)
        # chạy tiếp: không có truy vấn mới
        before = sum(1 for _ in util.iter_jsonl(f"logs/dev/{name}/m.jsonl"))
        Runner(cfg).run(progress_every=1000)
        after = sum(1 for _ in util.iter_jsonl(f"logs/dev/{name}/m.jsonl"))
        self.assertEqual(before, after)
        self.assertEqual(before, 30 * (1 + 3 + 1 + 1 + 1) + 30 * 3 + 30 * 3)

        vcfg = {"name": "t", "base_run_cfg": str(cfg_path), "model_tag": "m", "source": {"task_name": "d2_main", "cond": "C1", "L": 4000, "pos": 0.5},
                "verify_context": "C3", "methods": ["exec", "judge", "sc"], "max_retries": 2, "sc_k": 5, "sc_temperature": 0.7}
        Verifier(vcfg).run()

        hyp = json.loads(util.resolve("prereg/hypotheses.json").read_text(encoding="utf-8"))
        hyp["H1"]["L"] = 4000; hyp["H1"]["min_models"] = 1
        hyp["H2"]["L"] = 4000; hyp["H2"]["min_models"] = 1
        hp = self.tmp / "hyp.json"
        hp.write_text(json.dumps(hyp), encoding="utf-8")
        with self.assertRaises(RuntimeError):                       # dữ liệu mock bị từ chối nếu không cho phép rõ ràng
            generate_report(name, "dev", str(cfg_path), hyp_path=str(hp), resamples=300, with_plots=False)
        info = generate_report(name, "dev", str(cfg_path), hyp_path=str(hp), resamples=500, include_mock=True, with_plots=False)
        self.assertEqual(info["verdicts"]["H1"], "ủng hộ")          # u_shape: biên độ lớn, lexical ≈ 98%
        self.assertEqual(info["verdicts"]["H2"], "ủng hộ")          # C3 >> C1 giữa
        report = util.resolve(f"{info['out_dir']}/report.md").read_text(encoding="utf-8")
        self.assertIn("MOCK", report)

        # hiệu ứng cài sẵn: C1 giữa thấp hơn hai đầu; C3 và C0 cao
        import csv

        with open(util.resolve(f"{info['out_dir']}/cells.csv"), encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        acc = {(r["task"], r["cond"], r["pos"]): float(r["acc"]) for r in rows}
        self.assertLess(acc[("d2_main", "C1", "0.5")], acc[("d2_main", "C1", "0")])
        self.assertLess(acc[("d2_main", "C1", "0.5")], acc[("d2_main", "C3", "")])
        self.assertGreater(acc[("d2_main", "C3", "")], 0.7)
        self.assertEqual(acc[("d2_main", "C3", "")], acc[("d2_main", "C0", "")])   # C3 chọn đúng -> lời nhắc trùng C0
        self.assertLess(acc[("d2_main", "C4a", "")], 0.5)  # truy xuất một lần bỏ sót hàm phụ thuộc


if __name__ == "__main__":
    unittest.main()
