"""标题感知分段。

策略（这是本层唯一真正要动脑的地方）：
  1. 先按 Markdown 标题切 section，保留 section 名 —— 后续 SERP 里当副标题用；
  2. section 内按段落贪心累积，超过 max_chars 就断，并向下一段带 overlap 字符的尾巴；
  3. 单段本身超过 2*max_chars 时按句子硬切，避免一个 chunk 撑爆上下文。
overlap 的用途：答案跨段时，任一 chunk 里都能看到完整句子，BM25 才不会切掉关键 token。
"""
from __future__ import annotations

import re
from typing import List

from ..types import Chunk, Document
from ..utils.hashing import hex64
from ..utils.text import split_sentences, truncate

_HEAD_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")


def _sections(text: str, doc_title: str = "") -> List[tuple[str, str]]:
    lines = text.split("\n")
    out: List[tuple[str, List[str]]] = [("", [])]
    for ln in lines:
        m = _HEAD_RE.match(ln.strip())
        if m:
            name = m.group(2).strip()
            # 与文档标题重复的 H1 不算 section 名，否则 SERP 会显示「标题 · 标题」
            if m.group(1) == "#" and name == doc_title.strip():
                name = ""
            out.append((name, []))
        else:
            out[-1][1].append(ln)
    return [(name, "\n".join(body).strip()) for name, body in out if body or name]


def _hard_split(para: str, max_chars: int) -> List[str]:
    sents = split_sentences(para)
    if not sents:
        return [para]
    out: List[str] = []
    buf = ""
    for s in sents:
        if len(buf) + len(s) + 1 <= max_chars:
            buf = f"{buf} {s}".strip()
        else:
            if buf:
                out.append(buf)
            while len(s) > max_chars:
                out.append(s[:max_chars])
                s = s[max_chars:]
            buf = s
    if buf:
        out.append(buf)
    return out


def chunk_document(doc: Document, max_chars: int = 1200, overlap: int = 80,
                   min_chars: int = 80) -> List[Chunk]:
    chunks: List[Chunk] = []
    pos = 0
    for sec_name, body in _sections(doc.text, doc.title):
        if not body:
            continue
        paras: List[str] = []
        for p in body.split("\n\n"):
            p = p.strip()
            if not p:
                continue
            if len(p) > 2 * max_chars:
                paras.extend(_hard_split(p, max_chars))
            else:
                paras.append(p)

        buf = ""
        for p in paras:
            if not buf:
                buf = p
            elif len(buf) + len(p) + 2 <= max_chars:
                buf = f"{buf}\n\n{p}"
            else:
                chunks.append(_mk(doc, buf, pos, sec_name))
                pos += 1
                tail = buf[-overlap:] if overlap > 0 else ""
                buf = f"{tail}\n\n{p}".strip() if tail else p
        if buf and len(buf) >= min_chars:
            chunks.append(_mk(doc, buf, pos, sec_name))
            pos += 1
    if not chunks:
        chunks.append(_mk(doc, doc.text[:max_chars], 0, ""))
    return chunks


def _mk(doc: Document, text: str, pos: int, section: str) -> Chunk:
    cid = hex64(f"{doc.doc_id}:{pos}:{text[:48]}", 12)
    return Chunk(
        chunk_id=cid,
        doc_id=doc.doc_id,
        url=doc.url,
        title=doc.title,
        text=text.strip(),
        position=pos,
        published=doc.published,
        source=doc.source,
        authority=doc.authority,
        section=section,
    )


def chunk_documents(docs: List[Document], max_chars: int = 1200, overlap: int = 80,
                    min_chars: int = 80) -> List[Chunk]:
    out: List[Chunk] = []
    for d in docs:
        out.extend(chunk_document(d, max_chars, overlap, min_chars))
    return out
