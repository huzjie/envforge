# 配方 2：跑一次长时程 RL 训练

**场景**：想复现「本地环境让 150 次工具调用、12.8 万上下文成为可能」。

## 配置

```yaml
agent:
  max_tool_calls: 150
  max_tokens: 128000
  max_seconds: 900
web:
  fault_rate: 0.08
  distractors: 6
rl:
  group_size: 8
```

## 训练循环骨架

```python
from envforge.pipeline import build_all
from envforge.rl.rollout import rollout_many, summarize_rollouts
from envforge.rl.curriculum import Curriculum
from envforge.rl.buffer import ExperienceBuffer
from envforge.agents.policy import MockCompetencePolicy

built = build_all(cfg)
cur = Curriculum()
buf = ExperienceBuffer(1024)
for step in range(50):
    batch = cur.next_batch(built.questions, 4)
    rows = rollout_many(batch, lambda i: MockCompetencePolicy(0.5, seed=i),
                        built.env, group_size=8)
    for r, q in zip(rows, batch):
        buf.add({"question_id": r.question_id, "mean_reward": sum(r.rewards) / len(r.rewards),
                 "difficulty": q.difficulty})
        cur.record(q, sum(r.rewards) / len(r.rewards))
    print(step, summarize_rollouts(rows), cur.maybe_advance())
```

把 `MockCompetencePolicy` 换成你的模型策略（实现 `decide(state)`），其余不动。

## 关键数字怎么读

- `zero_variance_rate` > 0.5：这批题对你当前策略太难或太易，组内优势全 0，梯度消失 —— 换题。
- `mean_abs_advantage` 长期贴着 0：奖励函数没有区分度，检查 rubric 关键词是不是太宽。
- 上下文从 16K 提到 128K 后，`mean_tool_calls` 应该能涨上去；如果没涨，是策略不敢多搜，不是预算不够。
