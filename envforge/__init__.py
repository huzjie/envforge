"""envforge - 离线检索环境编译器（Offline Search Environment Compiler）。

把一批文档编译成一个可检索、可时点过滤、可注入故障的「本地网页」，
供长时程深度研究智能体做强化学习训练与评测，无需外部搜索 API。

核心分层：
    corpus     文档装载 / 清洗 / 分段 / 去近重
    index      BM25 倒排索引 / 摘要片段 / 快照版本
    web        模拟 SERP / 抓取器 / 时点时钟 / 内容漂移 / 故障注入
    questions  种子问题 / 多跳问题合成 / rubric 生成 / 可达性校验
    agents     工具协议 / 研究循环 / 启发式策略 / trace
    rl         rubric 奖励 / GRPO 优势 / 课程 / 缓冲
    eval       评测套件 / 指标 / 报告 / 模拟-真实差距
    server     标准库 HTTP 服务（/v1/search /v1/fetch）
"""
from __future__ import annotations

__version__ = "1.0.0"
__all__ = [
    "types",
    "errors",
    "config",
    "logging",
]
