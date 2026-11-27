"""Hình (matplotlib, tùy chọn). Nếu chưa cài matplotlib, bỏ qua và báo rõ."""
from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, List

from ..util import resolve


def make_plots(cell_rows: List[Dict[str, Any]], vrows: List[Dict[str, Any]], out_dir: str, watermark: str = "") -> List[str]:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:  # noqa: BLE001
        print("  (bỏ qua hình: chưa cài matplotlib; pip install matplotlib)")
        return []
    out = resolve(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    files: List[str] = []
    groups: Dict[tuple, List[Dict[str, Any]]] = defaultdict(list)
    for r in cell_rows:
        groups[(r["task"], r["L"])].append(r)
    for (task, L), rows in groups.items():
        models = sorted({r["model"] for r in rows})
        fig, axes = plt.subplots(1, len(models), figsize=(4.6 * len(models), 3.6), squeeze=False, sharey=True)
        for ax, model in zip(axes[0], models):
            mr = [r for r in rows if r["model"] == model]
            c1 = sorted([r for r in mr if r["cond"] == "C1" and r["pos"] is not None], key=lambda r: r["pos"])
            if c1:
                xs = [r["pos"] for r in c1]
                ys = [r["acc"] for r in c1]
                err = [[r["acc"] - r["wilson_lo"] for r in c1], [r["wilson_hi"] - r["acc"] for r in c1]]
                ax.errorbar(xs, ys, yerr=err, marker="o", capsize=3, label="C1 (dài thô)")
            for cond, style in (("C0", "--"), ("C2", ":"), ("C3", "-."), ("C4a", (0, (1, 3))), ("C4b", (0, (3, 1, 1, 1)))):
                rr = [r for r in mr if r["cond"] == cond]
                if rr:
                    ax.axhline(rr[0]["acc"], linestyle=style, color="gray" if cond in ("C0", "C2") else None, label=cond)
            ax.set_title(f"{model}", fontsize=10)
            ax.set_xlabel("vị trí tương đối của mã cần thiết")
            ax.set_ylim(0, 1.02)
            ax.grid(alpha=0.3)
        axes[0][0].set_ylabel("độ chính xác (khớp chính xác)")
        axes[0][-1].legend(fontsize=7, loc="best")
        fig.suptitle(f"{task}, L={L} token {watermark}", fontsize=10)
        fig.tight_layout()
        p = out / f"acc_{task}_L{L}.png"
        fig.savefig(p, dpi=150)
        plt.close(fig)
        files.append(str(p))
    if vrows:
        fig, ax = plt.subplots(figsize=(4.8, 3.6))
        for r in vrows:
            ax.scatter(r["tokens_mean"], r["acc_after"], s=40)
            ax.annotate(r["method"], (r["tokens_mean"], r["acc_after"]), textcoords="offset points", xytext=(4, 4), fontsize=8)
        ax.set_xlabel("token trung bình thêm cho mỗi mục")
        ax.set_ylabel("độ chính xác sau kiểm chứng")
        ax.set_title(f"RQ3: chi phí và hiệu quả {watermark}", fontsize=10)
        ax.grid(alpha=0.3)
        fig.tight_layout()
        p = out / "rq3_cost_vs_accuracy.png"
        fig.savefig(p, dpi=150)
        plt.close(fig)
        files.append(str(p))
    return files
