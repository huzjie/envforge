# 把搜索环境编译到本地：envforge 的技术拆解

> 深度研究智能体（Deep Research Agent）做 RL 训练，最贵的不是 GPU，是**搜索引擎**。
> 这篇文章拆的是：怎么用零依赖的纯 Python，把一堆文档编译成一个「可检索、可时点过滤、可注入故障、可复现」的本地搜索环境，
> 以及里面 7 个真正会踩坑的地方和对应解法。

代码全部可跑，`pip install -e .` → `python -m envforge doctor` → 10/10 通过。
242 个文件、138 个 py、281 个单测、14 个可运行示例。

---

## 一、为什么「搜索环境」可以被编译

先说清一个前提：深度研究智能体的 rollout 不是一次问答，是**几十到上百次工具调用的长时程轨迹**——搜索、读页、判断证据够不够、再搜。这条轨迹要用来训练，就得反复采、反复打分。

用真实搜索 API 做这件事，会同时撞上四堵墙：

| 约束 | 真实 API 的实测账 | 编译器方案 |
|---|---|---|
| 成本 | 960 万次查询 ≈ **$4800** | **$36.72**（含 $17.52 一次建环境）|
| 时间 | 496000 小时（≈56 年）| 2133 小时（≈89 天）|
| 限流 | 有，长 rollout 半路被掐 | 可配（默认无，也可故意开）|
| 可复现 | 网页天天变，昨天的题今天跑不出同样分数 | 快照 + seed + `as_of`，逐位可复现 |

四堵墙的根子是同一个：**你把「环境」放在了别人的服务器上**。

所以关键洞察不是「缓存搜索结果」——缓存解决不了「模型要搜一个没缓存过的查询」。真正的解法是**把语料编译成一台本地网页服务器**，让它具备搜索引擎该有的全部行为：

```
docs/*.md  ──►  清洗 ──►  标题感知分段  ──►  近重复去重  ──►  chunk 集
                                                              │
                                     ┌────────────────────────┘
                                     ▼
                              BM25 倒排索引（时点感知）
                                     │
                     ┌───────────────┼───────────────┐
                     ▼               ▼               ▼
               SERP 模拟        页面抓取        故障注入
            （摘要+干扰+抖动）  （截断+付费墙）  （429/504/402/404）
                     │               │               │
                     └───────────────┴───────────────┘
                                     ▼
                        search(query) / fetch(url) 两个 tool
```

对智能体暴露的接口只有两个：`search(query, top_k)` 和 `fetch(url)`。**接口不变，环境可换**——这是整个设计的第一条约束，也是它能当训练环境用的原因：你的 agent 代码不用为「训练环境」写任何 if-else。

---

## 二、七个真正会踩的坑

这一节是全文的核心。每条都是「先写错、跑出来不对、再改对」的顺序，附可复用结论。

### 坑 1：时点过滤放在打分之后 = 未来泄漏

这是离线环境最隐蔽的一类 bug。你的语料里有 2026-11 的文档，题目问的是「截至 2026-09 的情况」。如果你先按全量语料打分、取 top-10、再从结果里剔除「发布日期晚于 as_of」的，会得到两个后果：

1. **top-k 被掏空**——本来排第 1、2 的都被剔了，返回 8 条，模型以为「证据就这么多」；
2. **idf 被未来污染**——`df` 按全量算，「2026-09 还很罕见」的词因为未来文档多了而 idf 变低，排序整体偏移。

正确做法：**过滤发生在打分之前，且 `df` 与 `N` 都按「当次可见集合」重算**。

```python
def search(self, query, top_k=10, as_of=None, min_score=0.0):
    terms = tokenize_query(query)
    # ① 先筛可见集合
    vis = self._visible(as_of) if as_of else self._chunks
    if not vis:
        return []
    n_docs = len(vis)                        # ② N 用可见数
    dl = {cid: self._len[cid] for cid in vis if cid in self._len}
    avgdl = sum(dl.values()) / len(dl)       # ③ avgdl 也用可见集合
    scores = defaultdict(float)
    for term in terms:
        hits = {cid: f for cid, f in self._postings.get(term, {}).items() if cid in vis}
        if not hits:
            continue
        idf = self.idf(term, n_docs, len(hits))   # ④ df 用可见 hits 数
        ...
```

