"""模拟网页层：SERP、抓取、时点时钟、漂移、故障注入。"""
from .clock import SimClock
from .drift import DriftEngine
from .faults import FaultInjector
from .serp import build_serp
from .simulator import SearchEnvironment

__all__ = ["SimClock", "FaultInjector", "DriftEngine", "build_serp", "SearchEnvironment"]
