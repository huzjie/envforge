import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
"""检索基础：BM25 打分、字段与分数拆解。"""
from envforge.corpus import build_corpus
from envforge.index import BM25Index, make_snippet

chunks, _ = build_corpus("data/corpus")
idx = BM25Index().add_many(chunks)

print("索引统计:", idx.stats())
print()
for q in ["单卡典型功耗", "液冷 PUE", "800G 光模块 交期"]:
    hits = idx.search(q, top_k=3)
    print(f"Q: {q}")
    for h in hits:
        print(f"  {h.score:6.2f}  {h.chunk.title} · {h.chunk.section}")
    if hits:
        print("  摘要:", make_snippet(hits[0].chunk.text, q, 80))
    print()
