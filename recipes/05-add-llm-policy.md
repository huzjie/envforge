# 配方 5：接入真实大模型作为策略

**场景**：把 `MockCompetencePolicy` 换成真模型，跑真实 rollout。

## 只需实现一个类

```python
from envforge.agents.protocol import format_observation, parse_action
from envforge.agents.policy import Policy

class LLMPolicy:
    def __init__(self, client, model="your-model", max_turns=24):
        self.client = client
        self.model = model
        self.max_turns = max_turns

    def reset(self, question):
        self.question = question
        self.messages = [
            {"role": "system", "content": open("prompts/agent_system.md").read()},
            {"role": "user", "content": question},
        ]

    def decide(self, state):
        resp = self.client.chat(self.model, self.messages, tools=TOOL_SPECS)
        action = parse_action(resp.text)
        if action is None:
            # 解析失败就人工兜底成一次检索，别让 loop 崩
            return {"tool": "search", "args": {"query": self.question[:60]}}
        return action
```

## 三条工程约束

1. **必须能返回非法动作**：真模型会输出乱七八糟的东西，`loop.py` 已经把它记成 `invalid` 步骤并计费，不要偷偷改成合法动作 —— 那会污染奖励。
2. **观察要截断**：`format_observation(..., max_chars=1400)`，不截断会在第 5 步就撑爆上下文。
3. **温度与 seed 都要记**：同一题不同采样的方差是 GRPO 的信号来源，不记录就无法复现。

## 验证顺序

1. 先跑 `group_size=1` 看单条轨迹合不合理；
2. 再跑 `group_size=8` 看 `zero_variance_rate`，高于 0.5 说明题目对该模型太难；
3. 最后跑 `eval` + `sim2real`，两者都过再谈训练。
