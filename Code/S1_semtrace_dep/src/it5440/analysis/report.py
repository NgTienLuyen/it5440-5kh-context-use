"""Tạo bảng, hình và báo cáo Markdown từ nhật ký (đề cương II.9.1 bước 6 và II.10)."""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from typing import Any, Dict, List, Optional

from ..run.runner import load_items
from ..util import iter_jsonl, load_json, project_root, resolve, save_json
from . import errors as errmod
from . import hypotheses as hy
from . import metrics as mt
from .plots import make_plots


def write_csv(path: str, rows: List[Dict[str, Any]]) -> None:
    p = resolve(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    cols: List[str] = []
    for r in rows:
        for k in r:
            if k not in cols:
                cols.append(k)
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if v is None else v) for k, v in r.items()})


def _fmt(v: Any, nd: int = 3) -> str:
    if v is None:
        return "–"
    if isinstance(v, float):
        return f"{v:.{nd}f}"
    return str(v)


def md_table(rows: List[Dict[str, Any]], cols: List[str], nd: int = 3) -> str:
    if not rows:
        return "_(không có dữ liệu)_\n"
    head = "| " + " | ".join(cols) + " |\n|" + "|".join("---" for _ in cols) + "|\n"
    body = "".join("| " + " | ".join(_fmt(r.get(c), nd) for c in cols) + " |\n" for r in rows)
    return head + body


