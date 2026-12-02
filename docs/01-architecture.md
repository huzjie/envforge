# 架构

## 分层

```
              ┌──────────────────────────────┐
              │  cli / server / bench / eval │   入口
              └───────────────┬──────────────┘
                              │
      ┌───────────────────────┼────────────────────────┐
      │                       │                        │
┌─────▼─────┐          ┌──────▼──────┐          ┌──────▼──────┐
│  agents   │          │     rl      │          │    eval     │
│ loop      │◄─────────┤ reward      │◄─────────┤ suite       │
│ policy    │          │ grpo        │          │ sim2real    │
│ tools     │          │ curriculum  │          │ metrics     │
└─────┬─────┘          └─────────────┘          └─────────────┘
      │
┌─────▼──────────────────────────────────────────────────────┐
│                        web（模拟网页）                       │
│  simulator  serp  clock  faults  drift  replay              │
└─────┬──────────────────────────────────────────────────────┘
      │
┌─────▼──────────────┐        ┌────────────────────┐
│      index         │◄───────┤      corpus        │
│ BM25 / snippet     │        │ loader → cleaner   │
│ store / snapshot   │        │ → chunker → dedupe │
└────────────────────┘        └────────────────────┘
```

## 数据流

1. `corpus` 把文件变成 `Chunk`（带 doc_id / url / published / authority / section）
2. `index` 把 `Chunk` 变成倒排表，提供 `search(query, as_of) → ScoredChunk[]`
3. `web` 把检索结果包装成 SERP，加上摘要、干扰项、故障、时点
4. `questions` 从 chunk 抽事实，合成带 rubric 的问题，并校验「可达 + 无泄漏」
5. `agents` 用工具协议驱动策略，产出 `ResearchTrace`
6. `rl` 从 trace + rubric 算奖励，组内标准化出优势
7. `eval` 汇总成指标，`sim2real` 量化脏环境掉分，`observability` 记成本账

## 关键不变量

| 不变量 | 由谁保证 | 破坏后的症状 |
|---|---|---|
| 时点过滤必须在打分前 | `BM25Index._visible` | 评测虚高，训练看到未来 |
| 问题里不含答案数值 | `verifier.check_leakage` | 策略学会「抄题干」 |
| gold 必须真的搜得到 | `verifier.check_reachable` | 策略学会「随便答」 |
| 同 seed 同结果 | 所有随机走 `utils.rng` | 实验无法归因 |
| 总分归一化到 [0,1] | `rl.reward.compute_reward` | 权重一调奖励尺度就漂 |

## 依赖方向

严格单向：`web → index → corpus → types`，`agents → web`，`rl → agents + questions`，`eval → all`。
底层绝不 import 上层，所以你可以只装 `corpus + index` 当一个纯检索库用。
