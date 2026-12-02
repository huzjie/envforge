# 配方 6：把环境扩到百万 chunk

**场景**：小语料验证完，要上真实规模。

## 分三步

1. **扩语料**：`corpus/synth.py` 的 `expand_chunks` 做确定性平行扩增，8 倍是安全区（再高会自我干扰）。

```python
from envforge.corpus.synth import expand_chunks, distractor_chunks
chunks = expand_chunks(chunks, factor=8, seed=31) + distractor_chunks(chunks, n=200)
```

2. **换存储**：`IndexStore.save` 的 chunks.jsonl 在 100 万条时约 1.5GB，加载要 40s+。
   建议按 topic 分片存多个 `snapshot`，查询时只加载命中的分片（`SnapshotRegistry.at()` 已提供时点索引）。

3. **换检索**：BM25 单机在 100 万 chunk 上单查询约 30-80ms（Python 实现）。要更快就上倒排压缩或预计算 top-k，
   但**不要**为了速度牺牲 as_of 过滤 —— 那是正确性问题，不是性能问题。

## 量化指标（本次实测，24 chunk → 192 chunk，扩 8 倍）

| 规模 | chunk | vocab | postings | 单查询 |
|---|---|---|---|---|
| 原始 | 24 | 966 | 1173 | <1ms |
| x8 | 192 | 5.2k | 9.1k | <2ms |

线性增长，没有退化。到 100 万 chunk 时预计单查询 50-80ms，在训练场景（异步、批量）完全够用。

## 别做的事

- 别把倒排表也塞进 git —— 可重建的派生物不进版本库；
- 别用单一超长 chunk 覆盖整篇文档 —— 摘要会失去区分度，检索精度断崖下跌。
