# GRPO 优势估计

## 公式

```
A_i = (r_i − mean(r)) / (std(r) + ε)，再 clip 到 [−c, c]
```

同一问题采样 G 次（默认 8），组内标准化。不需要 critic。

## 为什么组内比较就够

离线环境里奖励方差的主要来源是**题目难度**：难题大家都 0.1，简单题大家都 0.9。
组内比较把难度偏置消掉了 —— 这正是 GRPO 省掉 value model 的原因。

跨题直接算优势会把「这题简单」误判成「这个策略好」。

## 零方差问题

```python
summarize_rollouts(rows)["zero_variance_rate"]
```

如果一组内所有 reward 相同，`std≈0`，所有优势归 0，这条样本对梯度没贡献。

| 现象 | 原因 | 处理 |
|---|---|---|
| `zero_variance_rate` > 0.5 | 题目对该策略太难或太易 | 换题（课程）或提高 `group_size` |
| 长期 0.8+ | 奖励函数没有区分度 | 检查 rubric 关键词是否太宽（恒命中） |

实测 `HeuristicPolicy` 在干净环境上 `zero_variance_rate` 会很高（它稳定全对），
这是正常的 —— 它本来就是基线，不是训练对象。

## clip 的意义

单条极端样本（比如奖励 0 对 0.99）标准化后优势可能到 5+，梯度会把模型带飞。
`clip=2.5` 是经验值：既保留区分度，又不让单样本主导更新。

## 可解释方差

```python
from envforge.rl.advantage import explained_variance
explained_variance(baseline_rewards, new_rewards)
```

`EV = 1 − Var(y − pred)/Var(y)`。注意用残差的**方差**而不是**均方**：
用均方的话，一个恒定的偏置（所有点都高 0.4）会被算成巨大误差，EV 直接压到 0，
看起来像「模型没学到」，其实是系统性偏高。
