# 策略接口

## 协议

```python
class Policy(Protocol):
    def reset(self, question: str) -> None: ...
    def decide(self, state: dict) -> dict: ...
```

`state` 里有：`step`、`last`（上次工具返回）、`last_tool`、`question`。
返回 `{"tool": ..., "args": {...}}`。

## 内置两个实现

### HeuristicPolicy

| strategy | 行为 | 用途 |
|---|---|---|
| `single_shot` | 搜一次，用摘要作答 | 基线下限 |
| `greedy_fetch` | 搜一次 + 抓第一条 | 中等基线 |
| `plan_then_search` | 拆子查询 → 逐个检索 → 抓最匹配 → 抽句 | 推荐基线 |

`_compose` 会按「与提问的属性词重叠度」挑句子，而不是取第一句带数字的。
这个细节决定了覆盖率从 0.19 到 0.97 —— 早期版本取第一句，答案全是无关数值。

### MockCompetencePolicy

带 `skill` 参数的假模型：
- `skill=1.0`：总是抓对文档、原句照抄 → 覆盖率上限
- `skill=0.0`：随机抓、数值减半 → 覆盖率下限

它的唯一用途是给奖励/GRPO/课程做「能力—收益单调性」回归。不要拿它当真实策略质量的证据。

## 接真模型

```python
class LLMPolicy:
    def reset(self, question):
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT},
                         {"role": "user", "content": question}]
    def decide(self, state):
        resp = client.chat(model, self.messages, tools=TOOL_SPECS)
        return parse_action(resp.text) or {"tool": "search", "args": {"query": self.question[:60]}}
```

`prompts/agent_system.md` 是配套的 system prompt。

## 三条工程约束

1. **允许返回非法动作**：真模型会输出废话，harness 已处理。别偷偷修正。
2. **观察必须截断**：`format_observation` 的 `max_chars` 不要调大。
3. **温度与 seed 都要记**：同题不同采样的方差是 GRPO 的信号源。

## 一个容易忽略的点

策略不能看 `question.gold_urls`。`MockCompetencePolicy` 通过「与子查询的词重叠」间接猜，
这是合法的（只用了 query 和 SERP 文本）。如果你在自定义策略里直接用 gold，奖励会失去意义。