**可复用结论**：任何「带时间维度的检索」，过滤条件必须进到打分函数的内部，而不是包在外面。判据很简单——如果你的过滤是一层 list comprehension 包住 `search()` 的返回值，那它一定是错的。

`envforge/index/inverted.py` 里的 `_visible()` 就是这一层，`doctor` 的第 4 项专门测它（`as_of=2026-09-01 → 命中 2 条`，全量是 24 条）。

### 坑 2：中文不用词典分词，用 bigram

中文检索的默认思路是 jieba。但在这个场景里它有三个问题：多一个依赖、领域新词（「光刻机」「液冷」「万卡拓扑」「流式渲染」）词典里没有、分词结果不稳定导致评测不可复现。

改用 **bigram（相邻二字切）**：

```python
def tokenize(text: str) -> List[str]:
    # 拉丁词/数字整体保留，中文按 bigram 切
    ...
    # "光刻机产能" → ["光刻", "刻机", "机产", "产能"]
```

为什么 bigram 够用：

- **单字是噪声，bigram 才是词项**。`光刻机` 在 bigram 下变成 `光刻`+`刻机`，两个都很稀有，idf 天然高；单字 `机` 出现在几十个 chunk 里，idf 接近 0，加进去只稀释信号。
- **零词典**，新词自动成立，领域移植成本为 0。
- **确定性**，同输入同输出，评测可复现。

代价是 postings 膨胀约 1.8×（实测 1173 条 posting / 966 词表 / 24 chunk）。这个代价在本地环境完全可接受——1.27 ms 一次查询。

`envforge/index/tokenizer.py` 还导出了 `tokenize_query()`：查询侧对同一 bigram 做**去重**（`光刻光刻` 只留一份），避免重复词把分数打高。

### 坑 3：按字符切 chunk，句子被腰斩

最初的 chunker 是「每 800 字符切一刀，overlap 100」。跑出来的问题是：证据句经常跨在切口上，`fetch` 回来的片段读不通，rubric 判分也判不准。

改成 **标题感知的两级分段**：

1. **一级**：按 Markdown 标题切 section（`##`/`###`），标题作为 section 名带进 `Chunk.heading`；
2. **二级**：section 内按段落贪心累积到 `target_chars`，**切点只在段落边界**；只有单段超长（> `max_chars`）时才按句末标点硬切。

```python
def _sections(text, doc_title=""):
    # H1 与文档标题重复时，不作 section 名（否则每段 heading 都等于标题）
    ...
```

顺带一个坑：H1 常常就是文档标题，如果不判重，每个 chunk 的 heading 都等于 title，检索时按 heading 加权会变成给全文所有 chunk 加同一个分，等于没加。

**可复用结论**：分段的最小不可分单元应该是**句子**，不是字符。宁可 chunk 长度不齐，也不要切碎语义。

### 坑 4：rubric 关键词放实体名，覆盖率永远 0

这一条把整条奖励曲线从「全 0」救回来的，值得单独写。

rubric 的做法是：从金标文档里抽事实句，把「数值 + 单位」作为必须命中的关键词。一开始的实现是「关键词 = 事实句里所有不重复的实词」，结果 coverage 恒等于 0.0——因为答案里根本不可能出现原文的完整实体名组合（模型会说「约 1.2 万卡」，不会说「星桥 XQ-900 集群约 1.2 万卡」）。

改成**关键词只放数值形态**：

