import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
"""问题合成：带 rubric 的多跳问题，以及可达性校验。"""
from envforge.corpus import build_corpus
from envforge.index import BM25Index
from envforge.questions import QuestionGenerator, verify_batch
from envforge.questions.generator import GenConfig

chunks, _ = build_corpus("data/corpus")
idx = BM25Index().add_many(chunks)
gen = QuestionGenerator(idx, GenConfig(n=10, seed=11))
qs = gen.generate()

print("生成统计:", gen.stats.to_dict())
print()
for q in qs[:5]:
    print(f"[{q.question_id}] hops={q.hops} diff={q.difficulty}")
    print("  Q:", q.question)
    print("  R:", [it.keywords for it in q.rubric.items])
print()
print("校验:", verify_batch(qs, idx)["pass_rate"])
