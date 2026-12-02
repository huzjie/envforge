# 分段策略：精度的一半在这里

## 为什么标题感知

按固定字数硬切会把「指标名」和「数值」分到两个 chunk 里，SERP 摘要只能显示其中一个，
模型以为「这页没答案」→ 抓全文 → 上下文被撑爆 → 长时程训练崩。

所以 `chunker.py` 的顺序是：**先切小标题，再在 section 内按段落贪心累积**。

## 参数怎么定

| 参数 | 默认 | 调法 |
|---|---|---|
| `max_chars` | 1200 | 事实密集（参数表/规格书）800-1000；叙述性 1500-2000 |
| `overlap` | 80 | 答案常跨段时给 80-150；纯问答语料可给 0 |
| `min_chars` | 80 | 太短会产生大量碎片，抬高 vocab 却降精度 |

## overlap 的真实作用

不是「让模型看到更多」，而是**保证任一 chunk 里都有完整句子**。
BM25 是词面匹配，一句话被切断后两半的 token 都不完整，两边都检索不到。

实测：`overlap=0` 时跨段问题的 recall@5 掉约 8 个百分点（在 1360 chunk 的扩增语料上）。

## 超长段落

单段超过 `2*max_chars` 时按句子硬切（`_hard_split`），保证不出现「一个 chunk 吃掉整篇」的情况。

## 标题重复的坑

如果文档的 H1 和 front matter 的 title 一样，H1 不该再作为 section 名，否则 SERP 会显示
「星桥 XQ-900 加速卡规格与能效 · 星桥 XQ-900 加速卡规格与能效」—— 占掉一半摘要宽度还不带信息。

`_sections(text, doc_title)` 已经处理了这一点。

## 自检

```python
from envforge.corpus import build_corpus
chunks, _ = build_corpus("data/corpus")
for c in chunks:
    assert len(c.text) <= 1260, (c.chunk_id, len(c.text))
    assert c.section != c.title, "标题重复，SERP 会被浪费"
```

## 一个反直觉的结论

**提高检索精度最有效的动作是改 chunk 边界，不是调 k1/b。**
把「指标名 + 数值 + 单位」留在同一段里，收益远大于任何参数微调。
