"""envforge 的核心数据结构（全部使用标准库 dataclasses）。"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional


@dataclass
class Document:
    """一份原始文档（清洗后、分段前）。"""

    doc_id: str
    url: str
    title: str
    text: str
    published: str = "2026-01-01"
    source: str = "local"
    authority: float = 0.5
    lang: str = "zh"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Document":
        return cls(**{k: d[k] for k in cls.__dataclass_fields__ if k in d})


@dataclass
class Chunk:
    """检索单元。一个文档切成若干 chunk，chunk 保留文档级元信息。"""

    chunk_id: str
    doc_id: str
    url: str
    title: str
    text: str
    position: int = 0
    published: str = "2026-01-01"
    source: str = "local"
    authority: float = 0.5
    section: str = ""

    @property
    def key(self) -> str:
        return self.chunk_id

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Chunk":
        return cls(**{k: d[k] for k in cls.__dataclass_fields__ if k in d})


@dataclass
class ScoredChunk:
    """检索结果：chunk + 相关性分数。"""

    chunk: Chunk
    score: float

    @property
    def chunk_id(self) -> str:
        return self.chunk.chunk_id


@dataclass
class SearchResult:
    """SERP 上的一条结果。字段刻意对齐真实搜索 API，便于换源。"""

    position: int
    url: str
    title: str
    snippet: str
    published: str
    score: float
    chunk_id: str = ""
    source: str = "local"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class FetchResult:
    """抓取结果。status 为 200 时才带 content。"""

    url: str
    status: int
    content: str = ""
    title: str = ""
    published: str = ""
    latency_s: float = 0.0
    note: str = ""

    @property
    def ok(self) -> bool:
        return self.status == 200 and bool(self.content)


@dataclass
class RubricItem:
    """一条评分项：判分时看 keywords 是否同时命中。"""

    item_id: str
    claim: str
    keywords: List[str]
    weight: float = 1.0
    required: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Rubric:
    items: List[RubricItem] = field(default_factory=list)

    @property
    def total_weight(self) -> float:
        return sum(i.weight for i in self.items)

    def to_dict(self) -> Dict[str, Any]:
        return {"items": [i.to_dict() for i in self.items]}


@dataclass
class ResearchQuestion:
    """一条训练/评测问题：问题文本 + 评分标准 + 证据文档。"""

    question_id: str
    question: str
    rubric: Rubric
    gold_doc_ids: List[str] = field(default_factory=list)
    gold_urls: List[str] = field(default_factory=list)
    hops: int = 1
    difficulty: float = 0.0
    as_of: str = "2026-12-01"
    tags: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "question_id": self.question_id,
            "question": self.question,
            "rubric": self.rubric.to_dict(),
            "gold_doc_ids": list(self.gold_doc_ids),
            "gold_urls": list(self.gold_urls),
            "hops": self.hops,
            "difficulty": self.difficulty,
            "as_of": self.as_of,
            "tags": list(self.tags),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "ResearchQuestion":
        rubric = Rubric(
            items=[RubricItem(**i) for i in d.get("rubric", {}).get("items", [])]
        )
        return cls(
            question_id=d["question_id"],
            question=d["question"],
            rubric=rubric,
            gold_doc_ids=d.get("gold_doc_ids", []),
            gold_urls=d.get("gold_urls", []),
            hops=d.get("hops", 1),
            difficulty=d.get("difficulty", 0.0),
            as_of=d.get("as_of", "2026-12-01"),
            tags=d.get("tags", []),
        )


@dataclass
class ToolCall:
    """一次工具调用记录。"""

    step: int
    tool: str
    args: Dict[str, Any]
    ok: bool
    latency_s: float = 0.0
    n_results: int = 0
    detail: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ResearchTrace:
    """一次完整研究尝试的轨迹，奖励与指标都从它算出来。"""

    question_id: str
    answer: str = ""
    steps: List[ToolCall] = field(default_factory=list)
    citations: List[str] = field(default_factory=list)
    tokens: int = 0
    wall_s: float = 0.0
    finished: bool = False
    reason: str = ""

    @property
    def tool_calls(self) -> int:
        return len(self.steps)

    @property
    def searched_queries(self) -> List[str]:
        return [s.args.get("query", "") for s in self.steps if s.tool == "search"]

    @property
    def fetched_urls(self) -> List[str]:
        return [s.args.get("url", "") for s in self.steps if s.tool == "fetch"]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "question_id": self.question_id,
            "answer": self.answer,
            "steps": [s.to_dict() for s in self.steps],
            "citations": list(self.citations),
            "tokens": self.tokens,
            "wall_s": self.wall_s,
            "finished": self.finished,
            "reason": self.reason,
        }


@dataclass
class RubricScore:
    coverage: float = 0.0
    matched: List[str] = field(default_factory=list)
    missed: List[str] = field(default_factory=list)
    missing_required: List[str] = field(default_factory=list)
    detail: Dict[str, float] = field(default_factory=dict)

    @property
    def passed(self) -> bool:
        return not self.missing_required


@dataclass
class RewardBreakdown:
    total: float = 0.0
    coverage: float = 0.0
    citation: float = 0.0
    efficiency: float = 0.0
    penalty: float = 0.0
    notes: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
