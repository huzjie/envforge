# CLI

```bash
python -m envforge [--config configs/default.yaml] [--log debug] <command>
```

## 命令

| 命令 | 作用 | 典型用法 |
|---|---|---|
| `doctor` | 10 项环境自检 | 交付前 / CI |
| `build-index` | 建索引 + 快照 | 语料变更后 |
| `gen-questions` | 生成问题集 | 数据集准备 |
| `run` | 跑单题，打印轨迹 | 调策略 |
| `eval` | 跑评测，出 Markdown | 回归 |
| `bench` | 四项基准 | 性能/成本 |
| `serve` | 起 HTTP 服务 | 联调 |
| `version` | 版本 | — |

## doctor 的 10 项

1. 配置可解析
2. 语料可装载
3. BM25 检索可用
4. **时点过滤无泄漏**（断言无 `published > as_of` 的命中）
5. 模拟 SERP 可用
6. 抓取可用
7. 问题合成可用
8. rubric 判分可用（满分自测）
9. 问题校验通过（pass_rate ≥ 0.9）
10. 智能体可跑（finished 且有答案）

任何一项失败返回码非 0，可直接挂到 CI。

## 输出示例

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

## run 的输出

```bash
python -m envforge run --qid q0002
```

打印问题、每步工具调用（tool / ok / n / args）、答案、rubric 命中情况、环境账本。
调策略时最常用的命令 —— 比看评测汇总直观得多。
