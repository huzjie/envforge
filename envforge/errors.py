"""异常层次。所有对外抛出的错误都从这里派生，便于调用方精确捕获。"""
from __future__ import annotations


class EnvforgeError(Exception):
    """基类。"""


class ConfigError(EnvforgeError):
    """配置文件非法。"""


class CorpusError(EnvforgeError):
    """语料装载/清洗失败。"""


class IndexError_(EnvforgeError):
    """索引构建或查询失败。"""


class EnvironmentError_(EnvforgeError):
    """模拟环境内部错误（如快照不存在）。"""


class QuestionError(EnvforgeError):
    """问题合成或校验失败。"""


class BudgetExceeded(EnvforgeError):
    """研究预算（工具调用数 / token / 时长）耗尽。"""


class VerificationError(EnvforgeError):
    """环境校验不通过。"""
