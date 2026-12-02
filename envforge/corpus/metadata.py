"""元数据推断：来源类型 → authority 先验；发布时间 → 时点可用性。"""
from __future__ import annotations

from typing import Dict

_SOURCE_PRIOR = {
    "gov": 0.95,
    "standard": 0.9,
    "docs": 0.85,
    "paper": 0.85,
    "blog": 0.55,
    "forum": 0.35,
    "spam": 0.15,
}


def authority_for(source: str, base: float = 0.5) -> float:
    key = (source or "").lower()
    for k, v in _SOURCE_PRIOR.items():
        if k in key:
            return v
    return base


def freshness_bucket(published: str, as_of: str) -> str:
    """粗粒度新鲜度分桶，供 SERP 排序与漂移检测使用。"""
    if not published or not as_of:
        return "unknown"
    py, pm, pd = (int(x) for x in published.split("-")[:3])
    ay, am, ad = (int(x) for x in as_of.split("-")[:3])
    days = (ay - py) * 365 + (am - pm) * 30 + (ad - pd)
    if days < 0:
        return "future"
    if days <= 30:
        return "fresh"
    if days <= 180:
        return "recent"
    if days <= 730:
        return "old"
    return "archive"


def summarize(chunks) -> Dict[str, object]:
    by_source: Dict[str, int] = {}
    by_bucket: Dict[str, int] = {}
    for c in chunks:
        by_source[c.source] = by_source.get(c.source, 0) + 1
    dates = sorted({c.published for c in chunks})
    return {
        "n_chunks": len(chunks),
        "n_docs": len({c.doc_id for c in chunks}),
        "by_source": by_source,
        "date_range": [dates[0], dates[-1]] if dates else [],
        "mean_authority": round(sum(c.authority for c in chunks) / max(1, len(chunks)), 4),
    }
