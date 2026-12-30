import json
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from sre_snapshot import Prometheus, SnapshotError, collect, expressions, summarize

ROOT = Path(__file__).resolve().parents[1]


class QueryTests(unittest.TestCase):
    def test_selectors_and_aggregation(self):
        q = expressions("orders_requests_total", "orders_duration_seconds", "code", [("job", 'a"b')], "5m")
        self.assertIn('job="a\\"b"', q["requests"])
        self.assertIn('code=~"5[0-9][0-9]"', q["server_errors"])
        self.assertIn("sum by (le)", q["p95_seconds"])
        self.assertIn("histogram_quantile(0.95", q["p95_seconds"])

    def test_status_filter_rejected(self):
        with self.assertRaises(ValueError):
            expressions("x", "y", "status", [("status", "200")], "5m")

    def test_invalid_window_rejected(self):
        with self.assertRaises(ValueError):
            expressions("x", "y", "status", [], "5m] or vector(1)")


class SummaryTests(unittest.TestCase):
    def test_known_denominator_and_coverage(self):
        r = summarize({"requests": 100, "known_statuses": 80, "server_errors": 4, "p95_seconds": 0.5}, {})
        self.assertEqual(r["server_error_pct"], 5)
        self.assertEqual(r["status_coverage_pct"], 80)

    def test_missing_is_not_zero(self):
        r = summarize({"requests": None, "known_statuses": None, "server_errors": None, "p95_seconds": None}, {})
        self.assertIsNone(r["server_error_pct"])
        self.assertIsNone(r["status_coverage_pct"])

    def test_empty_error_series_with_valid_traffic(self):
        r = summarize({"requests": 15, "known_statuses": 15, "server_errors": None, "p95_seconds": 0.3}, {})
        self.assertEqual(r["server_error_pct"], 0)

    def test_failed_error_query_not_zero(self):
        r = summarize({"requests": 15, "known_statuses": 15, "server_errors": None, "p95_seconds": 0.3}, {"server_errors": "HTTP 503"})
        self.assertIsNone(r["server_error_pct"])

    def test_zero_traffic(self):
        r = summarize({"requests": 0, "known_statuses": 0, "server_errors": 0, "p95_seconds": 0.1}, {})
        self.assertIsNone(r["p95_seconds"])
        self.assertIsNone(r["server_error_pct"])


class Handler(BaseHTTPRequestHandler):
    requests = []
    def log_message(self, *args):
        pass

    def do_GET(self):
        url = urlsplit(self.path)
        q = parse_qs(url.query)
        Handler.requests.append((url.path, q))
        if "bad" in q["query"][0]:
            self.send_error(503)
            return
        expression = q["query"][0]
        if "histogram_quantile" in expression:
            val = "0.25"
        elif '5[0-9]' in expression:
            val = "3"
        elif '1-5' in expression:
            val = "90"
        elif "empty" in expression:
            val = None
        elif "nan" in expression:
            val = "NaN"
        else:
            val = "100"
        result = [] if val is None else [{"metric": {}, "value": [123, val]}]
        payload = json.dumps({"status": "success", "data": {"resultType": "vector", "result": result}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


class IntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def test_http_query(self):
        c = Prometheus(self.url)
        self.assertEqual(c.query("example", 123), 100)
        self.assertIsNone(c.query("empty", 123))
        self.assertIsNone(c.query("nan", 123))
        with self.assertRaises(SnapshotError):
            c.query("bad", 123)

    def test_cli_report_and_time(self):
        Handler.requests.clear()
        p = subprocess.run([sys.executable, str(ROOT / "sre_snapshot.py"), "--url", self.url, "--format", "json"], capture_output=True, text=True, check=True)
        r = json.loads(p.stdout)
        self.assertAlmostEqual(r["current"]["server_error_pct"], 100 * 3 / 90)
        self.assertEqual(r["current"]["status_coverage_pct"], 90)
        self.assertEqual(len(Handler.requests), 8)
        self.assertTrue(all(path == "/api/v1/query" for path, _ in Handler.requests))
        times = [int(q["time"][0]) for _, q in Handler.requests]
        self.assertEqual(len(set(times[:4])), 1)
        self.assertEqual(len(set(times[4:])), 1)
        self.assertEqual(times[0] - times[4], 3600)

    def test_cli_partial_failure(self):
        p = subprocess.run([sys.executable, str(ROOT / "sre_snapshot.py"), "--url", self.url, "--counter", "bad", "--format", "json"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertIsNone(json.loads(p.stdout)["current"]["server_error_pct"])

    def test_offline_demo(self):
        p = subprocess.run([sys.executable, str(ROOT / "sre_snapshot.py"), "--demo", "--format", "json"], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(p.stdout)["current"]["status_coverage_pct"], 99)


if __name__ == "__main__":
    unittest.main()
