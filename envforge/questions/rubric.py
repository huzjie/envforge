"""rubric 生成与判分。

一条 rubric = 一个可独立判定的断言 + 一组关键词。
判分不做语义匹配（离线环境没有模型），只做关键词全命中，
这让奖励完全确定、可复现 —— 这是离线训练环境能当基准的前提。
"""
from __future__ import annotations

import re
from typing import Iterable, List, Sequence

from ..types import Rubric, RubricItem, RubricScore
from ..utils.text import normalize_ws

_CN_NUM = {"零": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5,
           "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}


def _norm(text: str) -> str:
    t = normalize_ws(text or "").lower()
    t = t.replace("，", ",").replace("。", ".").replace("（", "(").replace("）", ")")
    t = re.sub(r"\s+", "", t)
    return t


def _kw_hit(keyword: str, text: str) -> bool:
    k = _norm(keyword)
    if not k:
        return False
    if k in text:
        return True
    # 数值允许千分位差异与单位空格差异
    k2 = k.replace(",", "")
    return k2 in text.replace(",", "")


def build_rubric(items: Sequence[dict], required_ratio: float = 0.5) -> Rubric:
    """items: [{"claim":..., "keywords":[...], "weight":1.0}]，前 required_ratio 比例设为必答。"""
    n = len(items)
    if n == 0:
        return Rubric(items=[])
    n_required = max(1, int(round(n * required_ratio)))
    out: List[RubricItem] = []
    for i, it in enumerate(items):
        out.append(RubricItem(
            item_id=f"r{i + 1}",
            claim=it.get("claim", ""),
            keywords=[str(k) for k in it.get("keywords", []) if str(k).strip()],
            weight=float(it.get("weight", 1.0)),
            required=i < n_required,
        ))
    return Rubric(items=out)


def score_answer(answer: str, rubric: Rubric) -> RubricScore:
    text = _norm(answer)
    total_w = 0.0
    got_w = 0.0
    res = RubricScore()
    for item in rubric.items:
        total_w += item.weight
        ok = bool(item.keywords) and all(_kw_hit(k, text) for k in item.keywords)
        if ok:
            got_w += item.weight
            res.matched.append(item.item_id)
            res.detail[item.item_id] = 1.0
        else:
            res.missed.append(item.item_id)
            res.detail[item.item_id] = 0.0
            if item.required:
                res.missing_required.append(item.item_id)
    res.coverage = round(got_w / total_w, 6) if total_w > 0 else 0.0
    return res


def rubric_from_sentences(sentences: Iterable[tuple[str, List[str]]]) -> Rubric:
    items = [{"claim": s, "keywords": kw, "weight": 1.0} for s, kw in sentences if kw]
    return build_rubric(items)
