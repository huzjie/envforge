import json
import unittest
import urllib.request

from envforge.server.http import serve
from envforge.web.clock import SimClock
from envforge.web.simulator import SearchEnvironment
from tests.fixtures import small_index


def _get(url: str):
    with urllib.request.urlopen(url, timeout=5) as r:
        return r.status, json.loads(r.read().decode("utf-8"))


def _post(url: str, payload: dict):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=5) as r:
        return r.status, json.loads(r.read().decode("utf-8"))


class TestServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        chunks, idx = small_index()
        cls.env = SearchEnvironment(chunks, index=idx, clock=SimClock("2026-12-01"))
        cls.srv = serve(cls.env, port=18771, background=True)
        cls.base = "http://127.0.0.1:18771"

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def test_health(self):
        code, body = _get(self.base + "/health")
        self.assertEqual(code, 200)
        self.assertTrue(body["ok"])

    def test_stats(self):
        code, body = _get(self.base + "/v1/stats")
        self.assertEqual(code, 200)
        self.assertIn("ledger", body)

    def test_metrics(self):
        code, body = _get(self.base + "/metrics")
        self.assertEqual(code, 200)
        self.assertIn("faults", body)

    def test_search(self):
        code, body = _post(self.base + "/v1/search", {"query": "液冷 PUE"})
        self.assertEqual(code, 200)
        self.assertGreater(len(body["results"]), 0)

    def test_fetch_404(self):
        try:
            _post(self.base + "/v1/fetch", {"url": "https://nope"})
        except urllib.error.HTTPError as exc:
            self.assertEqual(exc.code, 404)

    def test_unknown_route(self):
        try:
            _get(self.base + "/nope")
        except urllib.error.HTTPError as exc:
            self.assertEqual(exc.code, 404)


if __name__ == "__main__":
    unittest.main()