```python
_NUM_RE = re.compile(r"\d[\d,.]*\s*(?:%|％|万|亿|千|百|毫秒|ms|秒|s|小时|h|天|倍|张|个|条|度|℃|W|kW|MW|GB|TB|PB|Gbps|Tbps)?")

def numeric_keywords(sentence: str) -> List[str]:
    """只保留「数值+单位」形态的关键词。实体名不进关键词 —— 那会让覆盖率恒 0。"""
    out = []
    for m in _NUM_RE.finditer(sentence):
        tok = _norm(m.group(0))
        if any(ch.isdigit() for ch in tok):
            out.append(tok)
    return out
```

配合 `_norm()` 做归一（去空格、全角转半角、去千分位逗号），覆盖率从 **0.0 升到 0.97**。

**可复用结论**：自动评分的关键词必须满足两个条件——**答案里必然出现**、**只有答对才出现**。实体名满足后者不满足前者；数值同时满足两者。

### 坑 5：答案抓「第一句带数字的」= 答非所问

覆盖率修好后仍然只有 0.19。查下去发现是 baseline 策略的 `_compose()` 太朴素：从抓到的页面里切句，取第一句含数字的当答案。

问题很明显——第一句带数字的往往是「2025 年该产品线营收增长 37%」这种背景句，跟问的「XQ-900 单卡显存多少」毫无关系。

改成**按提问属性词做句子打分**：

```python
def _compose(question, pages):
    q_terms = set(tokenize(question))          # 中文 bigram + 拉丁词
    best, best_score = "", -1.0
    for sent in candidate_sentences(pages):
        overlap = len(q_terms & set(tokenize(sent)))
        score = overlap / max(1.0, len(sent) ** 0.5)   # 重叠度 / 句长惩罚
        if score > best_score:
            best, best_score = sent, score
    return best
```

除以 `sqrt(len)` 是关键：不惩罚长度的话，最长的句子永远赢（它包含的 bigram 最多）。

覆盖率 0.19 → **0.97**。

**可复用结论**：抽取式答案的选句，用「查询-句子词项重叠 / 长度惩罚」这个组合，比任何启发式规则都稳，且零训练。

### 坑 6：课程学习卡在第一阶段

课程学习（curriculum）的实现是「分三段难度，上一段达标才解锁下一段」。跑 200 轮后发现 `medium` 的进度一直是 0——因为 `next_batch()` 每次都在**全部已解锁**的题里取最简单的那些，`easy` 段题多，永远取不完。

两个修法一起上：

```python
def next_batch(self, questions, n=8):
    # ① 从「最高已解锁阶段」取，而不是全部已解锁
    stages = [s for s in self.stages if s.unlocked]
    cur = stages[-1]
    pool = [q for q in questions if self.stage_of(q) is cur]
    # ② 阶段内用游标轮转，避免永远取前 n 条
    if not pool:
        pool = self.available(questions)
    start = self._cursor.get(cur.name, 0) % max(1, len(pool))
    picked = (pool + pool)[start:start + n]
    self._cursor[cur.name] = start + n
    return picked
```

`maybe_advance()` 也要跳过「已解锁的下一阶段」，否则每轮都返回同一个 `unlocked:medium` 事件。

**可复用结论**：课程学习的两个必备件是「当前阶段优先」+「阶段内轮转」。少任何一个，课程都会退化成「一直做简单题」。

### 坑 7：成本算成负数收益

第一版 `compare()` 给单次 rollout 也算上了建环境成本，结果出现「离线方案 $0.06 vs 线上 $17.52，节省 -99%」这种荒谬结论——因为 $17.52 是**一次性的**，摊到 1 次查询上当然亏。

必须双口径：

```python
def compare(n_queries, include_build_cost=True):
    # 单次 rollout / 小批量：不摊建环境成本
    # 一次完整训练跑：摊上建环境成本
```

实测结论分两段，这才是能拿去做决策的数：

| 口径 | 查询数 | 线上成本 | 本地成本 | 结论 |
|---|---|---|---|---|
| 单次 rollout | 120 | $0.06 | $0.00024 | 省 99.6%（232.5×）|
| 一次训练跑 | 960 万 | $4800 | $36.72 | 省 99.24% |

