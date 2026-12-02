import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
"""奖励与 GRPO：组内标准化后的优势。"""
from envforge.agents import MockCompetencePolicy, ResearchAgent
from envforge.corpus import build_corpus
from envforge.index import BM25Index
from envforge.questions import QuestionGenerator
from envforge.questions.generator import GenConfig
from envforge.rl.reward import RewardConfig, compute_reward
from envforge.rl.advantage import grpo_advantage
from envforge.web.simulator import SearchEnvironment

chunks, _ = build_corpus("data/corpus")
idx = BM25Index().add_many(chunks)
qs = QuestionGenerator(idx, GenConfig(n=2)).generate()
env = SearchEnvironment(chunks, index=idx)
cfg = RewardConfig()

for q in qs:
    rewards = []
    for i in range(6):
        env.reset_ledger()
        tr = ResearchAgent(MockCompetencePolicy(skill=0.6, seed=i), env).run(q)
        rewards.append(compute_reward(tr, q, cfg).total)
    adv = grpo_advantage(rewards, clip=2.5)
    print(f"[{q.question_id}] rewards={[round(r,3) for r in rewards]}")
    print(f"  mean={sum(rewards)/len(rewards):.3f} adv={[round(a,2) for a in adv]}")
