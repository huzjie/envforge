# 可复现性

## 四个必须固定的东西

| 项 | 在哪 | 不固定的后果 |
|---|---|---|
| 语料快照 | `IndexStore` + `checksum` | 换语料后结果不可比 |
| 随机种子 | 所有 `utils.rng.seeded()` | 干扰项位置、故障、出题乱序都变 |
| 环境时点 | `web.as_of` | 可见文档集合变 |
| 策略温度 | 策略配置 | 采样方差变 |

## 校验

```python
store.verify("default")     # checksum + n_chunks 双校验
```

`manifest.json` 里存 `checksum = hash(sorted(chunk_ids))`。语料变一条，checksum 就变。

## 已知的不可复现点

1. **`time.perf_counter()`**：`ToolCall.latency_s` 里的真实墙钟时间每次不同。
   它只用于诊断，不参与任何判分或奖励。
2. **dict 迭代顺序**：Python 3.7+ 插入序稳定，但如果你手动 `set` 后转 list，顺序会随 hash 种子变。
   本项目所有影响结果的集合都显式 `sorted()`。
3. **浮点累加顺序**：BM25 的 `Σ idf·tf_norm` 在 term 顺序不同时会有 1e-15 级差异。
   `tokenize_query` 保序去重，保证同一 query 的 term 顺序固定。

## 复现一次历史实验

```bash
# 1. 恢复语料快照
git checkout <commit> -- data/corpus

# 2. 用当时的配置
python -m envforge --config configs/training.yaml eval --out /tmp/repro.md

# 3. 比对 checksum
python -c "from envforge.index.store import IndexStore; print(IndexStore('artifacts/index').manifest('default'))"
```

## 一条经验

**把 seed 写进配置文件，不要写进代码默认值。**
代码默认值改了不会有人注意，配置文件改了 diff 里一眼能看到。
这也是 `configs/ci.yaml` 把所有 seed 都钉死的原因。
