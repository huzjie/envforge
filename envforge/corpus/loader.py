"""从目录装载文档。支持 .md / .txt / .jsonl。

约定：
    .md 可以用 --- 包裹的 front matter 声明 title/published/source/authority
    没有 front matter 时：第一个 # 标题作 title，文件名日期（YYYY-MM-DD）作 published
    .jsonl 每行一个 Document 字典
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Optional

from ..errors import CorpusError
from ..types import Document
from ..utils.hashing import hex64
from ..utils.paths import iter_files
from ..utils.text import normalize_ws

_DATE_RE = re.compile(r"(20\d{2})-(\d{2})-(\d{2})")
_H1_RE = re.compile(r"^#\s+(.+)$", re.MULTILINE)


def parse_front_matter(text: str) -> tuple[Dict[str, str], str]:
    """解析 --- 包裹的头部键值对，返回 (meta, body)。"""
    if not text.startswith("---"):
        return {}, text
    lines = text.split("\n")
    meta: Dict[str, str] = {}
    end = -1
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
        if ":" in lines[i]:
            k, _, v = lines[i].partition(":")
            meta[k.strip()] = v.strip().strip('"').strip("'")
    if end < 0:
        return {}, text
    return meta, "\n".join(lines[end + 1:])


def load_markdown(path: Path, default_source: str = "local") -> Document:
    raw = path.read_text(encoding="utf-8", errors="replace")
    meta, body = parse_front_matter(raw)
    body = normalize_ws(body)
    title = meta.get("title", "")
    if not title:
        m = _H1_RE.search(body)
        title = m.group(1).strip() if m else path.stem
    published = meta.get("published", "")
    if not published:
        m = _DATE_RE.search(path.name)
        published = m.group(0) if m else "2026-06-01"
    authority = float(meta.get("authority", "0.5") or 0.5)
    source = meta.get("source", default_source)
    doc_id = meta.get("doc_id") or hex64(f"{path.name}:{body[:64]}", 12)
    return Document(
        doc_id=doc_id,
        url=meta.get("url", f"https://sim.local/{path.stem}"),
        title=title,
        text=body,
        published=published,
        source=source,
        authority=max(0.0, min(1.0, authority)),
        lang=meta.get("lang", "zh"),
    )


def load_jsonl_documents(path: Path) -> List[Document]:
    docs: List[Document] = []
    with path.open("r", encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                docs.append(Document.from_dict(json.loads(line)))
            except Exception as exc:  # noqa: BLE001
                raise CorpusError(f"{path}:{i} 解析失败: {exc}") from exc
    return docs


def load_documents(root: str | Path, suffixes: tuple = (".md", ".txt", ".jsonl")) -> List[Document]:
    """装载目录下所有文档，按 published 升序（稳定）。"""
    rootp = Path(root)
    if not rootp.exists():
        raise CorpusError(f"语料目录不存在: {rootp}")
    if rootp.is_file():
        return [load_markdown(rootp)] if rootp.suffix != ".jsonl" else load_jsonl_documents(rootp)

    docs: List[Document] = []
    for path in iter_files(rootp, suffixes):
        if path.suffix == ".jsonl":
            docs.extend(load_jsonl_documents(path))
        else:
            docs.append(load_markdown(path, default_source=rootp.name))
    if not docs:
        raise CorpusError(f"语料目录为空: {rootp}")
    docs.sort(key=lambda d: (d.published, d.doc_id))
    return docs
