"""摘要片段：以最佳命中窗口为中心截取，尽量不截断句子。"""
from __future__ import annotations

from typing import List

from ..utils.text import split_sentences, truncate
from .tokenizer import tokenize


def make_snippet(text: str, query: str, width: int = 240) -> str:
    """返回长度 <= width 的片段，优先覆盖命中的句子。"""
    if not text:
        return ""
    if len(text) <= width:
        return text
    q = set(tokenize(query))
    sents = split_sentences(text) or [text]
    if not q:
        return truncate(text, width)

    best_i, best_hits = 0, -1
    for i, s in enumerate(sents):
        hits = len(q & set(tokenize(s)))
        if hits > best_hits:
            best_i, best_hits = i, hits
    if best_hits <= 0:
        return truncate(text, width)

    out = sents[best_i]
    left, right = best_i - 1, best_i + 1
    while len(out) < width and (left >= 0 or right < len(sents)):
        if right < len(sents) and len(out) + len(sents[right]) + 1 <= width:
            out = out + " " + sents[right]
            right += 1
            continue
        if left >= 0 and len(out) + len(sents[left]) + 1 <= width:
            out = sents[left] + " " + out
            left -= 1
            continue
        break
    return out if len(out) <= width else truncate(out, width)


def highlight(text: str, query: str, left: str = "[", right: str = "]") -> str:
    """给命中词加标记（评测报告里看命中位置用）。"""
    terms: List[str] = sorted({t for t in tokenize(query) if len(t) >= 2}, key=len, reverse=True)
    out = text
    for t in terms:
        out = out.replace(t, f"{left}{t}{right}")
    return out


def snippet_coverage(snippet: str, query: str) -> float:
    q = set(tokenize(query))
    if not q:
        return 0.0
    return round(len(q & set(tokenize(snippet))) / len(q), 4)
