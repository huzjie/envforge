import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
"""规模压测：8 倍扩增后索引与延迟的变化。"""
import time

from envforge.corpus import build_corpus
from envforge.corpus.synth import distractor_chunks, expand_chunks
from envforge.index import BM25Index

chunks, _ = build_corpus("data/corpus")

for label, cs in [("原始", chunks),
                  ("x8", expand_chunks(chunks, factor=8, seed=31)),
                  ("x8+干扰", expand_chunks(chunks, factor=8, seed=31) + distractor_chunks(chunks, 200))]:
    t0 = time.perf_counter()
    idx = BM25Index().add_many(cs)
    build_s = time.perf_counter() - t0
    t0 = time.perf_counter()
    for _ in range(20):
        idx.search("液冷 PUE 1.18", top_k=10)
    q_ms = (time.perf_counter() - t0) / 20 * 1000
    st = idx.stats()
    print(f"{label:8s} chunks={st['chunks']:5d} vocab={st['vocab']:6d} "
          f"build={build_s*1000:7.1f}ms query={q_ms:6.2f}ms")
