# 配方 7：检索不准时怎么定位

**症状**：问题明明在语料里，`index.search` 前 10 条就是没有 gold 文档。

## 四步定位

```python
# 1. 看分数拆解：是哪个 term 没贡献
hits = index.search(q, top_k=10)
print([(h.chunk_id, h.score) for h in hits])
print(index.explain(q, hits[0].chunk_id))

# 2. 看分词结果：中文 bigram 有没有切断术语
from envforge.index.tokenizer import tokenize_query
print(tokenize_query(q))

# 3. 看 gold chunk 是否被时点过滤掉
print([c.published for c in index.by_url(gold_url)])   # 是否 > as_of

# 4. 看 chunk 是否被去重合并
from envforge.corpus.dedupe import cluster
print(cluster(index.chunks(), 3)[:3])
```

## 常见原因与修法

| 现象 | 原因 | 修法 |
|---|---|---|
| 查询词一半是停用词 | 问句太长 | 先 `_split` 拆子查询，再检索 |
| gold 在第 11 位 | 干扰项太像 | 降 `web.distractors` 或提 `index.k1` |
| 分数全是 0 | 分词后无交集 | 检查是否全半角/繁简混用 |
| 长文档压过短文档 | `b` 太小 | `b` 调到 0.75-0.85 |
| 术语被切碎 | bigram 边界 | 在 query 里保留完整术语（别加空格） |

## 一个反直觉的经验

**提高 BM25 精度最有效的办法不是调 k1/b，而是改 chunk 边界。**
把「指标名 + 数值」留在同一个 chunk 里，比任何参数调优都管用。
分段时优先在「小标题」处切，而不是按固定字数切 —— 这也是本项目 `chunker.py` 用标题感知分段的原因。
