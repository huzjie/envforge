"""分词：英文按词、中文按二元组（bigram）。

为什么中文用 bigram 而不是单字：单字在 BM25 里几乎全是高频噪声（"的""是"），
bigram 能把「光刻机」「流片」这类术语变成独立词项，召回与精度同时提升，
且完全不需要词典和第三方分词器。
"""
from __future__ import annotations

import re
from typing import List

_WORD = re.compile(r"[a-zA-Z][a-zA-Z0-9_\-\.]{1,40}|\d+(?:\.\d+)?")
_CJK_RUN = re.compile(r"[\u4e00-\u9fff]+")

STOPWORDS = {
    "the", "a", "an", "of", "to", "in", "on", "for", "and", "or", "is", "are",
    "was", "were", "be", "been", "with", "as", "at", "by", "from", "that", "this",
    "it", "its", "have", "has", "had", "not", "but", "we", "you", "they", "he", "she",
    "的", "了", "是", "在", "和", "与", "也", "就", "都", "而", "及", "或", "被",
    "把", "对", "为", "以", "于", "之", "其", "这", "那", "有", "个", "我", "你",
    "吗", "呢", "吧", "啊", "着", "过", "很", "要", "会", "能", "可以",
}


def tokenize(text: str, keep_stopwords: bool = False, bigram_only: bool = False) -> List[str]:
    if not text:
        return []
    tokens: List[str] = []
    if not bigram_only:
        for m in _WORD.finditer(text):
            w = m.group(0).lower().strip(".-")
            if not w:
                continue
            if not keep_stopwords and w in STOPWORDS:
                continue
            tokens.append(w)
    for run in _CJK_RUN.findall(text):
        if len(run) == 1:
            tokens.append(run)
            continue
        for i in range(len(run) - 1):
            tokens.append(run[i:i + 2])
    if not keep_stopwords:
        tokens = [t for t in tokens if t not in STOPWORDS]
    return tokens


def tokenize_query(text: str) -> List[str]:
    """查询侧做去重并保序，长查询不至于被同一 token 反复加权。"""
    seen = set()
    out: List[str] = []
    for t in tokenize(text):
        if t in seen:
            continue
        seen.add(t)
        out.append(t)
    return out


def token_overlap(a: str, b: str) -> float:
    ta, tb = set(tokenize(a)), set(tokenize(b))
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)
