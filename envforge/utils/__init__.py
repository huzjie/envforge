"""通用工具。全部零依赖。"""
from .text import normalize_ws, slugify, split_sentences, truncate, token_set
from .hashing import fnv1a, hamming64, simhash64
from .timer import Stopwatch
from .table import render_table

__all__ = [
    "normalize_ws",
    "slugify",
    "split_sentences",
    "truncate",
    "token_set",
    "fnv1a",
    "simhash64",
    "hamming64",
    "Stopwatch",
    "render_table",
]
