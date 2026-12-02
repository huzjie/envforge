"""极简日志：不引入 logging 的 handler 复杂度，直接写流。"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path
from typing import Optional

_LEVELS = {"debug": 10, "info": 20, "warn": 30, "error": 40, "silent": 100}
_STATE = {"level": os.environ.get("ENVFORGE_LOG", "info").lower(), "path": None}


def set_level(level: str) -> None:
    lv = level.lower()
    if lv not in _LEVELS:
        raise ValueError(f"未知日志级别: {level}")
    _STATE["level"] = lv


def set_file(path: str | os.PathLike) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    _STATE["path"] = str(p)


class Logger:
    def __init__(self, name: str) -> None:
        self.name = name

    def _emit(self, level: str, msg: str) -> None:
        if _LEVELS[level] < _LEVELS.get(_STATE["level"], 20):
            return
        ts = time.strftime("%Y-%m-%dT%H:%M:%S")
        line = f"[{ts}] {level.upper():5s} {self.name}: {msg}"
        sys.stderr.write(line + "\n")
        sys.stderr.flush()
        if _STATE["path"]:
            with open(_STATE["path"], "a", encoding="utf-8") as f:
                f.write(line + "\n")

    def debug(self, msg: str, **kw) -> None:
        self._emit("debug", msg if not kw else f"{msg} {kw}")

    def info(self, msg: str, **kw) -> None:
        self._emit("info", msg if not kw else f"{msg} {kw}")

    def warn(self, msg: str, **kw) -> None:
        self._emit("warn", msg if not kw else f"{msg} {kw}")

    def error(self, msg: str, **kw) -> None:
        self._emit("error", msg if not kw else f"{msg} {kw}")


def get_logger(name: str = "envforge") -> Logger:
    return Logger(name)


def silence() -> None:
    _STATE["level"] = "silent"


def reset() -> None:
    _STATE["level"] = "info"
    _STATE["path"] = None
