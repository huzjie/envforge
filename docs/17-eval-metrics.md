# 评测指标

## 三块

```python
run_suite(env, questions, policy_factory, EvalConfig(group_size=4, pass_k=1))
```

### 1. 检索质量

| 指标 | 含义 | 本次实测 |
|---|---|---|
| recall@5 | top-5 里覆盖多少 gold 文档 | 1.0 |
| recall@10 | 同上 top-10 | 1.0 |
| MRR | 第一个 gold 的倒数排名 | 1.0 |
| top1 | gold 恰好在第一位的比例 | 1.0 |

小语料（24 chunk）上全 1.0 是正常的。真正有信息量的是扩增语料（1360 chunk）上的表现。

### 2. 智能体表现

| 指标 | 含义 |
|---|---|
| `coverage_mean` | 平均 rubric 覆盖率 |
| `coverage_ci95` | 正态近似 95% 置信区间（≥5 样本才输出） |
| `pass_at_k` | 无偏 pass@k 估计 |
| `tool_calls_mean` | 平均工具调用数 |
| `finish_rate` | 收敛率 |

### 3. 成本

| 指标 | 含义 |
|---|---|
| `cost_usd_per_task` | 单任务环境成本 |
| `cost_usd_total` | 整轮评测成本 |
| `env.ledger` | 搜索/抓取/失败/缓存命中明细 |

## pass@k 的正确算法

```python
pass@k = 1 − C(n−c, k) / C(n, k)
```

展开成 k 项连乘，避免阶乘溢出：

```python
num = Π_{i=n-c-k+1}^{n-c} i
den = Π_{i=n-k+1}^{n} i
```

实测：`pass_at_k(4, c, 1) = [0, 0.25, 0.5, 0.75, 1.0]`。

早期版本把 `num` 写成 `range(n-c+1, n+1)`，c=0 时算出 0.667，还出现负值。
判据：`pass_at_k(n, 0, 1)` 必须恰好 0.0，`pass_at_k(n, n, 1)` 必须恰好 1.0。

## 怎么读报告

```bash
python -m envforge eval --out artifacts/eval_report.md
```

报告里有「检索质量 / 逐题明细 / 环境账本」三段。逐题明细里重点看：
- `coverage_max` 高但 `coverage_mean` 低 → 策略不稳定，方差大
- `tool_calls_mean` 接近预算上限 → 可能没收敛，看 `finish_rate`
- `pass@k` 低但 `coverage_max` 高 → 偶尔成功，需要更多采样或课程辅助

## 不要只看一个数

单看 `coverage_mean` 会掩盖「一半题满分、一半题 0 分」和「全部题 0.5 分」的巨大差异。
至少同时报 `coverage_mean`、`coverage_p50`、`coverage_stdev`、`pass_at_k`。
