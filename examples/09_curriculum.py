import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
"""课程学习：按难度分阶段解锁。"""
from envforge.corpus import build_corpus
from envforge.index import BM25Index
from envforge.questions import QuestionGenerator
from envforge.questions.generator import GenConfig
from envforge.rl.curriculum import Curriculum

chunks, _ = build_corpus("data/corpus")
idx = BM25Index().add_many(chunks)
qs = QuestionGenerator(idx, GenConfig(n=20, seed=5)).generate()

cur = Curriculum()
print("初始可用题数:", len(cur.available(qs)), "/", len(qs))
print("首批:", [q.question_id for q in cur.next_batch(qs, 4)])
print()
for rnd in range(3):
    batch = cur.next_batch(qs, 4)
    for q in batch:
        cur.record(q, 0.7)      # 假设平均奖励 0.7
    print(f"轮 {rnd}: 解锁状态 ->", cur.maybe_advance() or "无变化")
print()
print("阶段:", cur.to_dict()["stages"])
