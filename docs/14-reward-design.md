# 奖励设计

## 公式

```
total = (w_c·coverage + w_a·citation + w_e·efficiency + w_b·citation) / Σw − penalty
      = clip(total, 0, 1)

penalty = step_penalty · tool_calls + (unfinished_penalty if not finished else 0)
```

默认 `w_c=1.0, w_a=0.2, w_e=0.05, step_penalty=0.002, unfinished_penalty=0.3`。

## 为什么这样配

| 项 | 权重 | 理由 |
|---|---|---|
| coverage | 1.0 | 唯一真正衡量「答对没有」的信号 |
| citation | 0.2 | 只做加分，不给高权重 —— 高权重会诱导「多引用」而不是「答对」 |
| efficiency | 0.05 | 只用来打破平局，避免为 +0.001 少搜一次而漏证据 |
| step_penalty | 0.002/次 | 对「无限搜索」的唯一硬约束 |
| unfinished | 0.3 | 不收敛的轨迹不该拿到和「答错」一样的分 |

## 归一化

除以权重和，把总分压在 [0,1]。不归一化的话，`coverage_weight` 一调到 2.0，
奖励尺度就变成 0-2.25，GRPO 的标准化会掩盖这个变化，你以为是「权重没用」。

## 引用的两个坑

1. **引用必须来自 SERP 里出现过的 URL**。模型编一个 URL 塞进 citations，
   `citation` 分子不涨但分母涨了 —— 被自然惩罚。`compute_reward` 里还记 `non_url_citation` note。
2. **没引用但有覆盖**：记 `uncited` note，`citation=0`，扣 0.2/1.25 ≈ 16% 总分。这个力度刚好。

## 实测曲线

mock 策略 skill 从 0.1 到 1.0（每题 3 次采样，20 题）：

| skill | coverage | pass@1 | 工具调用 |
|---|---|---|---|
| 0.1 | 0.525 | 0.15 | 6.7 |
| 0.3 | 0.742 | 0.32 | 5.7 |
| 0.5 | 0.942 | 0.57 | 5.6 |
| 0.7 | 0.967 | 0.80 | 5.4 |
| 0.9 | 0.967 | 0.90 | 5.3 |
| 1.0 | 0.967 | 0.90 | 5.3 |

单调不降（容差 0.06）。0.9 到 1.0 持平是正常的：题目里有一部分两跳题需要抓两个文档，
单个 `skill` 参数控制不了「两次都对」的联合概率，覆盖率在 0.967 处饱和。

## 别做的事

- 别把 `passed`（0/1）当奖励：组内全 0 时方差为 0，GRPO 梯度消失。
- 别对 token 数直接罚：会诱导「短答案」而不是「准答案」。
- 别加「格式分」：格式错误已经被记成 `invalid` 步骤，重复惩罚会让策略过度保守。
