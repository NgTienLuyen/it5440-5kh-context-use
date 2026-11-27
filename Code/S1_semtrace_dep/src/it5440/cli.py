"""Giao diện dòng lệnh: `python run.py <lệnh> [tùy chọn]`.

Lệnh:
  selfcheck      kiểm tra môi trường (Python, sandbox, Ollama, matplotlib)
  fetch-crux     tải CRUXEval vào data/external/cruxeval.jsonl
  gen            dựng một tập dữ liệu từ một cấu hình dữ liệu
  gen-all        dựng mọi tập dữ liệu của một nhóm (smoke|pilot|main|replication|p1)
  plan           liệt kê lưới truy vấn, ước lượng token và kiểm tra cửa sổ ngữ cảnh (không gọi mô hình)
  run            chạy các truy vấn (chạy tiếp được)
  verify         RQ3: chạy kiểm chứng exec/judge/sc trên các dự đoán đã có
  analyze        bảng, hình, kiểm định, kết luận H1–H3, phân tích sai
  calibrate      đề xuất/áp dụng token_scale từ số token thật trong nhật ký
  replicate      so với số liệu cơ sở của [2] (II.11.1)
  freeze         đóng băng prereg + cấu hình + mã nguồn trước khi chạy tập kiểm tra
  power          bảng cỡ mẫu theo xấp xỉ chuẩn (kiểm tra số 385/167/160 của đề cương)
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
import urllib.request
from typing import Any, Dict, List, Optional

from . import freeze as fz
from .util import iter_jsonl, load_json, resolve, save_json


def _cmd_selfcheck(a: argparse.Namespace) -> int:
    from .sandbox import run_python

    print(f"Python {sys.version.split()[0]} ({sys.executable})")
    ok = sys.version_info >= (3, 9)
    print("  Python >= 3.9:", "OK" if ok else "THIẾU")
    r = run_python("def f(x):\n    return [x + 1]", "f(2)")
    print("  Sandbox:", "OK" if r["ok"] and r["value"] == "[3]" else f"LỖI {r}")
    try:
        import matplotlib  # noqa: F401

        print("  matplotlib: OK")
    except Exception:  # noqa: BLE001
        print("  matplotlib: chưa cài (tùy chọn, chỉ để vẽ hình): pip install matplotlib")
    if a.ollama:
        try:
            with urllib.request.urlopen(a.ollama.rstrip("/") + "/api/tags", timeout=5) as resp:
                tags = [m["name"] for m in json.loads(resp.read())["models"]]
            print(f"  Ollama {a.ollama}: OK, mô hình đã tải: {', '.join(tags) or '(chưa có)'}")
        except Exception as e:  # noqa: BLE001
            print(f"  Ollama {a.ollama}: KHÔNG kết nối được ({e})")
    for d in ("data", "logs", "results", "cache"):
        resolve(d).mkdir(parents=True, exist_ok=True)
    print("  Thư mục ghi được: OK")
    return 0 if ok and r["ok"] else 1


def _cmd_fetch_crux(a: argparse.Namespace) -> int:
    url = a.url
    dest = resolve("data/external/cruxeval.jsonl")
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"Tải {url} ...")
    with urllib.request.urlopen(url, timeout=120) as resp:
        data = resp.read()
    dest.write_bytes(data)
    n = sum(1 for ln in data.decode("utf-8").splitlines() if ln.strip())
    print(f"Đã lưu {dest} ({n} dòng). Nhóm tự kiểm tra giấy phép CRUXEval trước khi phân phối lại.")
    return 0


def _cmd_gen(a: argparse.Namespace) -> int:
    from .gen.build import build

    cfg = load_json(a.config)
    builds = cfg["builds"] if "builds" in cfg else [cfg]
    for b in builds:
        if a.name and b.get("name") != a.name:
            continue
        t = time.time()
        info = build(b, a.split, out=a.out, n=a.n)
        print(f"[{b.get('name', b['dataset'])}] {info['n']} mục -> {info['out']} (loại {info['dropped']} mục lỗi kiểm chéo) trong {time.time() - t:.1f}s")
    return 0


def _cmd_gen_all(a: argparse.Namespace) -> int:
    from .gen.build import build

    cfg_path = f"configs/data_{a.group}.json"
    cfg = load_json(cfg_path)
    for b in cfg["builds"]:
        if b["dataset"] == "d3" and not resolve("data/external/cruxeval.jsonl").exists():
            print(f"[{b['name']}] bỏ qua: thiếu data/external/cruxeval.jsonl (chạy: python run.py fetch-crux)")
            continue
        t = time.time()
        info = build(b, a.split)
        print(f"[{b['name']}] {info['n']} mục -> {info['out']} (loại {info['dropped']}) trong {time.time() - t:.1f}s")
    return 0


def _cmd_plan(a: argparse.Namespace) -> int:
    from .run.runner import Runner, estimate_budget, plan_queries

    cfg = load_json(a.run)
    queries, items_by_task = plan_queries(cfg)
    print(f"Run '{cfg['run_name']}' (split={cfg['split']}): {len(queries)} truy vấn")
    rows = estimate_budget(cfg, sample_items=a.sample)
    print(f"{'mô hình':<12}{'tác vụ':<14}{'đk':<5}{'L':>7}{'#truy vấn':>11}{'token vào TB':>14}{'tổng (triệu)':>14}")
    tot: Dict[str, float] = {}
    for r in rows:
        print(f"{r['model']:<12}{r['task']:<14}{r['cond']:<5}{r['L']:>7}{r['queries']:>11}{r['avg_prompt_tokens']:>14}{r['total_Mtokens']:>14.3f}")
        tot[r["model"]] = tot.get(r["model"], 0.0) + r["total_Mtokens"]
    for m, v in tot.items():
        print(f"Tổng {m}: {v:.2f} triệu token đầu vào (chưa tính token đầu ra; đề cương II.8.8 ước ≈53 triệu/mô hình ở P0)")
    probs = Runner(cfg).preflight(queries, items_by_task)
    for p in probs:
        print("LỖI: " + p)
    return 1 if probs else 0


def _cmd_run(a: argparse.Namespace) -> int:
    from .run.runner import Runner

    cfg = load_json(a.run)
    if cfg["split"] == "test" and not a.allow_unfrozen:
        probs = fz.check_frozen(a.run)
        if probs:
            print("Từ chối chạy tập kiểm tra vì prereg chưa đóng băng hợp lệ:")
            for p in probs:
                print("  - " + p)
            print("(Chỉ dùng --allow-unfrozen cho kiểm thử; kết quả khi đó KHÔNG được báo cáo như kết quả xác nhận.)")
            return 2
    Runner(cfg).run(only_models=a.model, limit=a.limit)
    return 0


def _cmd_verify(a: argparse.Namespace) -> int:
    from .verify.rq3 import Verifier

    vcfg = load_json(a.verify)
    base = load_json(vcfg["base_run_cfg"])
    if base["split"] == "test" and not a.allow_unfrozen:
        probs = fz.check_frozen(a.verify)
        if probs:
            print("Từ chối chạy kiểm chứng trên tập kiểm tra vì prereg chưa đóng băng hợp lệ:")
            for p in probs:
                print("  - " + p)
            return 2
    print(Verifier(vcfg).run())
    return 0


def _cmd_analyze(a: argparse.Namespace) -> int:
    from .analysis.report import generate_report

    cfg = load_json(a.run)
    info = generate_report(cfg["run_name"], cfg["split"], a.run, hyp_path=a.hyp, resamples=a.resamples,
                           include_mock=a.allow_mock, with_plots=not a.no_plots)
    print(f"Đã ghi {info['out_dir']}/report.md và các CSV; kết luận: {info['verdicts']}")
    return 0


def _cmd_calibrate(a: argparse.Namespace) -> int:
    cfg = load_json(a.run)
    changed = False
    for m in cfg["models"]:
        path = f"logs/{cfg['split']}/{cfg['run_name']}/{m['tag']}.jsonl"
        ratios = []
        for r in iter_jsonl(path):
            if r.get("prompt_tokens_real") and r.get("tokens_est_prompt") and not r.get("cache_hit"):
                ratios.append(r["prompt_tokens_real"] / r["tokens_est_prompt"])
        if len(ratios) < 5:
            print(f"[{m['tag']}] chưa đủ dữ liệu ({len(ratios)} truy vấn có token thật); chạy `run --limit 20` trước.")
            continue
        med = statistics.median(ratios)
        cur = m.get("token_scale", cfg.get("token_scale", 1.0))
        new = round(cur * med, 3)
        print(f"[{m['tag']}] token thật / ước lượng: trung vị {med:.3f}, khoảng [{min(ratios):.3f}, {max(ratios):.3f}] trên {len(ratios)} truy vấn -> token_scale đề xuất {new} (hiện {cur})")
        if a.apply:
            m["token_scale"] = new
            changed = True
    if a.apply and changed:
        save_json(a.run, cfg)
        print(f"Đã ghi token_scale vào {a.run}. Ngữ cảnh sẽ dựng lại với hệ số mới; xóa nhật ký cũ của lần thử (logs/{cfg['split']}/{cfg['run_name']}) trước khi chạy chính.")
    elif not a.apply:
        print("(Thêm --apply để ghi vào cấu hình.)")
    return 0


def _cmd_replicate(a: argparse.Namespace) -> int:
    """So độ chính xác không có hàm gây nhiễu với Bảng 1 của [2]. Dung sai lấy từ prereg (mặc định 10 điểm phần trăm)."""
    cfg = load_json(a.run)
    ref = load_json("data/reference/storek_table1.json")
    tol = load_json("prereg/hypotheses.json").get("replication_tolerance_pp", 10)
    from .analysis.metrics import cell_rows, load_run_records

    recs = load_run_records(cfg["run_name"], cfg["split"], include_mock=a.allow_mock)
    rows = cell_rows(recs)
    bad = 0
    for m in cfg["models"]:
        rm = m.get("reference_model")
        if not rm or rm not in ref:
            print(f"[{m['tag']}] không có reference_model hợp lệ, bỏ qua")
            continue
        for t in cfg["tasks"]:
            col = t.get("reference_column")
            if not col:
                continue
            cell = next((r for r in rows if r["model"] == m["tag"] and r["task"] == t["name"]), None)
            if not cell:
                print(f"[{m['tag']}/{t['name']}] chưa có dữ liệu")
                continue
            exp = ref[rm][col]
            got = 100 * cell["acc"]
            diff = got - exp
            ok = abs(diff) <= tol
            bad += 0 if ok else 1
            print(f"[{m['tag']}/{t['name']}] đo {got:.1f}% ({cell['wilson_lo']*100:.1f}–{cell['wilson_hi']*100:.1f}) vs [2] {exp:.2f}% ({rm}) -> lệch {diff:+.1f} điểm: {'ĐẠT' if ok else 'KHÔNG ĐẠT'} (dung sai ±{tol})")
    if bad:
        print("Có kết quả vượt dung sai: theo II.11.1, điều chỉnh lời nhắc/mô hình, hoặc ghi rõ sai lệch và không so sánh trực tiếp với [2].")
    return 1 if bad else 0


def _cmd_freeze(a: argparse.Namespace) -> int:
    rec = fz.freeze(a.files or None, a.note or "")
    print(f"Đã ghi prereg/FROZEN.json lúc {rec['frozen_at']} ({len(rec['files'])} tệp, băm mã nguồn {rec['src_sha256'][:12]}...).")
    print("Tiếp theo: git add -A && git commit -m 'prereg freeze' && git tag prereg-v1")
    return 0


def _cmd_power(a: argparse.Namespace) -> int:
    from .analysis.stats import sample_size_two_props

    print("Số mục mỗi nhóm (xấp xỉ chuẩn, hai nhóm độc lập, α=0,05 hai phía, hiệu lực 80%):")
    for p1, p2 in ((0.5, 0.6), (0.5, 0.65), (0.3, 0.45), (0.5, 0.7)):
        print(f"  {p1:.2f} so với {p2:.2f}: {sample_size_two_props(p1, p2)}")
    print("(Thiết kế ghép cặp thường cần ít mục hơn nhưng chưa được tính ở đây, theo đề cương II.8.6.)")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001
            pass
    p = argparse.ArgumentParser(prog="run.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("selfcheck"); s.add_argument("--ollama", default=""); s.set_defaults(fn=_cmd_selfcheck)
    s = sub.add_parser("fetch-crux"); s.add_argument("--url", default="https://raw.githubusercontent.com/facebookresearch/cruxeval/main/data/cruxeval.jsonl"); s.set_defaults(fn=_cmd_fetch_crux)
    s = sub.add_parser("gen"); s.add_argument("--config", required=True); s.add_argument("--split", default="dev", choices=["dev", "test"])
    s.add_argument("--name"); s.add_argument("--out"); s.add_argument("--n", type=int); s.set_defaults(fn=_cmd_gen)
    s = sub.add_parser("gen-all"); s.add_argument("--group", default="main", choices=["smoke", "pilot", "main", "replication", "p1"])
    s.add_argument("--split", default="dev", choices=["dev", "test"]); s.set_defaults(fn=_cmd_gen_all)
    s = sub.add_parser("plan"); s.add_argument("--run", required=True); s.add_argument("--sample", type=int, default=3); s.set_defaults(fn=_cmd_plan)
    s = sub.add_parser("run"); s.add_argument("--run", required=True); s.add_argument("--model", action="append")
    s.add_argument("--limit", type=int); s.add_argument("--allow-unfrozen", action="store_true"); s.set_defaults(fn=_cmd_run)
    s = sub.add_parser("verify"); s.add_argument("--verify", required=True); s.add_argument("--allow-unfrozen", action="store_true"); s.set_defaults(fn=_cmd_verify)
    s = sub.add_parser("analyze"); s.add_argument("--run", required=True); s.add_argument("--hyp", default="prereg/hypotheses.json")
    s.add_argument("--resamples", type=int); s.add_argument("--allow-mock", action="store_true"); s.add_argument("--no-plots", action="store_true"); s.set_defaults(fn=_cmd_analyze)
    s = sub.add_parser("calibrate"); s.add_argument("--run", required=True); s.add_argument("--apply", action="store_true"); s.set_defaults(fn=_cmd_calibrate)
    s = sub.add_parser("replicate"); s.add_argument("--run", default="configs/run_replication.json"); s.add_argument("--allow-mock", action="store_true"); s.set_defaults(fn=_cmd_replicate)
    s = sub.add_parser("freeze"); s.add_argument("--files", nargs="*"); s.add_argument("--note"); s.set_defaults(fn=_cmd_freeze)
    s = sub.add_parser("power"); s.set_defaults(fn=_cmd_power)

    args = p.parse_args(argv)
    return int(args.fn(args) or 0)


if __name__ == "__main__":
    sys.exit(main())
