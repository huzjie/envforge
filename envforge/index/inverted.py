"""BM25 倒排索引（Okapi BM25，k1=1.2 b=0.75）。

三个实现细节值得注意：
  1. 时点过滤发生在「打分之前」——先把 published > as_of 的 chunk 从候选集里剔掉，
     否则历史知识会从未来文档泄漏进训练环境（这是离线环境最容易踩的坑）。
  2. df 与 N 都按「当次可见集合」重算，而不是按全量语料，避免旧文档把 idf 压低。
  3. 排序 key 用 (-score, authority, chunk_id)，保证同分时结果确定，评测可复现。
"""
from __future__ import annotations

import math
from collections import Counter, defaultdict
from typing import Dict, Iterable, List, Optional, Sequence, Set

from ..errors import IndexError_
from ..types import Chunk, ScoredChunk
from .tokenizer import tokenize, tokenize_query


class BM25Index:
    def __init__(self, k1: float = 1.2, b: float = 0.75) -> None:
        self.k1 = float(k1)
        self.b = float(b)
        self._chunks: Dict[str, Chunk] = {}
        self._postings: Dict[str, Dict[str, int]] = defaultdict(dict)
        self._tf: Dict[str, Counter] = {}
        self._len: Dict[str, int] = {}
        self._built = False
        self.avgdl = 0.0

    # ------------------------------------------------------------------ #
    def add(self, chunk: Chunk) -> None:
        if chunk.chunk_id in self._chunks:
            return
        toks = tokenize(chunk.text)
        if not toks:
            return
        self._chunks[chunk.chunk_id] = chunk
        cnt = Counter(toks)
        self._tf[chunk.chunk_id] = cnt
        self._len[chunk.chunk_id] = len(toks)
        for term, f in cnt.items():
            self._postings[term][chunk.chunk_id] = f
        self._built = False

    def add_many(self, chunks: Iterable[Chunk]) -> "BM25Index":
        for c in chunks:
            self.add(c)
        self.build()
        return self

    def build(self) -> None:
        n = len(self._chunks)
        self.avgdl = (sum(self._len.values()) / n) if n else 0.0
        self._built = True

    # ------------------------------------------------------------------ #
    @property
    def size(self) -> int:
        return len(self._chunks)

    @property
    def vocab_size(self) -> int:
        return len(self._postings)

    def chunks(self) -> List[Chunk]:
        return list(self._chunks.values())

    def get(self, chunk_id: str) -> Optional[Chunk]:
        return self._chunks.get(chunk_id)

    def by_url(self, url: str) -> List[Chunk]:
        return sorted(
            [c for c in self._chunks.values() if c.url == url],
            key=lambda c: c.position,
        )

    def docs_count(self, as_of: Optional[str] = None) -> int:
        if as_of is None:
            return len(self._chunks)
        return sum(1 for c in self._chunks.values() if c.published <= as_of)

    # ------------------------------------------------------------------ #
    def _visible(self, as_of: Optional[str]) -> Dict[str, Chunk]:
        if as_of is None:
            return self._chunks
        return {cid: c for cid, c in self._chunks.items() if c.published <= as_of}

    def idf(self, term: str, n_docs: int, visible_df: Optional[int] = None) -> float:
        df = visible_df if visible_df is not None else len(self._postings.get(term, {}))
        if n_docs <= 0:
            return 0.0
        return math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))

    def search(self, query: str, top_k: int = 10, as_of: Optional[str] = None,
               min_score: float = 0.0) -> List[ScoredChunk]:
        if not query or not query.strip():
            return []
        if not self._built:
            self.build()
        terms = tokenize_query(query)
        if not terms:
            return []

        vis = self._visible(as_of) if as_of else self._chunks
        if not vis:
            return []
        n_docs = len(vis)
        dl = {cid: self._len[cid] for cid in vis if cid in self._len}
        avgdl = (sum(dl.values()) / len(dl)) if dl else 1.0

        scores: Dict[str, float] = defaultdict(float)
        for term in terms:
            posting = self._postings.get(term)
            if not posting:
                continue
            hits = {cid: f for cid, f in posting.items() if cid in vis}
            if not hits:
                continue
            idf = self.idf(term, n_docs, len(hits))
            for cid, tf in hits.items():
                d = dl.get(cid, 1) or 1
                denom = tf + self.k1 * (1 - self.b + self.b * d / avgdl)
                scores[cid] += idf * (tf * (self.k1 + 1)) / denom

        ranked = sorted(
            ((cid, s) for cid, s in scores.items() if s > min_score),
            key=lambda kv: (-kv[1], -vis[kv[0]].authority, kv[0]),
        )[: max(1, top_k)]
        return [ScoredChunk(chunk=vis[cid], score=round(s, 6)) for cid, s in ranked]

    # ------------------------------------------------------------------ #
    def explain(self, query: str, chunk_id: str, as_of: Optional[str] = None) -> Dict[str, float]:
        """把一个 chunk 的分数拆到每个 query term 上，调检索时非常有用。"""
        c = self._chunks.get(chunk_id)
        if c is None:
            return {}
        n_docs = self.docs_count(as_of)
        vis = self._visible(as_of)
        if chunk_id not in vis:
            return {}
        avgdl = (sum(self._len[cid] for cid in vis) / max(1, len(vis)))
        out: Dict[str, float] = {}
        for term in tokenize_query(query):
            posting = self._postings.get(term, {})
            hits = {cid for cid in posting if cid in vis}
            tf = posting.get(chunk_id, 0)
            if tf == 0:
                continue
            idf = self.idf(term, n_docs, len(hits))
            d = self._len.get(chunk_id, 1) or 1
            denom = tf + self.k1 * (1 - self.b + self.b * d / avgdl)
            out[term] = round(idf * (tf * (self.k1 + 1)) / denom, 6)
        return out

    def stats(self) -> Dict[str, object]:
        if not self._built:
            self.build()
        return {
            "chunks": self.size,
            "vocab": self.vocab_size,
            "avgdl": round(self.avgdl, 2),
            "k1": self.k1,
            "b": self.b,
            "postings": sum(len(v) for v in self._postings.values()),
        }
