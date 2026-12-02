# 配方 1：用自己的文档建一个搜索环境

**场景**：手里有一批内部文档（Markdown / 纯文本），想给团队做一个「离线可检索」的研究环境。

## 步骤

1. 把文档放进一个目录，建议加 front matter（可选）：

```markdown
---
title: 星桥 XQ-900 加速卡规格与能效
published: 2026-03-10
source: docs
authority: 0.9
url: https://sim.local/xingqiao/xq900-spec
---
```

2. 建索引：

```bash
python -m envforge --config configs/default.yaml build-index --out artifacts/index
```

3. 验证检索：

```python
from envforge.pipeline import build_index
from envforge.config import load_config

cfg = load_config("configs/default.yaml")
chunks, index, stats = build_index(cfg)
print(stats.to_dict())
for h in index.search("单卡功耗", top_k=5):
    print(h.score, h.chunk.title, h.chunk.section)
```

## 三个必须调的参数

| 参数 | 作用 | 调法 |
|---|---|---|
| `corpus.max_chars` | 单 chunk 上限 | 事实密集放 800-1200，叙述性放 1500+ |
| `corpus.overlap` | 相邻 chunk 重叠长度 | 答案常跨段时给 80-150 |
| `index.b` | 长度归一强度 | 长文档多时降到 0.5，短问答多时升到 0.85 |

## 常见坑

- **不写 published**：时点过滤会失效，训练时模型能看到「未来」的文档。
- **chunk 太大**：一个 chunk 里塞 5 个事实，SERP 摘要只能显示 1 个，模型以为没答案。
- **authority 全填 1.0**：同分排序退化成按 chunk_id，评测不可复现。