def generate_report(run_name: str, split: str, run_cfg_path: str, hyp_path: str = "prereg/hypotheses.json",
                    resamples: Optional[int] = None, include_mock: bool = False, with_plots: bool = True) -> Dict[str, Any]:
    run_cfg = load_json(run_cfg_path)
    hyp = load_json(hyp_path)
    seeds = load_json("configs/seeds.json")
    res = resamples or hyp.get("bootstrap_resamples", 10000)
    level = hyp.get("ci_level", 0.95)
    recs = mt.load_run_records(run_name, split, include_mock=include_mock)
    is_mock = any(r.get("is_mock") for r in recs)
    wm = "[MOCK – không phải kết quả thật]" if is_mock else ""
    out_dir = f"results/{split}/{run_name}"

    cells = mt.build_cells(recs)
    crow = mt.cell_rows(recs, level)
    write_csv(f"{out_dir}/cells.csv", crow)
    prow = mt.position_metrics(cells, res, seeds["bootstrap"], level)
    write_csv(f"{out_dir}/position_metrics.csv", prow)
    models = sorted({r["model_tag"] for r in recs})
    Ls = sorted({r["L"] for r in recs if r["task_name"] == hyp["contrast_task"]})
    krow = mt.contrast_rows(cells, hyp, models, Ls, res, seeds["bootstrap"], level)
    write_csv(f"{out_dir}/contrasts.csv", krow)

    # phân rã RQ2 (mô tả, không ngưỡng): phần cải thiện của C3 so với C1(giữa) do sắp xếp lại (đề cương, Bảng RQ)
    drows: List[Dict[str, Any]] = []
    for m in models:
        for L in Ls:
            c1 = mt._bits(cells, m, hyp["contrast_task"], L, {"cond": "C1", "pos": 0.5})
            c2 = mt._bits(cells, m, hyp["contrast_task"], L, {"cond": "C2", "pos": None})
            c3 = mt._bits(cells, m, hyp["contrast_task"], L, {"cond": "C3", "pos": None})
            if not (c1 and c2 and c3):
                continue
            a1, a2, a3 = (sum(x.values()) / len(x) for x in (c1, c2, c3))
            total = a3 - a1
            drows.append({"model": m, "L": L, "acc_C1_mid": a1, "acc_C2": a2, "acc_C3": a3,
                          "gain_C3_minus_C1": total, "gain_C2_minus_C1": a2 - a1,
                          "share_by_reorder": ((a2 - a1) / total) if total >= 0.05 else None,
                          "note": "" if total >= 0.05 else "mẫu số < 5 điểm phần trăm: tỷ lệ không ổn định, không báo cáo"})
    if drows:
        write_csv(f"{out_dir}/rq2_decomposition.csv", drows)

    verdicts: Dict[str, Any] = {}
    task_names = {r["task_name"] for r in recs}
    if hyp["H1"]["task_name"] in task_names and hyp["H1"]["lexical_task_name"] in task_names:
        verdicts["H1"] = hy.verdict_h1(hyp, prow, cells)
    else:
        verdicts["H1"] = {"verdict": "không đánh giá được", "reason": "thiếu tác vụ SemTrace hoặc truy xuất hàm trong lần chạy này"}
    if hyp["H2"]["task_name"] in task_names:
        verdicts["H2"] = hy.verdict_h2(hyp, cells, models, res, seeds["bootstrap"], level)
    else:
        verdicts["H2"] = {"verdict": "không đánh giá được", "reason": "thiếu tác vụ D2 trong lần chạy này"}

    vrows: List[Dict[str, Any]] = []
    vdir = resolve(f"logs/{split}/{run_name}")
    vrecs: List[Dict[str, Any]] = []
    for p in sorted(vdir.glob("verify__*.jsonl")):
        vrecs.extend(iter_jsonl(p))
    if vrecs:
        vrows = hy.verification_rows(vrecs, level)
        write_csv(f"{out_dir}/verification.csv", vrows)
        verdicts["H3"] = hy.verdict_h3(hyp, vrows)
    else:
        verdicts["H3"] = {"verdict": "không đánh giá được", "reason": "chưa chạy kiểm chứng (python run.py verify)"}

    # phân tích sai trên D2
    err_rows: List[Dict[str, Any]] = []
    for t in run_cfg["tasks"]:
        if t["dataset"] == "d2" and t.get("task", "output") == "output":
            items = {it["item_id"]: it for it in load_items(t)}
            err_rows.extend(errmod.error_table([r for r in recs if r["task_name"] == t["name"]], items))
    if err_rows:
        write_csv(f"{out_dir}/errors.csv", err_rows)
        write_csv(f"{out_dir}/errors_summary.csv", errmod.summarize_errors(err_rows))

    figs = make_plots(crow, vrows, f"{out_dir}/figs", wm) if with_plots else []
    save_json(f"{out_dir}/verdicts.json", verdicts)

    # ---- báo cáo Markdown ----
    md: List[str] = []
    md.append(f"# Báo cáo kết quả: {run_name} ({split}) {wm}\n")
    if is_mock:
        md.append("> **Cảnh báo:** dữ liệu do MÔ HÌNH GIẢ LẬP sinh ra để kiểm thử đường ống. Các con số dưới đây không có ý nghĩa khoa học.\n")
    frozen = resolve("prereg/FROZEN.json").exists()
    md.append(f"- Trạng thái đóng băng prereg: **{'đã đóng băng' if frozen else 'CHƯA đóng băng'}**; ngưỡng trong `prereg/hypotheses.json` là đề xuất ({hyp.get('status', '')}).\n")
    md.append(f"- Số truy vấn: {len(recs)}; mô hình: {', '.join(models)}; bootstrap {res} lần, độ tin cậy {int(level * 100)}%.\n")
    md.append(f"- Phiên bản mã: {recs[0].get('git')}; băm cấu hình: `{recs[0].get('cfg_hash')}`.\n")
    md.append("\n## Độ chính xác theo ô\n")
    md.append(md_table(crow, ["model", "task", "cond", "L", "pos", "n", "acc", "wilson_lo", "wilson_hi", "truncated_rate", "parse_fail_rate", "cov_mean", "tokens_real_prompt_mean"]))
    md.append("\n## Biên độ vị trí A, mức giảm ở giữa D\n")
    md.append(md_table(prow, ["model", "task", "cond", "L", "n_items", "acc_by_pos", "A", "A_lo", "A_hi", "D", "D_lo", "D_hi"]))
    md.append("\n## Đối chiếu K1–K5 (hiệu = acc(a) − acc(b); p Holm trong họ mô hình × L)\n")
    md.append(md_table(krow, ["model", "L", "id", "meaning", "acc_a", "acc_b", "diff", "diff_lo", "diff_hi", "better", "worse", "p", "p_holm", "test"]))
    if drows:
        md.append("\n## RQ2: phân rã (mô tả; share_by_reorder = (C2-C1)/(C3-C1) tại vị trí giữa)\n")
        md.append(md_table(drows, ["model", "L", "acc_C1_mid", "acc_C2", "acc_C3", "gain_C3_minus_C1", "gain_C2_minus_C1", "share_by_reorder", "note"]))
    md.append("\n## Giả thuyết\n")
    for k in ("H1", "H2", "H3"):
        v = verdicts[k]
        md.append(f"- **{k}**: {v['verdict']} – {v.get('reason', v.get('note', ''))}\n")
    if vrows:
        md.append("\n## RQ3: kiểm chứng\n")
        md.append(md_table(vrows, ["method", "n", "acc_before", "acc_after", "gain_pp", "false_accept_rate", "false_accept_lo", "false_accept_hi", "false_reject_rate", "tokens_mean", "calls_mean"]))
    if err_rows:
        md.append("\n## Phân tích sai (chương trình phản thực, D2)\n")
        md.append(md_table(errmod.summarize_errors(err_rows), ["model", "cond", "L", "pos", "n_wrong", "skip_call", "drop_line", "flip_sign", "branch_swap", "ambiguous", "no_match", "truncated", "unparsed"]))
    md.append("\n## Lưu ý khi diễn giải\n")
    md.append("- Các ngưỡng 15/10/5 điểm phần trăm là đề xuất, không có cơ sở từ tài liệu; chỉ có ý nghĩa nếu chốt trước khi chạy tập kiểm tra.\n")
    md.append("- Ô có `truncated_rate` hoặc `parse_fail_rate` cao: câu trả lời bị cắt/không phân tích được được tính là sai; xem mục Phân tích sai.\n")
    md.append("- Tập tổng hợp: C3 (đồ thị gọi hàm tĩnh) gần như đúng tuyệt đối trên mã sinh tự động; kết quả C3 là mức trần, không khái quát sang mã thực (rủi ro R4).\n")
    md.append("- Họ đối chiếu có 6 phép kiểm (K5 tách thành K5a, K5b), bảo thủ hơn mức 5 trong đề cương; cần nhóm xác nhận.\n")
    with open(resolve(f"{out_dir}/report.md"), "w", encoding="utf-8") as f:
        f.write("".join(md))
    return {"out_dir": out_dir, "verdicts": {k: v["verdict"] for k, v in verdicts.items()}, "figures": figs}
