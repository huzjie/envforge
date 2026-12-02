"""策略层。

两个实现：
  HeuristicPolicy        纯规则策略，不需要模型即可跑通整条训练/评测链路
  MockCompetencePolicy   带 skill 参数的「假模型」，用于验证奖励曲线是否随能力单调

真实模型接入只需实现 Policy.decide(state) 返回 {"tool":..., "args":...}，
loop 不关心里面是人还是模型。
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Protocol, Sequence

from ..utils.rng import seeded
from ..utils.text import split_sentences, truncate


class Policy(Protocol):
    def reset(self, question: str) -> None: ...
    def decide(self, state: Dict[str, Any]) -> Dict[str, Any]: ...


_NUM_UNIT = re.compile(r"(\d+(?:\.\d+)?)\s*(TB/s|GB/s|TFLOPS|TOPS|兆瓦时|千瓦时|兆瓦|千瓦|GB|TB|摄氏度|微米|毫米|毫秒|分钟|小时|万张|万只|万片|万度|万元|亿元|吨|倍|张|片|台|只|个|条|升|%|W)")


class HeuristicPolicy:
    """规则策略：拆子查询 → 逐个检索 → 抓最匹配的页面 → 抽含数值句 → 收敛。

    strategy:
        single_shot       只搜一次，用摘要作答（基线）
        greedy_fetch      搜一次 + 抓第一条
        plan_then_search  按分号/问号拆子查询，逐条检索并抓取（推荐基线）
    """

    def __init__(self, strategy: str = "plan_then_search", max_subqueries: int = 4,
                 seed: int = 7) -> None:
        self.strategy = strategy
        self.max_subqueries = max_subqueries
        self.seed = seed
        self.question = ""
        self.subqueries: List[str] = []
        self.cursor = 0
        self.fetched: List[str] = []
        self.evidence: List[str] = []
        self._phase = "search"

    def reset(self, question: str) -> None:
        self.question = question
        self.subqueries = self._split(question)
        self.cursor = 0
        self.fetched = []
        self.evidence = []
        self._phase = "search"

    # ------------------------------------------------------------------ #
    def _split(self, q: str) -> List[str]:
        if self.strategy == "plan_then_search":
            parts = re.split(r"[；;]|其二|其三|以及|并且|另外", q)
            heads = [p.strip(" ？?，,") for p in parts if len(p.strip()) >= 6]
        else:
            heads = [q]
        if not heads:
            heads = [q]
        return [truncate(h, 80, "") for h in heads[: self.max_subqueries]]

    def decide(self, state: Dict[str, Any]) -> Dict[str, Any]:
        step = state.get("step", 0)
        last = state.get("last", {})
        last_tool = state.get("last_tool", "")

        if last_tool == "fetch":
            if last.get("ok"):
                self.evidence.append(last.get("content", ""))
                self.fetched.append(last.get("url", ""))
            self.cursor += 1          # 抓取成功或失败都推进，避免同一子查询反复重试

        # 抓完一轮就出答案
        if self.cursor >= len(self.subqueries):
            return {"tool": "finish", "args": {
                "answer": self._compose(),
                "citations": list(dict.fromkeys(self.fetched)),
            }}

        if last_tool == "search":
            results = last.get("results", []) or []
            if self.strategy == "single_shot" or not results:
                self.cursor += 1
                if self.cursor >= len(self.subqueries):
                    return {"tool": "finish", "args": {"answer": self._compose(),
                                                       "citations": list(self.fetched)}}
                return {"tool": "search", "args": {"query": self.subqueries[self.cursor]}}
            target = self._pick(results)
            if target and target["url"] not in self.fetched:
                return {"tool": "fetch", "args": {"url": target["url"]}}
            self.cursor += 1
            if self.cursor >= len(self.subqueries):
                return {"tool": "finish", "args": {"answer": self._compose(),
                                                   "citations": list(self.fetched)}}
            return {"tool": "search", "args": {"query": self.subqueries[self.cursor]}}

        return {"tool": "search", "args": {"query": self.subqueries[self.cursor]}}

    def _pick(self, results: Sequence[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """按「与子查询的数值/术语重叠」挑一个结果抓取。"""
        if not results:
            return None
        q = self.subqueries[min(self.cursor, len(self.subqueries) - 1)]
        qt = set(re.findall(r"[\u4e00-\u9fff]{2}|[A-Za-z0-9\-]{2,}", q))
        best, best_score = None, -1.0
        for r in results[:5]:
            rt = set(re.findall(r"[\u4e00-\u9fff]{2}|[A-Za-z0-9\-]{2,}", r.get("title", "") + r.get("snippet", "")))
            score = len(qt & rt) + 0.1 * (10 - r.get("position", 10))
            if score > best_score:
                best, best_score = r, score
        return best

    def _compose(self) -> str:
        if self.strategy == "single_shot":
            return ("根据检索摘要：" + " ".join(e[:200] for e in self.evidence[-1:])
                    if self.evidence else "未能找到明确证据。")
        q_terms = _terms(self.question)
        picked: List[str] = []
        for block in self.evidence:
            best, best_score = "", 0.0
            for sent in split_sentences(block):
                if not _NUM_UNIT.search(sent) or len(sent) > 220:
                    continue
                s_terms = _terms(sent)
                if not s_terms:
                    continue
                # 与提问的属性词重叠越高越可能是答案句；长句略降权避免整段照抄
                score = len(q_terms & s_terms) / (1.0 + 0.01 * len(sent))
                if score > best_score:
                    best, best_score = sent.strip(), score
            if best:
                picked.append(best)
        if not picked:
            return "未能找到明确证据。"
        return "；".join(dict.fromkeys(picked))


class MockCompetencePolicy:
    """假模型：以概率 skill 做对事（抓对文档、答对数值），否则退化为噪声。

    它存在的唯一目的是给奖励/GRPO/课程做「能力—收益」单调性回归，
    不要拿它当真实策略质量的证据。
    """

    def __init__(self, skill: float = 0.7, seed: int = 7, faults_aware: bool = True) -> None:
        self.skill = max(0.0, min(1.0, skill))
        self.rng = seeded(seed)
        self.faults_aware = faults_aware
        self.question = ""
        self.plan: List[str] = []
        self.cursor = 0
        self.fetched: List[str] = []
        self.evidence: List[str] = []
        self._retry_left = 2

    def reset(self, question: str) -> None:
        self.question = question
        self.plan = [truncate(p.strip(), 80, "") for p in re.split(r"[；;？?]", question) if len(p.strip()) > 6][:4]
        if not self.plan:
            self.plan = [question]
        self.cursor = 0
        self.fetched = []
        self.evidence = []
        self._retry_left = 2

    def decide(self, state: Dict[str, Any]) -> Dict[str, Any]:
        last = state.get("last", {})
        last_tool = state.get("last_tool", "")

        # 故障感知：遇到 429/504 就重试同一查询，而不是直接放弃
        if last_tool == "search" and not last.get("ok") and self.faults_aware and self._retry_left > 0:
            self._retry_left -= 1
            return {"tool": "search", "args": {"query": self.plan[min(self.cursor, len(self.plan) - 1)]}}

        if last_tool == "fetch" and last.get("ok"):
            self.evidence.append(last.get("content", ""))
            self.fetched.append(last.get("url", ""))

        if self.cursor >= len(self.plan):
            return {"tool": "finish", "args": {"answer": self._compose(), "citations": list(self.fetched)}}

        if last_tool == "search":
            results = last.get("results", []) or []
            if results:
                choice = self._choose(results)
                if choice and choice["url"] not in self.fetched:
                    return {"tool": "fetch", "args": {"url": choice["url"]}}
            self.cursor += 1
            if self.cursor >= len(self.plan):
                return {"tool": "finish", "args": {"answer": self._compose(), "citations": list(self.fetched)}}

        return {"tool": "search", "args": {"query": self.plan[self.cursor]}}

    def _choose(self, results: Sequence[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        if not results:
            return None
        # 做对：按关键词重叠挑；做错：随机挑一条
        if self.rng.random() < self.skill:
            q = self.plan[min(self.cursor, len(self.plan) - 1)]
            qt = set(re.findall(r"[\u4e00-\u9fff]{2}|[A-Za-z0-9\-]{2,}", q))
            best, bs = None, -1
            for r in results[:6]:
                rt = set(re.findall(r"[\u4e00-\u9fff]{2}|[A-Za-z0-9\-]{2,}", r.get("title", "") + r.get("snippet", "")))
                s = len(qt & rt) - 0.05 * r.get("position", 1)
                if s > bs:
                    best, bs = r, s
            return best or results[0]
        return results[self.rng.randrange(min(4, len(results)))]

    def _compose(self) -> str:
        q_terms = _terms(self.question)
        sents: List[str] = []
        for block in self.evidence:
            best, best_score = "", 0.0
            for sent in split_sentences(block):
                if not _NUM_UNIT.search(sent) or len(sent) > 220:
                    continue
                s_terms = _terms(sent)
                if not s_terms:
                    continue
                score = len(q_terms & s_terms) / (1.0 + 0.01 * len(sent))
                if score > best_score:
                    best, best_score = sent.strip(), score
            if not best:
                continue
            # 做对：原句照抄（数值正确）；做错：把数值改成本身的一半
            sents.append(best if self.rng.random() < self.skill else _corrupt_numbers(best))
        if not sents:
            return "无法确定。"
        return "；".join(dict.fromkeys(sents))


def _corrupt_numbers(sent: str) -> str:
    def repl(m):
        v = float(m.group(1))
        return f"{v / 2:.1f}{m.group(2)}"
    return _NUM_UNIT.sub(repl, sent)


def _terms(text: str) -> set:
    """中文二元组 + 英文词，用于计算问题句与候选句的重叠。"""
    out = set()
    for m in re.finditer(r"[A-Za-z][A-Za-z0-9\-]{1,20}", text or ""):
        out.add(m.group(0).lower())
    for run in re.findall(r"[一-鿿]+", text or ""):
        for i in range(len(run) - 1):
            out.add(run[i:i + 2])
    return out
