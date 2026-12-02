"""语料扩增：把小语料变成大语料，用来压规模、造干扰项、验伸缩性。

做法：把实体名与数值做确定性替换，生成「同题材不同厂商」的平行文档。
这不是数据造假，而是环境压力测试 —— 真实场景里就是有几十家同类厂商的公告，
它们的句子结构几乎一样，只有名字和数字不同，正是最容易骗过检索的干扰源。
"""
from __future__ import annotations

import re
from typing import Dict, List, Sequence

from ..types import Chunk
from ..utils.hashing import hex64
from ..utils.rng import seeded

_VENDOR_POOL = ["澜石", "瀚川", "衡芯", "临渊", "瀚海", "启元", "穹顶", "韶光", "砺行", "叠云"]
_MODEL_POOL = ["YV-{n}00", "QX-{n}20", "AR-{n}50", "MT-{n}80"]
_NUM = re.compile(r"\b(\d{2,4}(?:\.\d{1,2})?)\b")


def _rename(text: str, vendor: str, model: str, rng) -> str:
    for old in ("星桥", "沧澜数据", "云枢", "临港"):
        text = text.replace(old, vendor if old != "临港" else f"{vendor}园区")
    text = re.sub(r"XQ-\d{3}", model, text)
    return text


def _shift_numbers(text: str, rng) -> str:
    def repl(m):
        raw = m.group(1)
        try:
            v = float(raw)
        except ValueError:
            return raw
        if v < 10:            # 小数字（层数、批次数）不动，保持语义
            return raw
        factor = 0.6 + rng.random() * 0.8
        nv = v * factor
        return f"{nv:.1f}" if "." in raw else str(int(round(nv)))
    return _NUM.sub(repl, text)


def expand_chunks(chunks: Sequence[Chunk], factor: int = 8, seed: int = 31) -> List[Chunk]:
    """返回原 chunk + (factor-1) 倍平行变体。chunk_id 保持唯一。"""
    out: List[Chunk] = list(chunks)
    rng = seeded(seed)
    for k in range(1, factor):
        vendor = _VENDOR_POOL[k % len(_VENDOR_POOL)]
        model = _MODEL_POOL[k % len(_MODEL_POOL)].format(n=k)
        for c in chunks:
            text = _shift_numbers(_rename(c.text, vendor, model, rng), rng)
            new_id = hex64(f"{c.chunk_id}:{k}:{text[:32]}", 12)
            out.append(Chunk(
                chunk_id=new_id, doc_id=hex64(f"{c.doc_id}:{k}", 12),
                url=c.url.replace(c.url.rstrip("/").split("/")[-1],
                                  f"{c.url.rstrip('/').split('/')[-1]}-v{k}"),
                title=_rename(c.title, vendor, model, rng),
                text=text, position=c.position, published=c.published,
                source=c.source, authority=max(0.2, c.authority - 0.05 * k),
                section=c.section,
            ))
    return out


def distractor_chunks(chunks: Sequence[Chunk], n: int = 50, seed: int = 41) -> List[Chunk]:
    """生成「题材相同但事实不同」的干扰文档，专门用来压检索精度。"""
    rng = seeded(seed)
    out: List[Chunk] = []
    for i in range(n):
        base = chunks[i % len(chunks)]
        vendor = _VENDOR_POOL[i % len(_VENDOR_POOL)]
        text = _shift_numbers(_rename(base.text, vendor, f"ZZ-{i:03d}", rng), rng)
        out.append(Chunk(
            chunk_id=hex64(f"distract:{i}:{text[:24]}", 12),
            doc_id=hex64(f"distract-doc:{i}", 12),
            url=f"https://sim.local/zz/{i:03d}",
            title=f"{vendor} 技术白皮书 {i:03d}",
            text=text, position=0, published=base.published,
            source="spam", authority=0.15, section="附录",
        ))
    return out
