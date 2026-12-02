"""工具协议：与 OpenAI function calling 的 schema 保持同构，方便换成真模型。

设计要点：只给三个工具（search / fetch / finish）。工具越少，长时程训练越稳定；
真实研究 Agent 的失败大多不是「工具不够」，而是「搜太多、不收敛」。
"""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

TOOL_SPECS: List[Dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "search",
            "description": "在模拟搜索引擎里检索，返回标题/摘要/URL/发布时间。",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "检索词，建议 3-8 个实词"},
                    "top_k": {"type": "integer", "default": 10},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "fetch",
            "description": "抓取某个 URL 的全文。可能返回 402/404/429/504。",
            "parameters": {
                "type": "object",
                "properties": {"url": {"type": "string"}},
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "finish",
            "description": "提交最终答案。answer 必须是完整陈述句，包含关键数值。",
            "parameters": {
                "type": "object",
                "properties": {
                    "answer": {"type": "string"},
                    "citations": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["answer"],
            },
        },
    },
]

ACTION_SCHEMA: Dict[str, Any] = {
    "tool": "search | fetch | finish",
    "args": "object",
}


def parse_action(text: str) -> Optional[Dict[str, Any]]:
    """从模型输出里抠出动作。支持 JSON 块、裸 JSON、以及 tool:name 简写。"""
    if not text:
        return None
    s = text.strip()
    if "```" in s:
        parts = s.split("```")
        for p in parts:
            p = p.strip()
            if p.startswith("json"):
                p = p[4:].strip()
            if p.startswith("{"):
                try:
                    obj = json.loads(p)
                    if "tool" in obj:
                        return {"tool": obj["tool"], "args": obj.get("args", {})}
                except json.JSONDecodeError:
                    continue
    start = s.find("{")
    end = s.rfind("}")
    if start >= 0 and end > start:
        try:
            obj = json.loads(s[start:end + 1])
            if "tool" in obj:
                return {"tool": obj["tool"], "args": obj.get("args", {})}
        except json.JSONDecodeError:
            pass
    if s.startswith("tool:"):
        parts = s.split(":", 2)
        if len(parts) >= 2:
            return {"tool": parts[1].strip(), "args": {"query": parts[2].strip() if len(parts) > 2 else ""}}
    return None


def format_observation(tool: str, payload: Dict[str, Any], max_chars: int = 1400) -> str:
    """把工具返回压成观察文本。截断很关键：不截断会把上下文一次吃光。"""
    if tool == "search":
        if not payload.get("ok"):
            return f"[search error] {payload.get('error', 'unknown')} {payload.get('hint', '')}".strip()
        lines = [f"[search ok] {len(payload.get('results', []))} results"]
        for r in payload.get("results", [])[:10]:
            lines.append(f"{r['position']}. {r['title']} | {r['url']} | {r['published']}\n   {r['snippet']}")
        return _clip("\n".join(lines), max_chars)
    if tool == "fetch":
        if not payload.get("ok"):
            return f"[fetch error] {payload.get('status')} {payload.get('error', '')}".strip()
        head = f"[fetch ok] {payload.get('title', '')} ({payload.get('published', '')}) {payload.get('url', '')}"
        return _clip(head + "\n" + payload.get("content", ""), max_chars)
    return _clip(json.dumps(payload, ensure_ascii=False), max_chars)


def _clip(text: str, n: int) -> str:
    if len(text) <= n:
        return text
    return text[: n - 12] + "\n…[truncated]"


def estimate_tokens(text: str) -> int:
    """粗估 token：中文约 1.6 字/token，英文约 4 字符/token，取混合经验值。"""
    if not text:
        return 0
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    other = len(text) - cjk
    return int(cjk / 1.6 + other / 3.6) + 1
