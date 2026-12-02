# envforge

**把搜索环境编译到本地** —— 让长时程深度研究智能体在零外部依赖下做强化学习训练与评测。

[![CI](https://github.com/huzjie/envforge/actions/workflows/ci.yml/badge.svg)](https://github.com/huzjie/envforge/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Deps](https://img.shields.io/badge/dependencies-none-brightgreen)](pyproject.toml)

> 📖 **技术拆解长文：[INTRO.md](INTRO.md)** —— 7 个真正会踩的坑（时点泄漏 / 中文分词 / 分段 / rubric 归零 / 选句 / 课程卡死 / 成本负收益）+ 3 个可复用模板 + 完整复现路径。

---

## 它解决什么问题

深度研究智能体的 RL 训练需要「可检索的搜索环境」。用商业搜索 API 会撞上四堵墙：

| 约束 | 真实 API | envforge |
|---|---|---|
| 一次训练跑（960 万次查询）| **$4800** | **$36.72**（含 $17.52 建环境）|
| 耗时 | 496000 小时（≈56 年）| 2133 小时（≈89 天）|
| 限流 | 有，长时程 rollout 被掐断 | 可配置（默认无）|
| 可复现 | 否（网页天天变）| 是（快照 + seed + as_of）|

envforge 做的不是「缓存搜索结果」，而是把语料**编译成一个可检索、可时点过滤、可注入故障的本地网页**，
然后提供问题合成、评分标准、研究 harness、奖励与 GRPO、评测与成本核算的全套积木。

## 30 秒跑通

```bash
pip install -e .                # 无任何第三方依赖
python -m envforge doctor       # 10 项自检，应输出 10/10
python -m envforge bench        # 四项基准
python -m envforge serve --port 8080
```

`doctor` 的实际输出：

```
状态 | 检查项          | 详情
-----+-----------------+--------------------------------
PASS | 配置可解析      | corpus.dir=data/corpus
PASS | 语料可装载      | 12 docs / 24 chunks
PASS | BM25 检索可用   | top1=星桥 XQ-900 加速卡规格与
PASS | 时点过滤无泄漏  | as_of=2026-09-01 命中 2 条
PASS | 模拟 SERP 可用  | 8 条结果
PASS | 抓取可用        | 314 字符
PASS | 问题合成可用    | 20 题 / 跳数 {'1': 12, '2': 6, '3': 2}
PASS | rubric 判分可用 | 满分自测 coverage=1.0
PASS | 问题校验通过    | pass_rate=1.0
PASS | 智能体可跑      | 2 次调用 / 36 字符答案

10/10 项通过
```

## 实测数字

| 指标 | 值 | 复现命令 |
|---|---|---|
| 检索 recall@5 / MRR | 1.00 / 1.00（24 chunk）| `python -m envforge bench` |
| 索引规模 / 建索引 / 单查询 | 1360 chunk / 36.6 ms / 1.27 ms | 同上 |
| 奖励曲线单调性 | 覆盖率 0.525 → 0.967（skill 0.1→1.0）| 同上 |
| pass@1 随能力 | 0.15 → 0.90 | 同上 |
| 模拟-真实掉分 | 0.967 → 0.842（−12.9%）| `examples/12_sim2real.py` |
| 单测 | 281 个全过 | `python tests/run_all.py` |
| 示例 | 14 个全可运行 | `python examples/xx.py` |

## 架构

```
corpus ──► index ──► web ──► questions ──► agents ──► rl ──► eval
装载清洗    BM25      SERP    出题+rubric    工具循环    奖励    指标
分段去重    时点过滤   故障漂移  三重校验       预算轨迹    GRPO   成本
```

严格单向依赖，底层不 import 上层。可以只装 `corpus + index` 当纯检索库用。

| 模块 | 职责 | 关键文件 |
|---|---|---|
| `corpus` | 装载、清洗、标题感知分段、SimHash 去近重 | [chunker.py](envforge/corpus/chunker.py) |
| `index` | BM25（中文 bigram）、摘要、快照、分数拆解 | [inverted.py](envforge/index/inverted.py) |
| `web` | SERP 模拟、时点时钟、故障注入、内容漂移 | [simulator.py](envforge/web/simulator.py) |
| `questions` | 事实抽取、单/多/三跳出题、rubric、可达性校验 | [generator.py](envforge/questions/generator.py) |
| `agents` | 三工具协议、预算、轨迹、启发式与 mock 策略 | [loop.py](envforge/agents/loop.py) |
| `rl` | rubric 奖励、GRPO 优势、课程、经验缓冲 | [reward.py](envforge/rl/reward.py) |
| `eval` | 套件、指标、报告、模拟-真实差距 | [sim2real.py](envforge/eval/sim2real.py) |
| `server` | 标准库 HTTP，OpenAI 风格端点 | [http.py](envforge/server/http.py) |

## 三件值得单独说的事

### 1. 时点过滤必须在打分之前

```python
vis = self._visible(as_of)          # 先剔掉 published > as_of
n_docs = len(vis)                   # df 与 N 都按可见集合重算
```

先取 top-k 再过滤，k 个名额会被未来文档占满 —— 本地测试全绿，训练时策略「未卜先知」。
这是离线环境最隐蔽的 bug。详见 [docs/05](docs/05-temporal-filtering.md)。

### 2. 问题里不能出现来源标题

早期版本问句写成「在《星桥 XQ-900 加速卡规格与能效》中……」，等于把 gold doc 标题写进 query，
BM25 必然命中，`recall@5` 假性 1.0，训练毫无难度。现在统一用实体名当锚点：

```
关于「XQ-900」，首月晶圆良率 多少，第三个月提升到 多少，第六个月稳定在 多少？
```

### 3. 奖励必须归一化

```
total = (1.0·coverage + 0.2·citation + 0.05·efficiency) / 1.25 − penalty
```

不归一化的话，把 `coverage_weight` 从 1.0 调到 2.0，总分变成 0-2.25，
GRPO 的组内标准化直接把它吃掉 —— 你会以为「权重没用」。

## 用自己的语料

```markdown
---
title: 星桥 XQ-900 加速卡规格与能效
published: 2026-03-10     # 决定时点可见性，别漏
source: docs              # 影响 authority 先验
authority: 0.9
---
# 正文……
```

```bash
python -m envforge --config configs/default.yaml build-index --out artifacts/index
python -m envforge --config configs/default.yaml gen-questions --out artifacts/q.jsonl
```

完整步骤见 [recipes/01-build-from-your-docs.md](recipes/01-build-from-your-docs.md)。

## 接自己的模型

```python
class MyPolicy:
    def reset(self, question): ...
    def decide(self, state): return {"tool": "search", "args": {"query": ...}}
```

配套 system prompt 在 [prompts/agent_system.md](prompts/agent_system.md)，示例见
[recipes/05-add-llm-policy.md](recipes/05-add-llm-policy.md)。

## 目录

```
envforge/          核心包（10 个子模块，62 个文件）
configs/           12 份配置预设
prompts/           8 份提示词模板
recipes/           7 份实操配方
examples/          14 个可运行示例
tests/             41 个测试文件 / 281 个用例
docs/              33 篇文档（含 4 篇 ADR）
deploy/            Docker / K8s / Helm / systemd / nginx
data/corpus/       12 篇教学示意语料（虚构实体）
```

## 文档

从 [docs/index.md](docs/index.md) 开始。按目标找：

- 想懂原理 → [总览](docs/00-overview.md) → [架构](docs/01-architecture.md) → [BM25](docs/04-bm25.md)
- 想用起来 → [语料流水线](docs/02-corpus-pipeline.md) → [CLI](docs/21-cli.md) → [配置](docs/22-config-reference.md)
- 想训练 → [奖励设计](docs/14-reward-design.md) → [GRPO](docs/15-grpo.md) → [课程](docs/16-curriculum.md)
- 想上线 → [模拟-真实差距](docs/18-sim2real.md) → [成本模型](docs/19-cost-model.md)

## 边界

**不做**：网页爬取、模型训练循环、语义判分、多模态。
**只做**：把文档变成训练环境，以及围绕它的出题、判分、harness、评测、成本核算。

## License

MIT © 2026 envforge contributors
