"""HTTP 服务：把模拟环境暴露成 OpenAI 风格的检索端点。"""
from .http import make_server, serve

__all__ = ["serve", "make_server"]
