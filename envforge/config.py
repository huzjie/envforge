"""零依赖的 YAML 子集解析器 + 配置加载。

只支持项目用到的结构：
    key: value
    key:
      nested: value
      list:
        - a
        - b
    inline_list: [a, b, 3]
    # 注释
不支持的语法直接报 ConfigError，不做静默降级 —— 配置错了必须炸。
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Tuple

from .errors import ConfigError

_TRUE = {"true", "yes", "on", "1"}
_FALSE = {"false", "no", "off", "0"}


def _strip_comment(line: str) -> str:
    out = []
    in_s = None
    for ch in line:
        if in_s:
            out.append(ch)
            if ch == in_s:
                in_s = None
            continue
        if ch in "\"'":
            in_s = ch
            out.append(ch)
            continue
        if ch == "#":
            break
        out.append(ch)
    return "".join(out)


def _scalar(tok: str) -> Any:
    tok = tok.strip()
    if not tok:
        return ""
    if (tok[0] == tok[-1]) and tok[0] in "\"'" and len(tok) >= 2:
        return tok[1:-1]
    if tok.startswith("[") and tok.endswith("]"):
        inner = tok[1:-1].strip()
        if not inner:
            return []
        return [_scalar(p) for p in _split_inline(inner)]
    low = tok.lower()
    if low in ("null", "none", "~"):
        return None
    try:
        if tok.isdigit() or (tok.startswith("-") and tok[1:].isdigit()):
            return int(tok)
        return float(tok)
    except ValueError:
        pass
    if low in _TRUE:
        return True
    if low in _FALSE:
        return False
    return tok


def _split_inline(s: str) -> List[str]:
    parts, buf, in_s = [], [], None
    for ch in s:
        if in_s:
            buf.append(ch)
            if ch == in_s:
                in_s = None
            continue
        if ch in "\"'":
            in_s = ch
            buf.append(ch)
            continue
        if ch == ",":
            parts.append("".join(buf))
            buf = []
            continue
        buf.append(ch)
    if buf:
        parts.append("".join(buf))
    return [p for p in (x.strip() for x in parts) if p != ""]


def parse_yaml(text: str) -> Dict[str, Any]:
    """解析 YAML 子集。缩进必须是空格（不允许 tab）。"""
    root: Dict[str, Any] = {}
    stack: List[Tuple[int, Any]] = [(-1, root)]
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")

    for lineno, raw in enumerate(lines, 1):
        if "\t" in raw[: len(raw) - len(raw.lstrip())]:
            raise ConfigError(f"第 {lineno} 行使用了 tab 缩进")
        line = _strip_comment(raw).rstrip()
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        body = line.strip()

        while stack and indent <= stack[-1][0]:
            stack.pop()
        if not stack:
            raise ConfigError(f"第 {lineno} 行缩进异常")
        parent = stack[-1][1]

        if body.startswith("- "):
            if isinstance(parent, _Pending):
                parent._list.append(_scalar(body[2:]))
                continue
            if isinstance(parent, list):
                parent.append(_scalar(body[2:]))
                continue
            raise ConfigError(f"第 {lineno} 行：列表项出现在非列表上下文")
        if ":" not in body:
            raise ConfigError(f"第 {lineno} 行缺少冒号: {body!r}")

        key, _, rest = body.partition(":")
        key = key.strip()
        rest = rest.strip()
        if not isinstance(parent, dict):
            raise ConfigError(f"第 {lineno} 行：映射键出现在列表上下文")
        if rest == "":
            # 需要看下一行决定是 dict 还是 list，先占位
            child: Any = _Pending()
            parent[key] = child
            stack.append((indent, child))
        else:
            parent[key] = _scalar(rest)

    _resolve_pending(root)
    return root


class _Pending(dict):
    """占位对象：遇到第一个子元素后决定类型。"""

    _is_list: bool = False

    def __init__(self) -> None:
        super().__init__()
        self._list: List[Any] = []


def _resolve_pending(node: Any) -> Any:
    if isinstance(node, _Pending):
        if node._list and not dict.__len__(node):
            return list(node._list)
        return {k: _resolve_pending(v) for k, v in dict.items(node)}
    if isinstance(node, dict):
        for k, v in list(node.items()):
            res = _resolve_pending(v)
            if isinstance(v, _Pending) and isinstance(res, list):
                node[k] = res
            elif isinstance(res, dict):
                node[k] = res
        return node
    if isinstance(node, list):
        return [_resolve_pending(v) for v in node]
    return node


def load_yaml_file(path: str | os.PathLike) -> Dict[str, Any]:
    p = Path(path)
    if not p.exists():
        raise ConfigError(f"配置文件不存在: {p}")
    return parse_yaml(p.read_text(encoding="utf-8"))


DEFAULTS: Dict[str, Any] = {
    "corpus": {
        "dir": "data/corpus",
        "min_chars": 80,
        "max_chars": 1200,
        "overlap": 80,
        "dedupe_threshold": 3,
    },
    "index": {"k1": 1.2, "b": 0.75, "top_k": 10},
    "web": {
        "as_of": "2026-12-01",
        "snippet_width": 240,
        "distractors": 3,
        "fault_rate": 0.0,
        "latency_ms": 8.0,
        "seed": 7,
    },
    "questions": {"n": 20, "max_hops": 3, "as_of": "2026-12-01", "seed": 11},
    "agent": {
        "max_tool_calls": 150,
        "max_tokens": 128000,
        "max_seconds": 600.0,
        "strategy": "plan_then_search",
        "skill": 0.7,
    },
    "rl": {
        "group_size": 8,
        "coverage_weight": 1.0,
        "citation_weight": 0.2,
        "efficiency_weight": 0.05,
        "step_penalty": 0.002,
        "clip": 2.5,
    },
    "cost": {
        "live_search_usd": 0.0005,
        "live_search_latency_s": 186.0,
        "sim_search_usd": 0.000002,
        "sim_search_latency_s": 0.8,
    },
    "logging": {"level": "info"},
}


def _merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def load_config(path: str | os.PathLike | None = None) -> Dict[str, Any]:
    """加载配置并与默认值合并。path=None 时只返回默认值。"""
    if path is None:
        return {k: dict(v) if isinstance(v, dict) else v for k, v in DEFAULTS.items()}
    return _merge(DEFAULTS, load_yaml_file(path))


def dump_config(cfg: Dict[str, Any], indent: int = 0) -> str:
    """把配置序列化成 YAML（用于 doctor 输出）。"""
    lines: List[str] = []
    pad = " " * indent
    for k, v in cfg.items():
        if isinstance(v, dict):
            lines.append(f"{pad}{k}:")
            lines.append(dump_config(v, indent + 2))
        elif isinstance(v, list):
            lines.append(f"{pad}{k}: [{', '.join(str(x) for x in v)}]")
        elif isinstance(v, bool):
            lines.append(f"{pad}{k}: {'true' if v else 'false'}")
        else:
            lines.append(f"{pad}{k}: {v}")
    return "\n".join(x for x in lines if x)


def dig(cfg: Dict[str, Any], dotted: str, default: Any = None) -> Any:
    """按点号路径取值：dig(cfg, "web.as_of")。"""
    cur: Any = cfg
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return default
        cur = cur[part]
    return cur
