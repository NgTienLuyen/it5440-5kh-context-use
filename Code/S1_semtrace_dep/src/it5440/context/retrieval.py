"""Truy xuất nhúng cho C4a/C4b (đề cương Bảng các điều kiện ngữ cảnh).

Bộ nhúng:
  * "hashing"  : băm n-gram ký tự và định danh, không cần mô hình, chạy offline. CHỈ để kiểm thử
                 và làm đường cơ sở thô; KHÔNG phải mô hình nhúng mã thực. Kết quả C4 dùng bộ này
                 phải được ghi rõ trong báo cáo.
  * "ollama"   : POST {base_url}/api/embed (vd. nomic-embed-text, mxbai-embed-large, hoặc mô hình nhúng mã).
  * "openai"   : POST {base_url}/embeddings (tương thích OpenAI/vLLM).
Vector từ API được lưu đệm trong SQLite (cache/embeddings.sqlite) theo (mô hình, băm văn bản).
"""
from __future__ import annotations

import json
import math
import os
import re
import sqlite3
import urllib.error
import urllib.request
import zlib
from typing import Any, Dict, List, Sequence, Tuple, Union

from ..util import resolve, sha1
from .callgraph import Defn, parse_defs

Vec = Union[Dict[int, float], List[float]]


# ----------------------------------------------------------------------------
def dot(a: Vec, b: Vec) -> float:
    if isinstance(a, dict) and isinstance(b, dict):
        if len(a) > len(b):
            a, b = b, a
        return sum(v * b.get(k, 0.0) for k, v in a.items())
    return sum(x * y for x, y in zip(a, b))  # type: ignore[arg-type]


class HashingEmbedder:
    name = "hashing"

    def __init__(self, dim: int = 4096):
        self.dim = dim

    def _feats(self, text: str) -> Dict[int, float]:
        t = text.lower()
        counts: Dict[int, float] = {}
        for tok in re.findall(r"[a-z_][a-z0-9_]*|\d+", t):
            h = zlib.crc32(("w:" + tok).encode()) % self.dim
            counts[h] = counts.get(h, 0.0) + 1.0
            # định danh dạng fn_92be: tách theo gạch dưới để khớp từng phần
            for part in tok.split("_"):
                if part:
                    h2 = zlib.crc32(("p:" + part).encode()) % self.dim
                    counts[h2] = counts.get(h2, 0.0) + 1.0
        compact = re.sub(r"\s+", " ", t)
        for n in (3, 4):
            for i in range(len(compact) - n + 1):
                h = zlib.crc32(("g:" + compact[i:i + n]).encode()) % self.dim
                counts[h] = counts.get(h, 0.0) + 0.25
        vec = {k: math.sqrt(v) for k, v in counts.items()}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        return {k: v / norm for k, v in vec.items()}

    def embed(self, texts: Sequence[str]) -> List[Vec]:
        return [self._feats(t) for t in texts]


def _post_json(url: str, payload: Dict[str, Any], headers: Dict[str, str], timeout: float = 300.0) -> Dict[str, Any]:
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:300]
        raise RuntimeError(f"HTTP {e.code} từ {url}: {body}") from None


def _normalize(v: List[float]) -> List[float]:
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]


class _CachedAPIEmbedder:
    def __init__(self, model: str, batch: int = 32):
        self.model = model
        self.batch = batch
        path = resolve("cache/embeddings.sqlite")
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.execute("CREATE TABLE IF NOT EXISTS emb (model TEXT, h TEXT, vec TEXT, PRIMARY KEY (model, h))")

    def _remote(self, texts: List[str]) -> List[List[float]]:  # pragma: no cover - cần mạng
        raise NotImplementedError

    def embed(self, texts: Sequence[str]) -> List[Vec]:
        out: List[Any] = [None] * len(texts)
        missing: List[Tuple[int, str, str]] = []
        for i, t in enumerate(texts):
            h = sha1(t)
            row = self.db.execute("SELECT vec FROM emb WHERE model=? AND h=?", (self.model, h)).fetchone()
            if row:
                out[i] = json.loads(row[0])
            else:
                missing.append((i, h, t))
        for s in range(0, len(missing), self.batch):
            part = missing[s:s + self.batch]
            vecs = self._remote([t for _, _, t in part])
            for (i, h, _), v in zip(part, vecs):
                v = _normalize(v)
                out[i] = v
                self.db.execute("INSERT OR REPLACE INTO emb VALUES (?,?,?)", (self.model, h, json.dumps(v)))
            self.db.commit()
        return out


