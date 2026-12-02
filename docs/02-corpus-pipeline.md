# 语料流水线

## 五步

```
load_documents   → clean_text        → strip_repeated_lines → chunk_documents → dedupe_chunks
（读文件+元数据）   （去样板+归一空白）   （跨文档去模板噪声）    （标题感知分段）    （SimHash 去近重）
```

## 1. 装载

支持 `.md` / `.txt` / `.jsonl`。Markdown 可选 front matter：

```markdown
---
title: 星桥 XQ-900 加速卡规格与能效
published: 2026-03-10     # 决定时点可见性，别漏
source: docs              # 影响 authority 先验
authority: 0.9            # 同分排序的 tiebreaker
url: https://sim.local/xingqiao/xq900-spec
---
```

没有 front matter 时：`# 一级标题` 当 title，文件名里的 `YYYY-MM-DD` 当 published，默认 `2026-06-01`。

> **published 是最容易被忽略的字段**。不写它，时点过滤形同虚设，训练时模型能从未来文档里抄答案。

## 2. 清洗

- 去零宽字符（`\u200b-\u200f` 等）—— 它们会让 token 化出现幽灵词
- NFKC 归一（全角转半角），否则 `１.１８` 和 `1.18` 是两个词
- 按整行匹配删样板：`版权所有`、`上一篇/下一篇`、`扫码关注`、纯分隔线
- `clean_text` 是**幂等**的：`clean(clean(x)) == clean(x)`

## 3. 跨文档去模板噪声

转载站点的正文常带同一段模板。`strip_repeated_lines` 统计「出现在 ≥3 篇文档里的长行（≥24 字符）」并全局删除。
只删长行，避免误删「结论」这类短标题。

## 4. 分段

见 [分段策略](03-chunking.md)。默认 `max_chars=1200, overlap=80, min_chars=80`。

## 5. 去近重

SimHash64 + 汉明距离 ≤ 3 判为同源，保留 authority 最高的那份，其余记 `dup_of`。
实测本仓库 12 篇语料的去重率为 0（都是原创内容），但换成「多站转载的公告」会到 30% 以上。

## 统计口径

```python
from envforge.corpus import build_corpus
chunks, stats = build_corpus("data/corpus")
print(stats.to_dict())
# {'n_docs': 12, 'n_chunks': 24, 'chars': 2566, 'mean_chunk_chars': 106.9,
#  'dup_rate': 0.0, 'chunks_by_source': {'gov': 1, 'paper': 5, 'docs': 7, ...},
#  'date_range': ['2026-01-20', '2026-11-06']}
```

注意 `n_docs=12` 但 `n_chunks=24`：一篇文档按小标题切成多段，这是正常的，别误以为重复了。
