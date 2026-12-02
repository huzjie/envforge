# 文档索引

envforge 是一个**离线搜索环境编译器**：把一批文档编译成可检索、可时点过滤、可注入故障的「本地网页」，
让长时程深度研究智能体能在没有外部搜索 API 的情况下做强化学习训练与评测。

## 按目标找

| 我想…… | 先读 |
|---|---|
| 搞清整体设计 | [总览](00-overview.md) → [架构](01-architecture.md) |
| 用自己的文档建环境 | [语料流水线](02-corpus-pipeline.md) → [分段策略](03-chunking.md) |
| 理解检索为什么这样实现 | [BM25 实现](04-bm25.md) |
| 防止训练时看到「未来」 | [时点过滤](05-temporal-filtering.md) |
| 让环境更像真网页 | [故障注入](07-fault-injection.md) → [内容漂移](08-drift.md) |
| 自动出带评分标准的问题 | [问题合成](09-question-synthesis.md) → [rubric 判分](10-rubric-scoring.md) |
| 接自己的模型 | [智能体 harness](12-agent-harness.md) → [策略接口](13-policies.md) |
| 跑 RL | [奖励设计](14-reward-design.md) → [GRPO](15-grpo.md) → [课程](16-curriculum.md) |
| 评测并解释掉分 | [评测指标](17-eval-metrics.md) → [模拟-真实差距](18-sim2real.md) |
| 算清成本 | [成本模型](19-cost-model.md) |
| 调参 / 排错 | [配置参考](22-config-reference.md) → [踩坑清单](24-pitfalls.md) |

## 架构决策记录

- [ADR-0001：离线环境优先于调 API](adr/0001-offline-env-over-api.md)
- [ADR-0002：BM25 优先于向量检索](adr/0002-bm25-over-vector.md)
- [ADR-0003：rubric 用关键词而非语义判分](adr/0003-rubric-keywords.md)
- [ADR-0004：训练时注入故障](adr/0004-faults-in-training.md)

## 术语

| 术语 | 含义 |
|---|---|
| chunk | 检索单元，一个文档切成若干段 |
| SERP | 搜索结果页，`search()` 的返回结构 |
| as_of | 环境当前时点，决定哪些文档可见 |
| gold | 标准答案所在的文档/chunk |
| rubric | 评分标准，一组「关键词全命中」的断言 |
| rollout | 一个问题的完整研究尝试（多次工具调用 + 最终答案） |
| GRPO | 组内相对策略优化，用组内标准化代替 critic |
