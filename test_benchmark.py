"""End-to-end client tests use only a temporary loopback SSE service."""
from contextlib import redirect_stdout, redirect_stderr
import csv
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import tempfile
from threading import Thread
import time
import unittest
from unittest.mock import patch

from inferencelab.cli import main
from inferencelab.metrics import compare, demo, diagnose, summarize
from inferencelab.stream import Sample, clock, endpoint, read_stream


def frame(data):
    return ("data: " + json.dumps(data) + "\r\n\r\n").encode()


def stream(text="fixture-output", finish="stop", usage=True, done=True):
    prefix = b": keep-alive\n\n" + frame({"choices": [{"delta": {"role": "assistant"}}]})
    prefix += frame({"choices": [{"delta": {"reasoning_content": "ignored", "content": " "}}]})
    body = frame({"choices": [{"delta": {"content": text}}]})
    body += frame({"choices": [{"delta": {}, "finish_reason": finish}]})
    if usage:
        body += frame({"choices": [], "usage": {"prompt_tokens": 9, "completion_tokens": 4}})
    return prefix + body + (b"data: [DONE]\n\n" if done else b"")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.observed.append((self.path, self.headers.get("Authorization"), body))
        if body["model"] == "busy":
            self.send_error(429, "fixture-error")
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.end_headers()
        time.sleep(.025)
        self.wfile.write(stream())


class ClientTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.http.observed = []
        cls.base = f"http://127.0.0.1:{cls.http.server_port}/v1"
        cls.thread = Thread(target=cls.http.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown()
        cls.thread.join()
        cls.http.server_close()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name) / "run"
        self.http.observed.clear()

    def invoke(self, *argv):
        self.console = io.StringIO()
        with redirect_stdout(self.console), redirect_stderr(self.console):
            return main(["benchmark", *argv, "--out", str(self.out)])

    def test_live(self):
        with patch.dict(os.environ, {"FIXTURE_BEARER": "dummy-for-unit-test"}):
            code = self.invoke("--url", self.base, "--model", "private-model", "--api-key-env",
                               "FIXTURE_BEARER", "--requests", "4", "--concurrency", "1,2")
        self.assertEqual(code, 0)
        self.assertEqual(len(self.http.observed), 9)
        path, auth, body = self.http.observed[0]
        self.assertEqual(path, "/v1/chat/completions")
        self.assertEqual(auth, "Bearer dummy-for-unit-test")
        self.assertTrue(body["stream"] and body["stream_options"]["include_usage"])
        summary = json.loads((self.out / "summary.json").read_bytes())
        self.assertEqual([r["ok"] for r in summary["levels"]], [4, 4])
        self.assertEqual(summary["levels"][1]["peak"], 2)
        self.assertFalse(summary["synthetic"])
        files = "".join(p.read_text("utf8") for p in self.out.iterdir()) + self.console.getvalue()
        for text in (auth, self.base, "private-model", "fixture-output", body["messages"][0]["content"]):
            self.assertNotIn(text, files)
        self.assertEqual(len((self.out / "requests.csv").read_text().splitlines()), 9)

    def test_failed_run(self):
        code = self.invoke("--url", self.base, "--model", "busy", "--requests", "2", "--warmup", "0")
        self.assertEqual(code, 1)
        data = json.loads((self.out / "summary.json").read_bytes())
        self.assertEqual(data["levels"][0]["errors"], {"http_429": 2})
        self.assertIsNone(data["levels"][0]["p95"])
        self.assertFalse(data["band"])
        self.assertNotIn("fixture-error", (self.out / "report.html").read_text("utf8"))

    def test_warmup_stops(self):
        with self.assertRaises(SystemExit):
            self.invoke("--url", self.base, "--model", "busy")
        self.assertEqual(len(self.http.observed), 1)
        self.assertFalse(self.out.exists())

    def test_validation_before_requests(self):
        for args in [("--concurrency", "0"), ("--concurrency", "1,1"),
                     ("--timeout", "nan"), ("--requests", "1", "--concurrency", "2"),
                     ("--baseline", str(self.out.parent)), ("--max-tokens", "0")]:
            with self.assertRaises(SystemExit):
                self.invoke("--url", self.base, "--model", "fixture", *args)
        self.out.mkdir()
        with self.assertRaises(SystemExit):
            self.invoke("--url", self.base, "--model", "fixture")
        self.assertFalse(self.http.observed)

    def test_demo_roundtrip(self):
        self.invoke("--demo", "a")
        baseline = self.out / "summary.json"
        self.out = self.out.with_name("run-b")
        self.invoke("--demo", "b", "--baseline", str(baseline))
        report = json.loads((self.out / "summary.json").read_bytes())
        self.assertEqual(report["band"], [16])
        self.assertEqual(report["knee"], 32)
        self.assertTrue(report["levels"][2]["change"]["regression"])
        page = (self.out / "report.html").read_text("utf8")
        self.assertNotIn("__RESULTS__", page)
        self.assertIn("default-src 'none'", page)
        self.assertNotIn("fetch(", page)
        self.assertFalse(self.http.observed)

    def test_reverse_measures_high_first_but_reports_in_order(self):
        self.invoke("--demo", "b", "--concurrency", "1,4", "--reverse")
        summary = json.loads((self.out / "summary.json").read_bytes())
        self.assertEqual(summary["order"], "descending")
        self.assertTrue((self.out / "requests.csv").read_text().splitlines()[1].startswith("4,"))
        self.assertEqual([r["c"] for r in summary["levels"]], [1, 4])


