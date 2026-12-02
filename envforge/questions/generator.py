"""问题合成器：从语料自动产出「带 rubric 的多跳研究问题」。

流水线：
    抽事实 → 单跳候选 → 跨文档实体桥接出多跳候选 → 掩码成问句
    → 检索可达性校验（gold 必须真的搜得到）→ 难度打分 → 截断到 n 条

关键取舍：宁可少生成，也不产出「搜不到答案」的问题。训练集里混入不可达问题，
策略会学到「随便答」——奖励信号直接被污染。
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence

from ..index.inverted import BM25Index
from ..types import Chunk, ResearchQuestion
from ..utils.rng import seeded
from .difficulty import estimate_difficulty
from .rubric import build_rubric
from .seed import Fact, extract_facts, mask_values
from .verifier import numeric_keywords


@dataclass
class GenConfig:
    n: int = 20
    max_hops: int = 3
    as_of: str = "2026-12-01"
    seed: int = 11
    top_k_check: int = 10
    min_facts_per_doc: int = 2
    require_reachable: bool = True


@dataclass
class GenStats:
    candidates: int = 0
    rejected_leak: int = 0
    rejected_unreachable: int = 0
    accepted: int = 0
    hops_hist: Dict[int, int] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "candidates": self.candidates,
            "rejected_leak": self.rejected_leak,
            "rejected_unreachable": self.rejected_unreachable,
            "accepted": self.accepted,
            "hops_hist": {str(k): v for k, v in sorted(self.hops_hist.items())},
        }


class QuestionGenerator:
    def __init__(self, index: BM25Index, cfg: Optional[GenConfig] = None) -> None:
        self.index = index
        self.cfg = cfg or GenConfig()
        self.stats = GenStats()

    # ------------------------------------------------------------------ #
    def _facts_by_doc(self) -> Dict[str, List[Fact]]:
        out: Dict[str, List[Fact]] = {}
        for chunk in self.index.chunks():
            if chunk.published > self.cfg.as_of:
                continue
            fs = extract_facts(chunk)
            if len(fs) >= 1:
                out.setdefault(chunk.doc_id, []).extend(fs)
        return {k: v for k, v in out.items() if len(v) >= self.cfg.min_facts_per_doc}

    def _single_hop(self, facts: Sequence[Fact]) -> List[dict]:
        cands = []
        for f in facts:
            masked, values = mask_values(f.sentence)
            if not values:
                continue
            joined = "、".join(values)
            body = _tidy(masked.replace("（ ）", "多少"))
            # 问题里不能出现来源标题：那等于把 gold 文档 id 直接写进 query，检索会假性满分
            anchor = f.entity or f.title[:6]
            q = f"关于「{anchor}」，{body}？"
            cands.append({
                "question": q,
                "facts": [f],
                "values": values,
                "hops": 1,
                "answer_hint": joined,
            })
        return cands

    def _multi_hop(self, facts_by_doc: Dict[str, List[Fact]]) -> List[dict]:
        """按「共享术语」桥接两个文档，拼成需要两处证据才能回答的问题。

        桥接词按质量排序（出现在标题里 > 拉丁专名 > 长度长），
        并用 (文档对 + 事实对) 去重 —— 否则同一个事实对会被十几个噪声词重复生成。
        """
        from .seed import _UNITS, extract_entities

        skip = {"方法", "设计", "实践", "选择", "要求", "摘录", "对比", "拆解", "优化",
                "规格", "能效", "产能", "供应", "拓扑", "扩产", "选型", "以下", "分别",
                "什么", "多少", "平台", "数据", "中心", "系统", "方案", "指标", "我们",
                "其中", "分别", "需要", "可以", "因为", "所以", "通过", "采用", "提升",
                "下降", "增加", "减少", "达到", "超过", "支持", "提供", "同时", "当前"}
        units = tuple(_UNITS)

        doc_terms: Dict[str, set] = {}
        for doc_id, fs in facts_by_doc.items():
            text = fs[0].title + " " + " ".join(f.sentence for f in fs[:3])
            terms = set(extract_entities(text))
            terms |= set(re.findall(r"[一-鿿]{2,4}", text))
            doc_terms[doc_id] = {t for t in terms if len(t) >= 2 and t not in skip}

        df: Dict[str, List[str]] = {}
        for doc_id, terms in doc_terms.items():
            for t in terms:
                df.setdefault(t, [])
                if doc_id not in df[t]:
                    df[t].append(doc_id)

        def quality(t: str, docs: List[str]) -> float:
            in_title = 1.0 if any(t in facts_by_doc[d][0].title for d in docs) else 0.0
            latin = 1.0 if re.match(r"^[A-Za-z][A-Za-z0-9\-]*$", t) else 0.0
            penalty = 2.0 if any(u in t for u in units) else 0.0
            return 3.0 * in_title + 2.0 * latin + 0.2 * len(t) - penalty

        ranked = sorted(
            ((t, docs) for t, docs in df.items() if len(docs) >= 2),
            key=lambda kv: (-quality(kv[0], kv[1]), kv[0]),
        )[:40]

        cands: List[dict] = []
        seen_pairs = set()
        for entity, doc_ids in ranked:
            if quality(entity, doc_ids) <= -1.0:   # 纯单位词直接跳过
                continue
            for i in range(len(doc_ids)):
                for j in range(i + 1, len(doc_ids)):
                    da, db = doc_ids[i], doc_ids[j]
                    fa_list, fb_list = facts_by_doc[da], facts_by_doc[db]
                    fa = fa_list[(i * 3 + j) % len(fa_list)]
                    fb = fb_list[(j * 5 + i) % len(fb_list)]
                    key = (da, db, fa.sentence, fb.sentence)
                    if key in seen_pairs or fa.sentence == fb.sentence:
                        continue
                    ma, va = mask_values(fa.sentence)
                    mb, vb = mask_values(fb.sentence)
                    if not va or not vb:
                        continue
                    q = (f"关于「{entity}」，以下两点分别是什么："
                         f"其一，{_tidy(ma.replace('（ ）', '多少'))}？"
                         f"其二，{_tidy(mb.replace('（ ）', '多少'))}？")
                    cands.append({
                        "question": q,
                        "facts": [fa, fb],
                        "values": va + vb,
                        "hops": 2,
                        "answer_hint": "；".join(va + vb),
                    })
                    seen_pairs.add(key)
        return cands

    # ------------------------------------------------------------------ #
    def _reachable(self, question: str, facts: Sequence[Fact]) -> bool:
        hits = self.index.search(question, top_k=self.cfg.top_k_check, as_of=self.cfg.as_of)
        got = {h.chunk.doc_id for h in hits}
        return all(f.doc_id in got for f in facts)

    def _to_question(self, cand: dict, idx: int) -> ResearchQuestion:
        facts: List[Fact] = cand["facts"]
        items = []
        for f in facts:
            # 只把「数值」当判分关键词：实体名是检索线索，不该强制出现在答案里
            items.append({"claim": f.sentence, "keywords": list(f.values), "weight": 1.0})
        rubric = build_rubric(items, required_ratio=0.5)
        gold_docs = []
        gold_urls = []
        for f in facts:
            if f.doc_id not in gold_docs:
                gold_docs.append(f.doc_id)
            if f.url not in gold_urls:
                gold_urls.append(f.url)
        n_ent = len({f.entity for f in facts})
        diff = estimate_difficulty(cand["question"], cand["hops"], n_ent,
                                   self.index, self.cfg.as_of,
                                   n_values=len(cand["values"]))
        return ResearchQuestion(
            question_id=f"q{idx:04d}",
            question=cand["question"],
            rubric=rubric,
            gold_doc_ids=gold_docs,
            gold_urls=gold_urls,
            hops=cand["hops"],
            difficulty=diff,
            as_of=self.cfg.as_of,
            tags=[f.section for f in facts if f.section],
        )

    def generate(self, n: Optional[int] = None) -> List[ResearchQuestion]:
        from .verifier import check_leakage

        cfg = self.cfg
        n = n or cfg.n
        facts_by_doc = self._facts_by_doc()
        cands: List[dict] = []
        for fs in facts_by_doc.values():
            cands.extend(self._single_hop(fs))
        if cfg.max_hops >= 2:
            cands.extend(self._multi_hop(facts_by_doc))
        if cfg.max_hops >= 3:
            # 三跳：在多跳候选后追加一个单跳事实，形成链式追问
            two = [c for c in cands if c["hops"] == 2]
            for c in two[: max(1, len(two) // 3)]:
                extra_docs = [d for d in facts_by_doc if d not in {f.doc_id for f in c["facts"]}]
                if not extra_docs:
                    continue
                f3 = facts_by_doc[extra_docs[0]][0]
                c3 = dict(c)
                c3["facts"] = list(c["facts"]) + [f3]
                c3["hops"] = 3
                m3 = _tidy(mask_values(f3.sentence)[0].replace("（ ）", "多少"))
                c3["question"] = (c["question"].rstrip("？").replace("以下两点", "以下三点")
                                  + f"；其三，{m3}？")
                cands.append(c3)

        self.stats.candidates = len(cands)
        rng = seeded(cfg.seed)
        rng.shuffle(cands)

        valid: List[dict] = []
        seen_q = set()
        for cand in cands:
            if cand["question"] in seen_q:
                continue
            if check_leakage(cand["question"], numeric_keywords(cand["values"])):
                self.stats.rejected_leak += 1
                continue
            if cfg.require_reachable and not self._reachable(cand["question"], cand["facts"]):
                self.stats.rejected_unreachable += 1
                continue
            valid.append(cand)
            seen_q.add(cand["question"])

        # 按跳数分层取样：单跳 60% / 两跳 30% / 三跳 10%，保证课程学习有梯度
        quota = {1: int(round(n * 0.6)), 2: int(round(n * 0.3)), 3: n}
        buckets: Dict[int, List[dict]] = {}
        for c in valid:
            buckets.setdefault(c["hops"], []).append(c)
        picked: List[dict] = []
        for hop in (1, 2, 3):
            picked.extend(buckets.get(hop, [])[: quota[hop]])
        if len(picked) < n:
            taken = {id(x) for x in picked}
            for c in valid:
                if id(c) in taken:
                    continue
                picked.append(c)
                if len(picked) >= n:
                    break
        picked = picked[:n]

        out: List[ResearchQuestion] = []
        for i, cand in enumerate(picked, 1):
            q = self._to_question(cand, i)
            out.append(q)
            self.stats.hops_hist[q.hops] = self.stats.hops_hist.get(q.hops, 0) + 1
        self.stats.accepted = len(out)
        return out


def _tidy(text: str) -> str:
    """去掉句末标点、压平换行、规整半角逗号。"""
    import re
    t = " ".join((text or "").split())
    t = re.sub(r"[。！!?？；;，,：:]+$", "", t)
    t = t.replace(", ", "，").replace(" ,", "，")
    return t
