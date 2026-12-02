# 课程学习

## 三阶段

| 阶段 | 难度区间 | 解锁目标奖励 |
|---|---|---|
| easy | [0, 0.3) | 0.55 |
| medium | [0.3, 0.6) | 0.45 |
| hard | [0.6, 1.0] | 0.35 |

难度由 `estimate_difficulty` 算：跳数为主（0.22/跳），实体数、数值个数、检索首位分数为辅。

## 两个必须做对的细节

### 1. 从「最高已解锁阶段」取题

```python
unlocked = [s for s in self.stages if s.unlocked]
stage = unlocked[-1]
```

如果从头取（最简单的优先），高阶段永远攒不满样本，课程卡在第一段原地不动。
这是课程学习最常见的设计 bug —— 而且不报错，只是「训练好像没进展」。

### 2. 阶段内轮转

```python
start = self._cursor.get(stage.name, 0) % len(pool)
out = (pool[start:] + pool[:start])[:batch]
```

不轮转的话，每轮都是同样的 8 道题，样本多样性归零。

## 解锁条件

```python
len(vals) >= 4 and mean(vals) >= target_reward
```

至少 4 个样本才判断，避免「运气好一次就解锁」。已解锁的下一阶段不会再被重复解锁（否则每轮都返回 `unlocked:medium`）。

## 实测

20 题（12 easy / 6 medium / 2 hard），每轮 4 题，假设奖励 0.7：

```
轮 0: unlocked:medium
轮 1: unlocked:hard
轮 2: 无变化
```

三轮爬完。如果轮 0 之后一直「无变化」，先检查是不是 `next_batch` 一直在返回最简单的题。

## 与 GRPO 的配合

课程决定「练什么」，GRPO 决定「怎么用这批样本」。两者独立：
课程改采样分布，GRPO 改梯度权重。不要用课程去补偿奖励设计的问题。
