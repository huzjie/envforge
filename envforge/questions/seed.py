"""从 chunk 里抽「事实」：一句话 + 一个带单位的数值 = 一条可判分事实。

为什么以「数值+单位」为锚：数值型事实最容易自动判分（答案就是那个数），
也最容易构造 rubric（关键词命中即可），不需要人工标注。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from ..types import Chunk
from ..utils.text import split_sentences, truncate

_UNITS = (
    "万平方米", "平方米", "立方米", "万亿", "亿元", "万美元", "亿美元", "万吨", "万人", "万台",
    "TB/s", "GB/s", "TFLOPS", "TOPS", "兆瓦时", "千瓦时", "兆瓦", "千瓦", "GB", "TB",
    "摄氏度", "微米", "毫米", "毫秒", "分钟", "小时", "万张", "万只", "万片", "万度",
    "万元", "亿元", "吨", "倍", "张", "片", "台", "只", "个", "条", "升", "%", "W",
)
_UNIT_RE = None


def _unit_regex():
    global _UNIT_RE
    if _UNIT_RE is None:
        import re
        alt = "|".join(u.replace("/", r"\/") for u in _UNITS)
        _UNIT_RE = re.compile(rf"(\d+(?:\.\d+)?)\s*({alt})")
    return _UNIT_RE


@dataclass
class Fact:
    chunk_id: str
    doc_id: str
    url: str
    title: str
    section: str
    sentence: str
    values: List[str] = field(default_factory=list)
    attribute: str = ""
    entity: str = ""

    def to_dict(self) -> dict:
        return {
            "chunk_id": self.chunk_id, "doc_id": self.doc_id, "url": self.url,
            "title": self.title, "section": self.section, "sentence": self.sentence,
            "values": list(self.values), "attribute": self.attribute, "entity": self.entity,
        }


_ENTITY_RE = None


def _entity_regex():
    global _ENTITY_RE
    if _ENTITY_RE is None:
        import re
        _ENTITY_RE = re.compile(r"[A-Za-z][A-Za-z0-9\-]{2,20}|[\u4e00-\u9fff]{2,6}(?:数据|半导体|智算|科技)")
    return _ENTITY_RE


def extract_entities(text: str) -> List[str]:
    seen, out = set(), []
    for m in _entity_regex().finditer(text or ""):
        e = m.group(0)
        if e.lower() in {"the", "and", "for", "with"}:
            continue
        if e in seen:
            continue
        seen.add(e)
        out.append(e)
    return out


def extract_facts(chunk: Chunk, max_facts: int = 4) -> List[Fact]:
    facts: List[Fact] = []
    ents = extract_entities(chunk.title + " " + chunk.text)
    entity = ents[0] if ents else chunk.title[:6]
    for sent in split_sentences(chunk.text):
        sent = sent.lstrip("#").strip()          # 去掉 Markdown 标题残留
        if sent.startswith("#"):
            continue
        if len(sent) < 18 or len(sent) > 160:
            continue
        hits = _unit_regex().findall(sent)
        if not hits:
            continue
        values = [f"{v}{u}" for v, u in hits]
        attr = sent
        for v, u in hits:
            attr = attr.replace(f"{v}{u}", " ")
            attr = attr.replace(f"{v} {u}", " ")
        attr = truncate(" ".join(attr.split()), 26, suffix="")
        facts.append(Fact(
            chunk_id=chunk.chunk_id, doc_id=chunk.doc_id, url=chunk.url,
            title=chunk.title, section=chunk.section, sentence=sent,
            values=values, attribute=attr, entity=entity,
        ))
        if len(facts) >= max_facts:
            break
    return facts


def mask_values(sentence: str) -> tuple[str, List[str]]:
    """把数值替换为占位符，返回 (掩码句, 原值列表)。"""
    values: List[str] = []

    def repl(m):
        values.append(f"{m.group(1)}{m.group(2)}")
        return "（ ）"

    masked = _unit_regex().sub(repl, sentence)
    return masked, values
