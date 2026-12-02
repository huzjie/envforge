import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
"""跑一条完整轨迹：检索 → 抓取 → 作答 → 判分。"""
from envforge.agents import HeuristicPolicy, ResearchAgent
from envforge.corpus import build_corpus
from envforge.index import BM25Index
from envforge.questions import QuestionGenerator
from envforge.questions.generator import GenConfig
from envforge.questions.rubric import score_answer
from envforge.web.simulator import SearchEnvironment

chunks, _ = build_corpus("data/corpus")
idx = BM25Index().add_many(chunks)
q = QuestionGenerator(idx, GenConfig(n=3)).generate()[0]
env = SearchEnvironment(chunks, index=idx)

tr = ResearchAgent(HeuristicPolicy(), env).run(q)
print("Q:", q.question)
for s in tr.steps:
    print(f"  {s.step:02d} {s.tool:6s} ok={s.ok} n={s.n_results} "
          f"{(s.args.get('query') or s.args.get('url') or '')[:60]}")
print("答案:", tr.answer)
print("判分: coverage=", score_answer(tr.answer, q.rubric).coverage,
      "matched=", score_answer(tr.answer, q.rubric).matched)
print("账本:", env.ledger.to_dict())
print("轨迹摘要:", tr.tool_calls, "次调用 /", tr.tokens, "tokens /", tr.wall_s, "s")
