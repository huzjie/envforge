# 配置参考

所有字段都有默认值（`envforge/config.py::DEFAULTS`），配置文件只需写要改的部分。

## corpus

| 字段 | 默认 | 说明 |
|---|---|---|
| `dir` | `data/corpus` | 语料目录 |
| `min_chars` | 80 | chunk 最短长度 |
| `max_chars` | 1200 | chunk 最长长度（硬上限约 1.05×）|
| `overlap` | 80 | 相邻 chunk 重叠字符 |
| `dedupe_threshold` | 3 | SimHash 汉明距离阈值 |

## index

| 字段 | 默认 | 说明 |
|---|---|---|
| `k1` | 1.2 | 词频饱和参数 |
| `b` | 0.75 | 长度归一强度 |
| `top_k` | 10 | 默认返回条数 |

## web

| 字段 | 默认 | 说明 |
|---|---|---|
| `as_of` | 2026-12-01 | 环境时点 |
| `snippet_width` | 240 | 摘要长度 |
| `distractors` | 3 | 干扰项数量 |
| `fault_rate` | 0.0 | 故障率（拆成 1/3 限流 + 1/3 超时 + 1/3 付费墙 + 1/6 404）|
| `latency_ms` | 8 | 预留 |
| `seed` | 7 | 抖动/故障种子 |

## questions

| 字段 | 默认 | 说明 |
|---|---|---|
| `n` | 20 | 生成题数 |
| `max_hops` | 3 | 最大跳数 |
| `as_of` | 2026-12-01 | 出题时点（必须与 web.as_of 一致）|
| `seed` | 11 | 打乱种子 |

## agent

| 字段 | 默认 | 说明 |
|---|---|---|
| `max_tool_calls` | 150 | 工具调用预算 |
| `max_tokens` | 128000 | 上下文预算 |
| `max_seconds` | 600 | 时长预算 |
| `strategy` | `plan_then_search` | `single_shot` / `greedy_fetch` / `plan_then_search` |
| `skill` | 0.7 | 仅 `strategy=mock` 时生效 |

## rl

| 字段 | 默认 | 说明 |
|---|---|---|
| `group_size` | 8 | 每题采样数 |
| `coverage_weight` | 1.0 | 覆盖率权重 |
| `citation_weight` | 0.2 | 引用权重 |
| `efficiency_weight` | 0.05 | 效率权重 |
| `step_penalty` | 0.002 | 每次工具调用的扣分 |
| `clip` | 2.5 | 优势裁剪 |

## cost

| 字段 | 默认 | 说明 |
|---|---|---|
| `live_search_usd` | 0.0005 | 真实搜索单次成本 |
| `live_search_latency_s` | 186 | 真实搜索单次延迟 |
| `sim_search_usd` | 0.000002 | 本地搜索单次成本 |
| `sim_search_latency_s` | 0.8 | 本地搜索单次延迟 |

## 预设

| 文件 | 用途 |
|---|---|
| `configs/default.yaml` | 日常开发 |
| `configs/smoke.yaml` | 冒烟（5 题、单跳）|
| `configs/training.yaml` | 训练档（故障 8%、6 干扰、128K）|
| `configs/short_context.yaml` | 消融：8K 上下文 |
| `configs/adversarial.yaml` | 对抗评测（故障 15%、8 干扰、时点前移）|
| `configs/clean_eval.yaml` | 干净基线 |
| `configs/no_distractor.yaml` | 消融：零干扰 |
| `configs/ci.yaml` | CI（固定 seed、8 题）|
| `configs/zh_only.yaml` | 纯中文语料 |
| `configs/scale_x8.yaml` | 规模压测 |
| `configs/high_fault.yaml` | 故障 30% |
| `configs/low_budget.yaml` | 12 次调用预算 |

## 坑

- YAML 不允许 tab 缩进，会直接 `ConfigError`
- `as_of` 必须写成 `YYYY-MM-DD` 字符串，写成 `2026-12-01` 会被解析成日期对象吗？不会 ——
  但写成 `2026/12/01` 会让你在字符串比较时得到诡异结果
- `web.as_of` 与 `questions.as_of` 不一致会导致「问题需要未来文档」，`reachable` 校验会拦下来
