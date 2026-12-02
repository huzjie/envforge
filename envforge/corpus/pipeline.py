"""语料流水线：装载 → 清洗 → 分段 → 去近重 → 统计。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

from ..types import Chunk, Document
from .chunker import chunk_documents
from .cleaner import clean_text, strip_repeated_lines
from .dedupe import dedupe_chunks
from .loader import load_documents


@dataclass
class CorpusStats:
    n_docs: int = 0
    n_chunks: int = 0
    n_dropped: int = 0
    chars: int = 0
    mean_chunk_chars: float = 0.0
    dup_rate: float = 0.0
    by_source: Dict[str, int] = field(default_factory=dict)
    date_range: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, object]:
        return {
            "n_docs": self.n_docs,
            "n_chunks": self.n_chunks,
            "n_dropped": self.n_dropped,
            "chars": self.chars,
            "mean_chunk_chars": round(self.mean_chunk_chars, 1),
            "dup_rate": round(self.dup_rate, 4),
            "chunks_by_source": dict(self.by_source),
            "date_range": list(self.date_range),
        }


def build_corpus(corpus_dir: str, min_chars: int = 80, max_chars: int = 1200,
                 overlap: int = 80, dedupe_threshold: int = 3,
                 drop_boilerplate: bool = True) -> tuple[List[Chunk], CorpusStats]:
    docs: List[Document] = load_documents(corpus_dir)
    cleaned_texts = strip_repeated_lines([d.text for d in docs], min_repeat=3)
    for d, t in zip(docs, cleaned_texts):
        d.text = clean_text(t, drop_boilerplate=drop_boilerplate)

    chunks = chunk_documents(docs, max_chars=max_chars, overlap=overlap, min_chars=min_chars)
    before = len(chunks)
    chunks, _drop = dedupe_chunks(chunks, dedupe_threshold)

    stats = CorpusStats(
        n_docs=len(docs),
        n_chunks=len(chunks),
        n_dropped=before - len(chunks),
        chars=sum(len(c.text) for c in chunks),
        mean_chunk_chars=(sum(len(c.text) for c in chunks) / len(chunks)) if chunks else 0.0,
        dup_rate=((before - len(chunks)) / before) if before else 0.0,
        by_source={},
        date_range=[],
    )
    for c in chunks:
        stats.by_source[c.source] = stats.by_source.get(c.source, 0) + 1
    dates = sorted({c.published for c in chunks})
    stats.date_range = [dates[0], dates[-1]] if dates else []
    return chunks, stats