**回本点 = 35180 次查询**。低于这个数，建环境不划算；高于这个数，闭眼上。做技术选型的时候，这个数比「省 99%」有用得多。

---

## 三、可复用的三个模板

### 模板 A：奖励函数（归一化到 [0,1] 的四项加权）

直接可抄的结构。关键在于**除以权重和**，这样调权重不会让奖励尺度漂移，组内标准化才稳定。

```python
@dataclass
class RewardConfig:
    coverage_weight: float = 1.0      # 唯一真正衡量"答对没有"的信号
    citation_weight: float = 0.2      # 给太高会诱导"多引用"而非"答对"
    efficiency_weight: float = 0.05   # 只用来打破平局
    step_penalty: float = 0.002       # 对"无限搜索"的唯一硬约束
    unfinished_penalty: float = 0.3

def compute_reward(trace, question, cfg=None):
    cfg = cfg or RewardConfig()
    sc = score_answer(trace.answer, question.rubric)

    cov = sc.coverage
    gold = set(question.gold_urls)
    cit = len(gold & set(trace.citations)) / max(1, len(trace.citations)) if trace.citations else 0.0
    eff = max(0.0, 1.0 - trace.tool_calls / cfg.max_tool_calls)

    penalty = cfg.step_penalty * trace.tool_calls + (0 if trace.finished else cfg.unfinished_penalty)

    w_sum = cfg.coverage_weight + cfg.citation_weight + cfg.efficiency_weight
    total = (cfg.coverage_weight * cov + cfg.citation_weight * cit
             + cfg.efficiency_weight * eff) / w_sum        # ← 归一化
    return max(0.0, min(1.0, total - penalty))
```

三个权重怎么定的，其实有依据：

- **coverage 1.0**：唯一「答对即高、答错即低」的信号。
- **citation 0.2**：再高就会出问题——模型发现「多引用几个 URL 就能加分」，于是拼命 cite 而不去答对。这是奖励设计里最经典的 Goodhart 陷阱。
- **efficiency 0.05**：纯粹是 tie-breaker。给 0.5 的话，模型会为了省一步搜索而漏掉关键证据。
- **step_penalty**：没有它，模型会学「一直搜下去」，因为搜索本身不花钱。

### 模板 B：GRPO 优势 + 无偏 pass@k

GRPO 的组内标准化，代码只有 8 行，但 clip 和 explained_variance 的实现有两个细节。

```python
def grpo_advantage(rewards, clip=2.5):
    mean = sum(rewards) / len(rewards)
    std = (sum((v - mean) ** 2 for v in rewards) / len(rewards)) ** 0.5
    if std < 1e-8:
        return [0.0] * len(rewards)          # 全同分 → 无优势，别除零
    return [max(-clip, min(clip, (v - mean) / (std + 1e-8))) for v in rewards]
```

为什么用组内均值而不是 critic：离线环境里奖励方差主要来自**题目难度**，同题多采样天然消掉难度偏置——这正是 GRPO 能省掉 value model 的原因。

**`explained_variance` 必须用残差的方差，不是均方**：

```python
# 错：Var(y-pred) 写成 mean((y-pred)^2) → 恒定偏置被算成巨大误差 → EV 恒 0
# 对：
resid = [a - b for b, a in zip(y, pred)]
mr = sum(resid) / len(resid)
var_r = sum((r - mr) ** 2 for r in resid) / len(resid)
ev = 1.0 - var_r / var_y
```

**无偏 pass@k**（这个公式我第一次写错了区间，c=0 时算出 0.667，c=2 时算出负数）：

```python
def pass_at_k(n, c, k):
    """n 个样本里 c 个正确，无偏估计「k 次采样至少一次正确」的概率。"""
    if c == 0: return 0.0
    if n - c < k: return 1.0
    num = den = 1.0
    for i in range(k):
        num *= (n - c - i)     # ← 从 n-c 往下乘 k 个
        den *= (n - i)         # ← 从 n 往下乘 k 个
    return max(0.0, min(1.0, 1.0 - num / den))
```

