# 智能体 harness

## 三个工具

```json
{"tool": "search", "args": {"query": "...", "top_k": 10}}
{"tool": "fetch",  "args": {"url": "..."}}
{"tool": "finish", "args": {"answer": "...", "citations": ["..."]}}
```

工具越少越稳。真实研究 Agent 的失败大多不是「工具不够」，而是「搜太多、不收敛」。

## 循环

```python
for step in range(max_steps):
    action = policy.decide(state)
    if action.tool == "finish": 收答案，break
    payload = toolbox.dispatch(action.tool, action.args)
    obs = format_observation(action.tool, payload, max_chars=1400)
    budget.spend_call(...); budget.spend_tokens(estimate_tokens(obs))
```

harness 刻意保持「笨」：不做隐式重试、不做自动纠错、不修正非法动作。
一切策略行为都留给 `Policy`，这样换模型时行为差异能完整归因到策略而不是 harness。

## 三重预算

| 预算 | 默认 | 为什么单独限 |
|---|---|---|
| `max_tool_calls` | 150 | 直接对应 API 成本 |
| `max_tokens` | 128000 | 防单次 fetch 撑爆上下文 |
| `max_seconds` | 600 | 防死循环 |

只限调用数，策略会用超长 fetch 撑爆上下文；只限 token，策略会疯狂发短查询刷次数。

## 观察截断

`format_observation(..., max_chars=1400)`。不截断的话，第 5 次 fetch 就能吃掉 8 万 token，
长时程训练直接变成「前 5 步训练」。

1400 字符 ≈ 一次 fetch 的正文核心 + 标题 + 时间戳。够判断，不够抄全文 —— 这个平衡是刻意的。

## 非法动作

```python
if tool not in ("search", "fetch"):
    trace.steps.append(ToolCall(tool="invalid", ok=False, detail=tool))
```

记一次 `invalid` 步骤并消耗预算，但**不修正成合法动作**。
修正会掩盖模型的格式错误，让「格式遵循率」这个指标永远 100%。

## 轨迹

`ResearchTrace` 记录每步的 tool / args / ok / latency / n_results / detail，
以及最终 answer / citations / tokens / finished / reason。

`reason` 的取值：`finished`、`max_steps`、`budget_exhausted`。
`failure_attribution()` 直接按它聚合，能一眼看出「是预算不够还是策略不会收敛」。

## 上下文长度的影响

| 上下文 | 可容纳工具调用 | 实测表现 |
|---|---|---|
| 8K | ~10 次 | 复杂多跳题答不完 |
| 128K | ~150 次 | 多跳题能收敛 |

配置里 `configs/short_context.yaml` 就是用来做这个对照实验的：
同题同策略，只改 `max_tokens`，看 `mean_tool_calls` 和覆盖率的差。
