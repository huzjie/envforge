"""语料层：装载、清洗、分段、去近重、元数据推断。"""
from .loader import load_documents, load_markdown, parse_front_matter
from .cleaner import clean_text
from .chunker import chunk_document, chunk_documents
from .dedupe import dedupe_chunks
from .pipeline import CorpusStats, build_corpus

__all__ = [
    "load_documents",
    "load_markdown",
    "parse_front_matter",
    "clean_text",
    "chunk_document",
    "chunk_documents",
    "dedupe_chunks",
    "build_corpus",
    "CorpusStats",
]
