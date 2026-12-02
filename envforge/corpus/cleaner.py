"""清洗：去样板行、去零宽字符、压缩空行、删导航噪声。"""
from __future__ import annotations

import re
from typing import Iterable, List

from ..utils.text import normalize_ws

# 整行匹配即丢弃的样板模式
_BOILER = [
    re.compile(r"^\s*(上一篇|下一篇|返回顶部|分享到|举报|收藏)\s*[:：]?.*$"),
    re.compile(r"^\s*(版权所有|Copyright|©).*$", re.IGNORECASE),
    re.compile(r"^\s*(相关阅读|延伸阅读|猜你喜欢)\s*[:：]?.*$"),
    re.compile(r"^\s*(点击|扫码|关注).{0,30}(公众号|小程序|二维码).*$"),
    re.compile(r"^\s*[=\-—_*]{4,}\s*$"),
    re.compile(r"^\s*\*{0,2}本文(由|系).{0,40}(授权|转载|发布).*$"),
]
_ZERO = re.compile(r"[\u200b-\u200f\u202a-\u202e\ufeff]")


def clean_text(text: str, drop_boilerplate: bool = True) -> str:
    """返回清洗后的文本。幂等：clean(clean(x)) == clean(x)。"""
    if not text:
        return ""
    t = _ZERO.sub("", text)
    t = normalize_ws(t)
    if not drop_boilerplate:
        return t
    kept: List[str] = []
    for line in t.split("\n"):
        if any(p.match(line) for p in _BOILER):
            continue
        kept.append(line)
    out = "\n".join(kept)
    out = re.sub(r"\n{3,}", "\n\n", out)
    return out.strip()


def strip_repeated_lines(texts: Iterable[str], min_repeat: int = 3) -> List[str]:
    """跨文档重复出现的长行视为模板噪声，从每篇中删除。"""
    from collections import Counter
    counter: Counter = Counter()
    split = [t.split("\n") for t in texts]
    for lines in split:
        for ln in set(x.strip() for x in lines if len(x.strip()) >= 24):
            counter[ln] += 1
    noise = {ln for ln, c in counter.items() if c >= min_repeat}
    out: List[str] = []
    for lines in split:
        out.append("\n".join(x for x in lines if x.strip() not in noise).strip())
    return out
