"""GRPO 优势估计：组内标准化，不需要 critic。

为什么用组内均值而不是 baseline 网络：离线环境里奖励方差主要来自「问题难度」，
同题多采样的组内比较天然消掉了难度偏置，这正是 GRPO 省掉 value model 的原因。
"""
from __future__ import annotations

import math
from typing import List, Sequence


def normalize(values: Sequence[float]) -> List[float]:
    if not values:
        return []
    mean = sum(values) / len(values)
    var = sum((v - mean) ** 2 for v in values) / len(values)
    std = math.sqrt(var)
    if std < 1e-8:
        return [0.0 for _ in values]
    return [(v - mean) / (std + 1e-8) for v in values]


def grpo_advantage(rewards: Sequence[float], clip: float = 2.5) -> List[float]:
    """返回裁剪后的优势。clip 防止单条极端样本把梯度带飞。"""
    adv = normalize(rewards)
    return [max(-clip, min(clip, a)) for a in adv]


def group_advantage(groups: Sequence[Sequence[float]], clip: float = 2.5) -> List[List[float]]:
    """多题分组：每题独立标准化。"""
    return [grpo_advantage(g, clip) for g in groups]


def explained_variance(before: Sequence[float], after: Sequence[float]) -> float:
    """可解释方差 EV = 1 - Var(y - pred) / Var(y)。

    before 是基线（y），after 是预测（pred）。用残差的「方差」而不是「均方」，
    否则一个恒定的偏置就会被算成巨大误差，EV 直接压到 0。
    """
    if len(before) != len(after) or not before:
        return 0.0
    y = list(before)
    pred = list(after)
    my = sum(y) / len(y)
    var_y = sum((v - my) ** 2 for v in y) / len(y)
    if var_y < 1e-12:
        return 0.0
    resid = [a - b for b, a in zip(y, pred)]
    mr = sum(resid) / len(resid)
    var_r = sum((r - mr) ** 2 for r in resid) / len(resid)
    return round(max(0.0, 1.0 - var_r / var_y), 4)
