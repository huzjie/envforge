"""共享测试夹具：只建一次语料/索引，避免每个用例重复跑流水线。"""
from __future__ import annotations

from pathlib import Path

from envforge.config import load_config
from envforge.index.inverted import BM25Index
from envforge.pipeline import build_index

ROOT = Path(__file__).resolve().parent.parent
_CACHE: dict = {}


def corpus_cfg() -> dict:
    cfg = load_config()
    cfg["corpus"]["dir"] = str(ROOT / "data" / "corpus")
    return cfg


def build():
    if "built" not in _CACHE:
        chunks, index, stats = build_index(corpus_cfg())
        _CACHE["built"] = (chunks, index, stats)
    return _CACHE["built"]


def small_index():
    """三条 chunk 的微型索引，便于断言分数与排序。"""
    from envforge.types import Chunk

    if "small" not in _CACHE:
        cs = [
            Chunk("c1", "d1", "https://a/1", "液冷方案", "冷板液冷把 PUE 降到 1.18。", 0, "2026-01-01", "docs", 0.9),
            Chunk("c2", "d2", "https://a/2", "风冷方案", "风冷方案 PUE 为 1.42，成本更低。", 0, "2026-02-01", "blog", 0.5),
            Chunk("c3", "d3", "https://a/3", "浸没液冷", "浸没液冷 PUE 1.09，运维更复杂。", 0, "2026-03-01", "paper", 0.8),
        ]
        _CACHE["small"] = (cs, BM25Index().add_many(cs))
    return _CACHE["small"]
