import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
"""时点过滤：为什么必须在打分前过滤，而不是排序后。"""
from envforge.corpus import build_corpus
from envforge.index import BM25Index

chunks, _ = build_corpus("data/corpus")
idx = BM25Index().add_many(chunks)

query = "沧澜数据二期 部署 加速卡"
for as_of in ["2026-06-01", "2026-09-15", "2026-12-01"]:
    hits = idx.search(query, top_k=5, as_of=as_of)
    titles = [f"{h.chunk.title[:14]}({h.chunk.published})" for h in hits]
    print(f"as_of={as_of}  n={len(hits)}")
    print("   ", titles)

print()
print("结论：as_of 越早，可见文档越少；2026-06-01 时根本看不到二期公告。")
print("如果先取 top-k 再过滤，k 会被未来文档占满，等于把答案提前泄给模型。")
