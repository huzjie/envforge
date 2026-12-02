import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
"""建语料：装载 → 清洗 → 分段 → 去近重 → 统计。"""
from envforge.corpus import build_corpus

chunks, stats = build_corpus("data/corpus")
print("语料统计:", stats.to_dict())
print()
for c in chunks[:5]:
    print(f"[{c.chunk_id}] {c.title} · {c.section} ({c.published}) {len(c.text)} 字符")
