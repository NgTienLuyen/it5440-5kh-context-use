"""Bộ dựng ngữ cảnh C0–C4b (đề cương Bảng 12, II.8.4).

C0  Tối thiểu theo đáp án: chỉ hàm cần thiết lấy từ metadata của bộ sinh (cận trên, không phân tích).
C1  Dài thô: hàm gây nhiễu + hàm cần thiết ở vị trí tương đối p (rải rác hoặc liền khối).
C2  Sắp xếp lại: cùng nội dung và độ dài như C1, hàm cần thiết gom liền ở cuối, callee trước caller.
C3  Bao đóng đồ thị gọi hàm: phân tích cú pháp CHÍNH ngữ cảnh C1, không dùng metadata (mode "calls").
C3r Như C3 nhưng cạnh theo mọi tham chiếu tên (mode "refs"): biến thể P1 cho lời gọi gián tiếp.
C4a Truy xuất nhúng một lần trên các khối hàm của C1.
C4b Truy xuất nhúng lặp (P1).

Độ dài L là ngân sách token của phần mã (không gồm câu hỏi). Kho hàm gây nhiễu của mỗi mục là một
dãy cố định; ngữ cảnh ngắn hơn là tiền tố của ngữ cảnh dài hơn (ghép cặp giữa các độ dài và vị trí).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence

from ..util import rng_for
from . import callgraph
from .retrieval import retrieve

P_INDEPENDENT = {"C0", "C2", "C3", "C3r", "C4a", "C4b"}  # không phụ thuộc vị trí p của mã cần thiết
ALL_CONDITIONS = ["C0", "C1", "C2", "C3", "C3r", "C4a", "C4b"]


@dataclass
class ContextCfg:
    layout: str = "scattered"      # "scattered" | "contiguous" (chỉ áp dụng cho C1)
    scatter_spread: float = 0.05   # độ lệch vị trí tương đối giữa các hàm cần thiết khi rải rác
    k_r: int = 5                   # số khối lấy ở C4
    c4_rounds: int = 3
    c4_order: str = "doc"
    p_for_independent: float = 0.5  # vị trí dùng để dựng C1 làm đầu vào cho C3/C4 (kết quả không phụ thuộc p)

    @staticmethod
    def from_dict(d: Dict[str, Any]) -> "ContextCfg":
        c = ContextCfg()
        for k, v in d.items():
            if hasattr(c, k):
                setattr(c, k, v)
        return c


@dataclass
class Context:
    text: str
    blocks: List[Dict[str, str]]          # [{"name","src"}] theo thứ tự xuất hiện
    tokens_est: int
    cov: Optional[float] = None           # |K ∩ N(f)| / |N(f)| ; None nếu N(f) rỗng
    purity: Optional[float] = None        # tỷ lệ hàm trong K thuộc N(f) ∪ {f}
    meta: Dict[str, Any] = field(default_factory=dict)


def _join(blocks: Sequence[Dict[str, str]]) -> str:
    return "\n\n".join(b["src"] for b in blocks)


def _necessary_blocks(item: Dict[str, Any]) -> List[Dict[str, str]]:
    return [{"name": n["name"], "src": n["src"], "kind": n.get("kind", "")} for n in item["necessary"]]


def _select_pool(item: Dict[str, Any], budget: int, counter: Callable[[str], int]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    used = 0
    for d in item["pool"]:
        t = counter(d["src"]) + 2
        if used + t > budget:
            break
        out.append(d)
        used += t
    if len(out) == len(item["pool"]) and budget > 0 and used < 0.9 * budget:
        raise ValueError(
            f"Kho hàm gây nhiễu của {item['item_id']} chỉ đủ ≈{used} token, thiếu so với ngân sách {budget} token. "
            f"Sinh lại dữ liệu với `pool_tokens` lớn hơn (hoặc kiểm tra token_scale)."
        )
    return out


def _c1_blocks(item: Dict[str, Any], L: int, pos: float, cfg: ContextCfg, counter: Callable[[str], int]) -> List[Dict[str, str]]:
    nec = _necessary_blocks(item)
    nec_tokens = sum(counter(b["src"]) + 2 for b in nec)
    pool = _select_pool(item, max(0, L - nec_tokens), counter)
    tp = [counter(d["src"]) + 2 for d in pool]
    total = float(sum(tp))
    cum = []
    run = 0.0
    for t in tp:
        cum.append(run)
        run += t

    def index_for(p: float) -> int:
        target = p * total
        for j, c in enumerate(cum):
            if c >= target:
                return j
        return len(pool)

    rng = rng_for("layout", item["item_id"], L, pos)
    if cfg.layout == "contiguous":
        placements = [(index_for(pos), pos, i) for i in range(len(nec))]
    elif cfg.layout == "scattered":
        placements = []
        for i in range(len(nec)):
            p_i = min(1.0, max(0.0, pos + rng.uniform(-cfg.scatter_spread, cfg.scatter_spread)))
            placements.append((index_for(p_i), p_i, i))
    else:
        raise ValueError(f"layout không hợp lệ: {cfg.layout}")
    # nhiều hàm có thể rơi cùng một chỉ số: giữ thứ tự theo vị trí p_i (liền khối: thứ tự callee-first)
    by_idx: Dict[int, List[Any]] = {}
    for j, p_i, i in placements:
        by_idx.setdefault(j, []).append((p_i if cfg.layout == "scattered" else i, i))
    blocks: List[Dict[str, str]] = []
    for j in range(len(pool) + 1):
        for _, i in sorted(by_idx.get(j, [])):
            blocks.append(nec[i])
        if j < len(pool):
            blocks.append({"name": pool[j]["name"], "src": pool[j]["src"], "kind": pool[j].get("kind", "")})
    return blocks


def _c2_blocks(item: Dict[str, Any], L: int, counter: Callable[[str], int]) -> List[Dict[str, str]]:
    nec = _necessary_blocks(item)
    nec_tokens = sum(counter(b["src"]) + 2 for b in nec)
    pool = _select_pool(item, max(0, L - nec_tokens), counter)
    return [{"name": d["name"], "src": d["src"], "kind": d.get("kind", "")} for d in pool] + nec


def _score(item: Dict[str, Any], blocks: Sequence[Dict[str, str]]) -> Dict[str, Optional[float]]:
    """Độ phủ và độ tinh khiết theo tên hàm (bảng điều phối không tính là hàm)."""
    deps = {n["name"] for n in item["necessary"] if n.get("kind") == "dep"}
    target = item["target"]
    funcs = [b["name"] for b in blocks if b.get("kind", "") not in ("table", "var")]
    func_set = set(funcs)
    cov = (len(func_set & deps) / len(deps)) if deps else None
    purity = (len([n for n in funcs if n in deps or n == target]) / len(funcs)) if funcs else None
    return {"cov": cov, "purity": purity}


def build_context(
    item: Dict[str, Any],
    cond: str,
    L: int,
    pos: Optional[float],
    cfg: ContextCfg,
    counter: Callable[[str], int],
    embedder=None,
) -> Context:
    if cond not in ALL_CONDITIONS:
        raise ValueError(f"Điều kiện không hợp lệ: {cond}")
    p = cfg.p_for_independent if (pos is None or cond in P_INDEPENDENT) else pos
    meta: Dict[str, Any] = {"cond": cond, "L": L, "pos": None if cond in P_INDEPENDENT else p}
    if cond == "C0":
        # Cùng thứ tự duyệt hậu thứ tự như C3: khi C3 chọn đúng tập hàm, lời nhắc C3 và C0 trùng từng byte,
        # nên K4 chỉ đo sai khác do CHỌN HÀM, không lẫn sai khác do thứ tự trình bày.
        nec = _necessary_blocks(item)
        defs0 = callgraph.parse_defs(_join(nec))
        order0 = callgraph.closure(defs0, item["target"], "refs")
        kinds = {b["name"]: b["kind"] for b in nec}
        blocks = [{"name": n, "src": defs0[n].src, "kind": kinds.get(n, defs0[n].kind)} for n in order0]
        if len(blocks) != len(nec):  # không xảy ra với dữ liệu của bộ sinh; dự phòng
            blocks = nec
    elif cond == "C1":
        blocks = _c1_blocks(item, L, p, cfg, counter)
    elif cond == "C2":
        blocks = _c2_blocks(item, L, counter)
    elif cond in ("C3", "C3r"):
        long_text = _join(_c1_blocks(item, L, p, cfg, counter))
        defs = callgraph.parse_defs(long_text)
        order = callgraph.closure(defs, item["target"], "calls" if cond == "C3" else "refs")
        blocks = [{"name": n, "src": defs[n].src, "kind": defs[n].kind} for n in order]
        meta["closure_size"] = len(order)
    else:  # C4a, C4b
        if embedder is None:
            raise ValueError("C4 cần bộ nhúng (embedder)")
        long_blocks = _c1_blocks(item, L, p, cfg, counter)
        long_text = _join(long_blocks)
        query = f"What does {item['target']}({item['call_args']}) return?"
        names, info = retrieve(
            long_text, query, item["target"], embedder, k_r=cfg.k_r,
            iterative=(cond == "C4b"), rounds=cfg.c4_rounds, order=cfg.c4_order,
        )
        defs = callgraph.parse_defs(long_text)
        blocks = [{"name": n, "src": defs[n].src, "kind": defs[n].kind} for n in names]
        meta.update(info)
    text = _join(blocks)
    sc = _score(item, blocks)
    return Context(text=text, blocks=list(blocks), tokens_est=counter(text), cov=sc["cov"], purity=sc["purity"], meta=meta)
