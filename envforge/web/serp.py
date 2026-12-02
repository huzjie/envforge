"""SERP 构造：检索结果 → 搜索结果页。

三件事必须做对：
1. **摘要要能揭示答案**：snippet 以命中句为中心截取，否则模型得靠猜 URL 决定点不点。
2. **干扰项要近但不中**：从「与 query 有 token 重叠、但不是 gold」的 chunk 里取，
   真实搜索里的失败正是这种「看着像」。随机干扰项毫无训练价值。
3. **位置要有抖动**：真实 SERP 里 gold 不一定在第 1 位，固定顺序会让策略学到
   「永远点第一条」这种捷径。
"""
from __future__ import annotations

from typing import List, Optional, Sequence

from ..index.inverted import BM25Index
from ..types import SearchResult
from ..utils.rng import seeded
from .clock import SimClock


def build_serp(index: BM25Index, query: str, clock: Optional[SimClock] = None,
               top_k: int = 10, snippet_width: int = 240, distractors: int = 3,
               seed: int = 7, jitter: bool = True) -> List[SearchResult]:
    from ..index.snippet import make_snippet

    as_of = clock.as_of if clock else None
    hits = index.search(query, top_k=top_k + distractors, as_of=as_of)
    if not hits:
        return []

    primary = hits[:top_k]
    extra = hits[top_k:top_k + distractors]
    ordered = list(primary)
    if extra:
        rng = seeded(f"{seed}:{query}:{as_of}")
        for d in extra:
            pos = rng.randrange(len(ordered) + 1)
            ordered.insert(pos, d)

    out: List[SearchResult] = []
    for i, sc in enumerate(ordered, 1):
        c = sc.chunk
        title = c.title if not c.section else f"{c.title} · {c.section}"
        out.append(SearchResult(
            position=i,
            url=c.url,
            title=title,
            snippet=make_snippet(c.text, query, snippet_width),
            published=c.published,
            score=sc.score,
            chunk_id=c.chunk_id,
            source=c.source,
        ))
    return out


def rerank_by_authority(results: Sequence[SearchResult], index: BM25Index,
                        weight: float = 0.15) -> List[SearchResult]:
    """authority 加权重排（模拟搜索引擎的站点权重，不改变 position 语义以外的东西）。"""
    if not results:
        return []
    scored = []
    for r in results:
        c = index.get(r.chunk_id)
        auth = c.authority if c else 0.5
        scored.append((r.score * (1 + weight * (auth - 0.5)), r))
    scored.sort(key=lambda x: -x[0])
    out = []
    for i, (s, r) in enumerate(scored, 1):
        out.append(SearchResult(position=i, url=r.url, title=r.title, snippet=r.snippet,
                                published=r.published, score=round(s, 6),
                                chunk_id=r.chunk_id, source=r.source))
    return out
