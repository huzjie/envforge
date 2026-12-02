"""标准库 HTTP 服务。

端点：
    GET  /health        健康检查 + 索引统计
    GET  /v1/stats      环境账本与时钟
    POST /v1/search     {"query": "...", "top_k": 10} -> results
    POST /v1/fetch      {"url": "..."} -> content
    POST /v1/advance    {"days": 30} -> 推进时点（可选漂移）
    GET  /metrics       计数器导出

刻意不做鉴权/异步/限流：它是训练侧的内网组件，不是公网服务。
"""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Optional, Tuple

from ..web.drift import DriftEngine
from ..web.simulator import SearchEnvironment


def _make_handler(env: SearchEnvironment, drift: Optional[DriftEngine] = None):
    class Handler(BaseHTTPRequestHandler):
        server_version = "envforge/1.0"

        def log_message(self, fmt, *args):  # 静默
            return

        def _send(self, code: int, payload: dict) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _body(self) -> dict:
            n = int(self.headers.get("Content-Length") or 0)
            if n <= 0:
                return {}
            raw = self.rfile.read(n)
            try:
                return json.loads(raw.decode("utf-8"))
            except json.JSONDecodeError:
                return {}

        def do_GET(self):  # noqa: N802
            path = self.path.split("?")[0]
            if path == "/health":
                self._send(200, {"ok": True, "index": env.index.stats(), "clock": env.clock.to_dict()})
            elif path == "/v1/stats":
                self._send(200, env.stats())
            elif path == "/metrics":
                self._send(200, {"ledger": env.ledger.to_dict(), "faults": env.faults.stats()})
            else:
                self._send(404, {"ok": False, "error": "not_found"})

        def do_POST(self):  # noqa: N802
            path = self.path.split("?")[0]
            body = self._body()
            if path == "/v1/search":
                resp = env.search(str(body.get("query", "")), top_k=body.get("top_k"))
                self._send(200 if resp.get("ok") else 429, resp)
            elif path == "/v1/fetch":
                resp = env.fetch(str(body.get("url", "")))
                self._send(200 if resp.get("ok") else int(resp.get("status", 404)), resp)
            elif path == "/v1/advance":
                info = env.advance(int(body.get("days", 1)), drift=drift)
                self._send(200, {"ok": True, **info})
            else:
                self._send(404, {"ok": False, "error": "not_found"})

    return Handler


def make_server(env: SearchEnvironment, host: str = "127.0.0.1", port: int = 8080,
                drift: Optional[DriftEngine] = None) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), _make_handler(env, drift))


def serve(env: SearchEnvironment, host: str = "127.0.0.1", port: int = 8080,
          drift: Optional[DriftEngine] = None, background: bool = False) -> ThreadingHTTPServer:
    srv = make_server(env, host, port, drift)
    if background:
        threading.Thread(target=srv.serve_forever, daemon=True).start()
    else:
        srv.serve_forever()
    return srv
