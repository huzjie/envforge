# 更新日志

## 1.0.0 — 2026-12-02

首个完整版本。

### 核心

- **corpus**：Markdown/TXT/JSONL 装载（front matter）、样板清洗、跨文档模板去噪、
  标题感知分段（overlap 保证句子完整）、SimHash64 近重去重
- **index**：BM25（k1/b 可调）、中文 bigram 分词、**打分前时点过滤**、
  摘要按命中句扩展、分数拆解 `explain`、JSONL 落盘 + checksum 校验、快照链
- **web**：SERP 模拟（摘要/同题材干扰/位置抖动/authority 重排）、
  确定性故障注入（429/504/402/404 + 30 s 超时成本）、内容漂移（数字扰动）、轨迹回放
- **questions**：数值+单位锚定的事实抽取、单/多/三跳合成、rubric 生成、
  三重校验（无泄漏 / 可达 / rubric 自洽）、难度估计、按跳数分层取样
- **agents**：三工具协议（search/fetch/finish）、三重预算、观察截断、
  非法动作记账、轨迹与失败归因、启发式与 mock 能力策略
- **rl**：归一化奖励（覆盖率/引用/效率 − 步数惩罚）、GRPO 组内标准化 + clip、
  课程三阶段（从最高已解锁阶段取题 + 阶段内轮转）、经验缓冲去重
- **eval**：套件（检索/表现/成本）、无偏 pass@k、95% CI、Markdown 报告、
  模拟-真实差距量化
- **observability**：成本模型（单次 rollout 与一次训练跑两种口径 + 回本点）、
  指标注册表、JSONL journal
- **server**：标准库 HTTP，`/health /v1/search /v1/fetch /v1/stats /v1/advance /metrics`

### 质量

- 281 个单测全过（`python tests/run_all.py`）
- 14 个示例全可运行
- `doctor` 10/10
- 33 篇文档，28 条相对链接 0 断链

### 已知限制

- 只支持纯文本，表格类文档需预处理
- 中文 bigram 对英文无效（英文无 stemming）
- 语义召回弱于向量方案（见 ADR-0002）