class OllamaEmbedder(_CachedAPIEmbedder):
    def __init__(self, model: str, base_url: str = "http://localhost:11434", **kw: Any):
        super().__init__(model)
        self.base_url = base_url.rstrip("/")
        self.name = f"ollama:{model}"

    def _remote(self, texts: List[str]) -> List[List[float]]:  # pragma: no cover - cần mạng
        res = _post_json(f"{self.base_url}/api/embed", {"model": self.model, "input": texts}, {})
        return res["embeddings"]


class OpenAIEmbedder(_CachedAPIEmbedder):
    def __init__(self, model: str, base_url: str, api_key_env: str = "OPENAI_API_KEY", **kw: Any):
        super().__init__(model)
        self.base_url = base_url.rstrip("/")
        self.api_key_env = api_key_env
        self.name = f"openai:{model}"

    def _remote(self, texts: List[str]) -> List[List[float]]:  # pragma: no cover - cần mạng
        key = os.environ.get(self.api_key_env, "")
        headers = {"Authorization": f"Bearer {key}"} if key else {}
        res = _post_json(f"{self.base_url}/embeddings", {"model": self.model, "input": texts}, headers)
        return [d["embedding"] for d in sorted(res["data"], key=lambda d: d["index"])]


def make_embedder(cfg: Dict[str, Any]):
    kind = cfg.get("kind", "hashing")
    if kind == "hashing":
        return HashingEmbedder(dim=cfg.get("dim", 4096))
    if kind == "ollama":
        return OllamaEmbedder(**{k: v for k, v in cfg.items() if k != "kind"})
    if kind == "openai":
        return OpenAIEmbedder(**{k: v for k, v in cfg.items() if k != "kind"})
    raise ValueError(f"Bộ nhúng không hợp lệ: {kind}")


# ----------------------------------------------------------------------------
_MEMO: Dict[Tuple[str, str], Vec] = {}


def _embed_cached(embedder, texts: Sequence[str]) -> List[Vec]:
    key_name = getattr(embedder, "name", "emb")
    out: List[Any] = [None] * len(texts)
    todo: List[Tuple[int, str]] = []
    for i, t in enumerate(texts):
        k = (key_name, sha1(t))
        if k in _MEMO:
            out[i] = _MEMO[k]
        else:
            todo.append((i, t))
    if todo:
        vecs = embedder.embed([t for _, t in todo])
        for (i, t), v in zip(todo, vecs):
            _MEMO[(key_name, sha1(t))] = v
            out[i] = v
    return out


def retrieve(
    context_text: str,
    query: str,
    target: str,
    embedder,
    k_r: int = 5,
    iterative: bool = False,
    rounds: int = 3,
    order: str = "doc",
) -> Tuple[List[str], Dict[str, Any]]:
    """C4a (iterative=False) và C4b (iterative=True).

    Chia `context_text` thành khối theo hàm, nhúng, lấy k_r khối gần `query` nhất.
    C4b: sau mỗi lượt, tra cứu các tên hàm xuất hiện trong khối vừa lấy và lấy thêm (tối đa `rounds` lượt).
    Trả về (danh sách tên hàm đã chọn, thông tin phụ). `target` chỉ dùng để ghi nhận có lấy được hàm đích không.
    """
    defs: Dict[str, Defn] = parse_defs(context_text)
    names = list(defs.keys())
    chunk_vecs = _embed_cached(embedder, [defs[n].src for n in names])
    qv = _embed_cached(embedder, [query])[0]
    sims = [(dot(qv, v), i) for i, v in enumerate(chunk_vecs)]
    sims.sort(key=lambda t: (-t[0], t[1]))
    chosen = [names[i] for _, i in sims[:k_r]]
    info: Dict[str, Any] = {"retrieved_first": list(chosen), "rounds_used": 1, "target_retrieved": target in chosen}
    if iterative:
        frontier = list(chosen)
        for r in range(rounds - 1):
            new: List[str] = []
            for n in frontier:
                for ref in defs[n].name_refs:
                    if ref in defs and ref not in chosen and ref not in new:
                        new.append(ref)
            if not new:
                break
            chosen.extend(new)
            frontier = new
            info["rounds_used"] = r + 2
    if order == "doc":
        pos = {n: i for i, n in enumerate(names)}
        chosen.sort(key=lambda n: pos[n])
    return chosen, info