class MetricsTests(unittest.TestCase):
    def test_legacy_fixtures(self):
        for letter in "ab":
            path = Path(__file__).parent / "experiments/benchmark-analyzer" / f"sample-{letter}.csv"
            with path.open(encoding="utf8") as f:
                expected = [tuple(map(int, line)) for line in list(csv.reader(f))[1:]]
            actual = [(c, r.start//1000, r.first//1000, (r.end-r.start)//1000, r.inputs, r.outputs)
                      for c in [1, 2, 4, 8, 16] for r in demo(c, letter)]
            self.assertEqual(expected, actual)

    def test_error_time_and_rate(self):
        s = summarize(2, [Sample(0, 10000, 9000, 5, 4), Sample(500, 20000, error="timeout")])
        self.assertEqual(s["tps"], 200)
        self.assertEqual(s["rate"], 400)
        self.assertEqual(s["p95"], 9)
        self.assertEqual(diagnose([s], 500)["band"], [])

    def test_limits_and_incomplete(self):
        for args, error in [({"text": ""}, "empty"), ({"usage": False}, "missing_usage"),
                            ({"finish": "tool_calls"}, "unexpected_finish"),
                            ({"done": False}, "incomplete"), ({"finish": "length"}, "")]:
            r = read_stream(io.BytesIO(stream(**args)), clock(), clock() + 2_000_000)
            self.assertEqual(r.error, error)
            if not error:
                self.assertTrue(r.limited)
        with self.assertRaises(TimeoutError):
            read_stream(io.BytesIO(stream()), clock(), clock()-1)

    def test_first_visible_content(self):
        with patch("inferencelab.stream.clock", side_effect=range(500, 5000, 10)):
            r = read_stream(io.BytesIO(stream()), 0, 10000)
        self.assertEqual(r.first, 580)
        self.assertGreater(r.end, r.first)
        self.assertEqual(r.outputs, 4)

    def test_endpoint(self):
        for url in ("file:///etc", "http://user@localhost", "http://example.org/?x=1",
                    "https://example.org:99999", "http://foo\nbar"):
            with self.assertRaises(ValueError):
                endpoint(url)
        self.assertEqual(endpoint("http://localhost/v1/chat/completions/")[1], "/v1/chat/completions")

    def test_skip_mismatch_and_failed(self):
        def report(**kwargs):
            r = dict(summarize(1, demo(1, "b")), **kwargs)
            return dict(schema=1, synthetic=True, workload={"requests": 128}, levels=[r])
        for changes in (dict(length_id="other"), dict(ok=120), dict(peak=0), dict(limited=3)):
            b = report(**changes)
            compare(b, report())
            self.assertNotIn("p95", b["levels"][0]["change"])
            self.assertEqual(b["levels"][0]["change"]["regression"], "ok" in changes)
        with self.assertRaises(ValueError):
            compare(report(), dict(report(), synthetic=False))
        with self.assertRaises(ValueError):
            compare(report(), report(p95=-1))

    def test_no_budget_match(self):
        s = summarize(1, demo(1, "a"))
        self.assertFalse(diagnose([s], 1)["band"])
        self.assertIsNone(diagnose([s], 200)["knee"])

    def test_gain_can_recover(self):
        rows = [dict(c=c, peak=c, tps=t, ok=20, count=20, p95=100)
                for c, t in [(1, 100), (2, 100), (4, 110)]]
        self.assertEqual(diagnose(rows, 500)["rebound"], 4)
        rows[2]["ok"] -= 1
        self.assertIsNone(diagnose(rows, 500)["rebound"])
        self.assertEqual(diagnose(rows, 500)["knee"], 2)