### 模板 C：确定性故障注入（同 seed 同结果）

训练环境里的故障必须**可复现**，否则「这次跑 0.84，上次跑 0.91」你永远不知道是策略变了还是故障随机了。

做法：不用 `random`，用 `fnv1a(seed : kind : tick)` 算出 [0,1) 的伪随机数。

```python
def _u01(self, key):
    h = fnv1a(f"{self.cfg.seed}:{key}:{self.tick}", 32)
    return (h % 1_000_000) / 1_000_000.0

def check(self, kind, key):
    self.tick += 1
    u = self._u01(key)
    if u < cfg.p_rate_limit: return "rate_limit"    # 429
    if u < cfg.p_rate_limit + cfg.p_timeout: return "timeout"  # 504 + 30s 虚拟延迟
    if u < ...: return "paywall"                     # 402 付费墙
    if u < ...: return "notfound"                    # 404
    return None
```

为什么值得把故障做进训练而不只是评测：真实搜索 API 的失败模式是**可学习的**——限流让你学会缩短查询数，付费墙让你学会换源，超时让你学会重试而不是重写问题。只在评测时注入，策略学不到「环境不可靠」这件事。

`fnv1a` 三十行、零依赖，`envforge/utils/hashing.py` 里还有 `simhash64`（近重复检测用）。

---

## 四、模拟-真实差距怎么量

「离线环境训出来的策略，搬到真实网页还管用吗」——这个问题必须用数字回答，否则整个方案就是自说自话。

`envforge/eval/sim2real.py` 的做法是构造一个**脏环境**：12% 故障率 + 8 条同题材干扰项 + 30 天内容漂移（只改数字 ±magnitude，不改语义，保证 rubric 依然有效），然后在干净环境和脏环境上跑同一批题。

实测：

| 环境 | coverage | 工具调用/题 |
|---|---|---|
| clean（无故障、无干扰、无漂移）| **0.9667** | 2.0 |
| dirty（12% 故障 + 8 干扰 + 30 天漂移）| **0.8417** | 2.4 |

**gap = 0.125（12.93% 相对下降），代价是每题多 0.4 次工具调用。**

这两个数说明的事：策略在脏环境里掉 12.5 个点，但没崩——它学会了「多搜一次、换源重试」。如果掉 50 个点，说明策略在过拟合干净环境，得加重故障比例重训。

内容漂移的实现有个细节很重要：**只改数字，不改语义**。如果把句子改写甚至替换掉，rubric 里的关键词就失效了，你测的就不是「策略鲁棒性」而是「rubric 鲁棒性」，两个完全不同的东西。

---

## 五、实测数字

全部由 `python -m envforge bench` 一次跑出，可复现。

### 检索质量与规模

| chunk 数 | 建索引 | 单查询 | recall@5 | recall@10 | MRR | top1 |
|---|---|---|---|---|---|---|
| 24 | 0.94 ms | 0.067 ms | 1.00 | 1.00 | 1.00 | 1.00 |
| 960 | 29.46 ms | 1.007 ms | 1.00 | 1.00 | 1.00 | 1.00 |
| 1360 | 36.60 ms | 1.274 ms | 1.00 | 1.00 | 1.00 | 1.00 |

**线性扩展**：24 → 1360 是 56.7×，建索引耗时 38.9×，单查询 19×。查询侧增长慢于数据增长，因为 top-k 剪枝后候选集大小基本恒定。

召回全 1.0 是因为题是**从语料里长出来的**（gold 必然在索引里）——这不是作弊，是环境编译的必然性质：编译器知道答案在哪，这正是它比真实搜索好用的地方。

### 奖励曲线（skill 从 0.1 扫到 1.0）

