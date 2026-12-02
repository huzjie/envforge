"""问题校验：答案泄漏、检索可达、rubric 自洽。

这三项是「自动生成训练集」的质量闸门。缺任何一项，都会造出
「问题里已经写着答案」或「答案根本搜不到」的脏样本。
"""
from __future__ import annotations

from typing import Dict, List, Sequence

from ..index.inverted import BM25Index
from ..types import ResearchQuestion
from .rubric import _norm


def check_leakage(question: str, answer_values: Sequence[str]) -> bool:
    """答案数值是否直接出现在问句里。返回 True 表示泄漏。"""
    q = _norm(question)
    for v in answer_values:
        k = _norm(v)
        if not k:
            continue
        if k in q:
            return True
    return False


def check_reachable(question: str, gold_doc_ids: Sequence[str], index: BM25Index,
                    as_of: str | None = None, top_k: int = 10) -> Dict[str, object]:
    hits = index.search(question, top_k=top_k, as_of=as_of)
    got = {h.chunk.doc_id for h in hits}
    missing = [d for d in gold_doc_ids if d not in got]
    positions = []
    for i, h in enumerate(hits, 1):
        if h.chunk.doc_id in gold_doc_ids:
            positions.append(i)
    return {
        "reachable": not missing,
        "missing": missing,
        "first_position": min(positions) if positions else None,
        "n_hits": len(hits),
    }


_NUMERIC = None


def numeric_keywords(keywords: Sequence[str]) -> List[str]:
    """只保留「数值+单位」形态的关键词。

    实体名（如 XQ-900）出现在问句里是正常的（它是检索线索），
    只有数值被写进问句才算答案泄漏。
    """
    global _NUMERIC
    if _NUMERIC is None:
        import re
        _NUMERIC = re.compile(r"^\d+(?:\.\d+)?\s*[A-Za-z%一-鿿/]*$")
    return [k for k in keywords if _NUMERIC.match(str(k).strip())]


def verify_question(q: ResearchQuestion, index: BM25Index, top_k: int = 10) -> Dict[str, object]:
    reach = check_reachable(q.question, q.gold_doc_ids, index, q.as_of, top_k)
    kw = [k for item in q.rubric.items for k in item.keywords]
    leak = check_leakage(q.question, numeric_keywords(kw))
    self_ok = all(item.keywords for item in q.rubric.items)
    return {
        "question_id": q.question_id,
        "ok": bool(reach["reachable"] and not leak and self_ok),
        "reachable": reach["reachable"],
        "first_position": reach["first_position"],
        "leak": leak,
        "rubric_ok": self_ok,
        "n_items": len(q.rubric.items),
    }


def verify_batch(questions: Sequence[ResearchQuestion], index: BM25Index,
                 top_k: int = 10) -> Dict[str, object]:
    rows: List[Dict[str, object]] = [verify_question(q, index, top_k) for q in questions]
    ok = sum(1 for r in rows if r["ok"])
    return {
        "n": len(rows),
        "ok": ok,
        "pass_rate": round(ok / len(rows), 4) if rows else 0.0,
        "failures": [r for r in rows if not r["ok"]],
    }
