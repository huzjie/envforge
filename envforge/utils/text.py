"""文本处理：全角半角、空白归一、分句、截断。"""
from __future__ import annotations

import re
import unicodedata
from typing import Iterable, List, Set

_WS = re.compile(r"[ \t\u3000]+")
_NL = re.compile(r"\n{3,}")
_SENT_SPLIT = re.compile(r"(?<=[。！？!?；;])|(?<=\.)\s+")
_CJK = re.compile(r"[\u4e00-\u9fff]")


def normalize_ws(text: str) -> str:
    """归一空白 + NFKC，保留段落换行。"""
    if not text:
        return ""
    t = unicodedata.normalize("NFKC", text)
    t = t.replace("\r\n", "\n").replace("\r", "\n")
    t = _WS.sub(" ", t)
    t = _NL.sub("\n\n", t)
    lines = [ln.strip() for ln in t.split("\n")]
    return "\n".join(lines).strip()


def slugify(text: str, max_len: int = 48) -> str:
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    t = re.sub(r"[^a-zA-Z0-9]+", "-", t).strip("-").lower()
    if not t:
        t = "doc"
    return t[:max_len].strip("-") or "doc"


def split_sentences(text: str) -> List[str]:
    if not text:
        return []
    out: List[str] = []
    for piece in _SENT_SPLIT.split(text):
        p = piece.strip()
        if p:
            out.append(p)
    return out


def truncate(text: str, width: int, suffix: str = "…") -> str:
    if width <= 0:
        return ""
    if len(text) <= width:
        return text
    return text[: max(0, width - len(suffix))] + suffix


def has_cjk(text: str) -> bool:
    return bool(_CJK.search(text or ""))


def token_set(text: str) -> Set[str]:
    """粗粒度 token 集合（英文按词、中文按字），用于叠词去重与命中判断。"""
    out: Set[str] = set()
    for m in re.finditer(r"[a-zA-Z][a-zA-Z0-9_\-]{1,30}", text or ""):
        out.add(m.group(0).lower())
    for ch in _CJK.findall(text or ""):
        out.add(ch)
    return out


def jaccard(a: Iterable[str], b: Iterable[str]) -> float:
    sa, sb = set(a), set(b)
    if not sa and not sb:
        return 1.0
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)