| skill | coverage | pass@k |
|---|---|---|
| 0.1 | 0.5250 | 0.1500 |
| 0.3 | 0.7417 | 0.3167 |
| 0.5 | 0.9417 | 0.5667 |
| 0.7 | 0.9667 | 0.8000 |
| 0.9 | 0.9667 | 0.9000 |
| 1.0 | 0.9667 | 0.9000 |

**单调性 True**——这是奖励函数最重要的性质。如果出现「skill 更高但奖励更低」，说明奖励里有和任务无关的项在捣乱（通常是 citation 或 efficiency 权重给太高）。

注意 skill 0.5 就摸到 0.94，之后饱和。饱和度说明环境本身的上限在 0.967 附近（剩下 3.3% 是 rubric 关键词太严或答案表述差异），不是策略学不动。

### 工程质量

| 项 | 结果 |
|---|---|
| `doctor` 自检 | 10/10 |
| 单测 | 281 passed / 0 failed / 0 error |
| 示例 | 14 个全部可运行 |
| 文档相对链接 | 52 条，0 断链 |
| 文件数 / py 文件 | 242 / 138 |
| 第三方依赖 | **0** |

---

## 六、复现路径（5 步，10 分钟）

```bash
# ① 装（无第三方依赖，只有 stdlib）
pip install -e .

# ② 自检：10 项，任何一项 FAIL 都会告诉你哪个环节坏了
python -m envforge doctor

# ③ 建环境：语料 → chunk → 索引
python -m envforge build-index --config configs/default.yaml

# ④ 出题 + 校验（三重闸门：无泄漏 / 可达 / rubric 自洽）
python -m envforge gen-questions --config configs/default.yaml --n 20

# ⑤ 跑评测 + 基准
python -m envforge eval --config configs/default.yaml
python -m envforge bench
```

跑训练用现成配置：

```bash
python -m envforge run --config configs/training.yaml     # GRPO + 课程
python -m envforge run --config configs/adversarial.yaml  # 高故障率
python -m envforge run --config configs/low_budget.yaml   # 工具调用受限
```

12 份配置覆盖的维度：`clean_eval` / `no_distractor`（消融用）、`short_context`（压窗口）、`zh_only`（纯中文）、`scale_x8`（8 倍语料压测）、`ci`（秒级冒烟）。

### 出题的三重闸门

这一块值得单独说，因为它是「环境质量」的唯一保证：

1. **无泄漏**：rubric 关键词必须只在 `published <= as_of` 的文档里出现。用 `numeric_keywords` 只筛数值形态（见坑 4），否则闸门会把所有实体名都判成泄漏。
2. **可达**：gold 文档必须能在检索里进 top-k。进不去说明题问的东西索引表达不出来，这题作废。
3. **rubric 自洽**：把 gold 文档的原文当答案喂给 rubric，coverage 必须 ≈ 1.0。不达标说明关键词抽错了。

三条全过才进题库。`doctor` 第 9 项测的就是 `pass_rate`（实测 1.0，20 题全过）。

---

## 七、目录结构

```
envforge/
├── envforge/            # 62 个 py，10 个子模块
│   ├── corpus/          # loader / cleaner / chunker / dedupe / metadata / pipeline / synth
│   ├── index/           # tokenizer / inverted / snippet / store / versioning
│   ├── web/             # clock / faults / serp / drift / simulator / replay
│   ├── questions/       # seed / rubric / difficulty / generator / verifier
│   ├── agents/          # protocol / budget / tools / policy / loop / trace
│   ├── rl/              # reward / advantage / rollout / curriculum / buffer
│   ├── eval/            # metrics / suite / report / sim2real
│   ├── observability/   # cost / metrics / journal
│   ├── server/http.py   # 本地 HTTP 服务（search / fetch / health）
│   ├── config.py        # 零依赖 YAML 子集解析器
│   └── cli.py           # doctor/build-index/gen-questions/run/eval/bench/serve/version
├── tests/               # 29 个 test_*.py，281 用例，run_all.py 不装 pytest 也能跑
├── configs/             # 12 份，default → scale_x8
├── prompts/             # 8 份模板：出题 / rubric / agent system / plan 拆解 / 答案合成 / 泄漏检查 / 漂移改写 / 自检
├── recipes/             # 7 份：可复制的训练配方
├── examples/            # 14 个单文件示例，全部可直接 python 跑
├── docs/                # 27 篇 + 4 篇 ADR
├── data/corpus/         # 12 篇虚构语料（星桥 XQ-900 / 沧澜数据 / 云枢调度 …）
├── deploy/              # Dockerfile / compose / k8s(7) / helm(6) / systemd / nginx
└── scripts/             # 7 个运维脚本
```

