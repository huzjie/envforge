# 贡献指南

## 环境

Python 3.10+，零第三方依赖。不需要虚拟环境也能跑，但建议用。

```bash
git clone https://github.com/huzjie/envforge.git
cd envforge
python tests/run_all.py
python -m envforge doctor
```

## 提交前必须跑

```bash
python tests/run_all.py        # 281 个用例
python -m envforge doctor      # 10 项
python scripts/check_docs.py   # 相对链接
```

三个都过再提 PR。CI 会跑同样的命令。

## 代码规范

- 只用标准库。引入第三方依赖需要通过 ADR 讨论 —— 会破坏「零依赖」这一核心卖点
- 所有随机必须走 `envforge.utils.rng.seeded()`，禁止裸 `random`
- 新增影响结果的集合遍历必须显式 `sorted()`（否则 hash 种子变了结果就变）
- 公共函数写类型注解，内部函数可省略
- 注释解释「为什么」，不解释「是什么」

## 加一个模块的检查清单

1. 在 `envforge/<mod>/__init__.py` 导出公共 API
2. 写 `tests/test_<mod>.py`，至少覆盖：正常路径、空输入、边界值
3. 在 `docs/` 加一篇（或补充已有篇），并从 `docs/index.md` 链过去
4. 如果改了 CLI 行为，更新 `docs/21-cli.md`
5. 如果加了配置项，更新 `DEFAULTS` 与 `docs/22-config-reference.md`

## 提交信息

```
<模块>: <一句话说明>

可选的多行解释，说清「为什么这么改」。
```

例：`web: 超时分支补 30 秒虚拟延迟`

## 报告 bug

请附：
1. `python -m envforge doctor` 输出
2. 最小复现（尽量 10 行内）
3. 期望 vs 实际

「检索不准」这类问题请附 `index.explain()` 的输出 —— 没有它很难定位是分词、时点还是 chunk 边界的问题。
