import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
"""HTTP 服务：起服务、打两个端点、关掉。"""
import json
import urllib.request

from envforge.corpus import build_corpus
from envforge.index import BM25Index
from envforge.server.http import serve
from envforge.web.simulator import SearchEnvironment

chunks, _ = build_corpus("data/corpus")
env = SearchEnvironment(chunks, index=BM25Index().add_many(chunks))
srv = serve(env, port=18899, background=True)
base = "http://127.0.0.1:18899"

try:
    with urllib.request.urlopen(base + "/health", timeout=5) as r:
        print("health:", json.loads(r.read())["ok"])

    data = json.dumps({"query": "液冷 PUE"}).encode()
    req = urllib.request.Request(base + "/v1/search", data=data,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=5) as r:
        body = json.loads(r.read())
        print("search results:", len(body["results"]))
        print("first:", body["results"][0]["title"])
finally:
    srv.shutdown()
    print("server closed")