`prompts/` 那 8 份是直接能拿去用的：`question_synthesis.md`（从语料合成多跳问题）、`rubric_generation.md`（抽数值关键词）、`agent_system.md`（研究 agent 的 system prompt，含「证据够了就停」的判据）、`leakage_check.md`（泄漏检查）、`drift_rewrite.md`（只改数字的内容漂移）。每份都是「角色 + 输入格式 + 输出 JSON schema + 3 个 few-shot」，不是散文式指令。

---

## 八、这套设计能迁移到哪

把「搜索环境」换成别的环境，这套骨架照样成立。判据是：**你的环境能不能被编译成「确定性 + 可打分 + 有故障」的本地副本**。

- **代码执行环境**：语料 → 测试用例集，`search` → `run_tests`，故障 → flaky test / 超时 / 依赖缺失。同样的时点过滤对应「只允许用当时可用的 API 版本」。
- **数据库查询环境**：语料 → schema + 数据快照，`search` → `explain_query`，故障 → 锁等待 / 连接池耗尽。rubric 关键词同样是数值（行数、耗时）。
- **客服工单环境**：语料 → 历史工单 + 知识库，`search` → `similar_tickets`，故障 → 系统超时 / 权限不足。

三个必须保留的设计决策：**接口不变**（agent 代码不感知环境切换）、**过滤进打分**（坑 1）、**故障进训练**（不只是评测）。

---

## 九、边界

说清楚不做什么，比列功能表更可信：

- **不是通用搜索引擎**。BM25 + bigram 在 12 篇到 1360 chunk 的规模上 recall 1.0，不代表能扛百万级语料。它是训练环境，不是产品。
- **不做真实网页抓取**。`fetch` 只服务已编译的 chunk，`402 付费墙`是模拟的。要抓真实网页请用别的工具。
- **语料是虚构的**。星桥 XQ-900、沧澜数据、云枢调度都是编的，用途是教学与基准，不含任何真实公司信息。
- **不提供预训练模型**。它产环境、产数据、产奖励信号，模型你自己接。
- **GRPO 实现是参考级**，用 numpy-free 的纯 Python 写的，为了可读和可复现。生产训练请接 vLLM + TRL/verl，把这里的 `compute_reward` / `grpo_advantage` 当奖励函数插件用。

---

## 十、出处

技术思路来自两条线：

- **Ai2 的 DR Tulu 2**（深度研究模型的 RL 训练）：核心贡献是把「长时程研究」拆成可打分的轨迹，并用 rubric 覆盖度当主奖励。本项目的奖励设计直接沿用它的权重直觉（coverage 独大、citation 辅助）。
- **DR-Anything 的「搜索环境即代码」**：核心洞察是搜索环境可以像编译器一样对待——语料是源码，索引是 IR，SERP 是运行时。sim2real 无差距的前提是故障必须进训练。

两件事我在实现时改了：中文必须自己写 bigram 分词（原文是英文场景），rubric 的关键词必须只放数值（原文没强调，但这是中文实体名场景下覆盖率归零的根因）。

---

```bash
git clone https://github.com/huzjie/envforge.git
cd envforge && pip install -e . && python -m envforge doctor
```

MIT License.
