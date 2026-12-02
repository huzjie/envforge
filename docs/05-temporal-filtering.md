# 时点过滤：别让模型看到未来

## 为什么必须做

深度研究的答案会随时间变化。「沧澜数据二期部署多少张卡」在 2026-09 之前根本不存在答案。
如果训练环境里有 2026-10 的公告，模型学到的是「查一下就知道」，而不是「找不到就说找不到」。

更糟的是评测：as_of 没对齐的评测会系统性高估，而且高估得很难发现 —— 分数就是好看。

## 实现

`SimClock` 持有 `current`，`BM25Index.search(..., as_of=...)` 在打分前过滤：

```python
from envforge.web.clock import SimClock
env = SearchEnvironment(chunks, clock=SimClock("2026-09-15"))
env.search("沧澜数据二期 部署 加速卡")   # 二期公告（2026-10-11）不可见
```

## 三个必须同时对齐的地方

1. **索引查询**：`search(as_of=...)`
2. **问题生成**：`GenConfig.as_of`，别用未来文档出题
3. **评测**：`ResearchQuestion.as_of` 跟着环境走

只要有一处没对齐，泄漏就会发生。`verify_batch` 只校验「可达性」，不校验时点一致性 ——
时点一致性靠 `doctor` 的第 4 项检查（找 `published > as_of` 的命中）。

## 快照链

```python
from envforge.index.versioning import SnapshotRegistry
reg = SnapshotRegistry("artifacts/snapshots.json")
reg.add("2026-09-01", n_chunks=18, n_docs=10, checksum="abc")
reg.add("2026-12-01", n_chunks=24, n_docs=12, checksum="def", notes="二期投产后")
reg.at("2026-10-15").snapshot_id    # 'snap-0001'
reg.diff("snap-0001", "snap-0002")  # {'delta_chunks': 6, ..., 'days': 90}
```

有了快照链才能回答「这条轨迹当时看到的环境长什么样」，这是实验可复现的前提。

## 常见错误

| 错误 | 后果 |
|---|---|
| 只过滤 SERP，不过滤 fetch | 直接按 URL 抓取仍能拿到未来内容 |
| 用系统时间当 as_of | 跑批时结果不可复现 |
| 快照日期用「今天」 | 昨天的实验今天复现不出来 |

## 一个例外

`fetch` 拿到的是 URL 下所有 chunk 的拼接。如果同一 URL 有多个版本（漂移后），
`fetch` 只返回 `published <= as_of` 的那些。这是 `SearchEnvironment.fetch` 里那行
`visible = [c for c in rows if c.published <= self.clock.as_of] or rows` 的作用。
