#!/usr/bin/env python3
"""Read-only Prometheus incident snapshot and time-window comparison."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

METRIC = re.compile(r"^[a-zA-Z_:][a-zA-Z0-9_:]*$")
LABEL = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*$")
WINDOW = re.compile(r"^[1-9][0-9]*[smhd]$")
FIELDS = ("requests", "known_statuses", "server_errors", "p95_seconds")


class SnapshotError(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Prometheus:
    """Only GET /api/v1/query, no changes to Prometheus or monitored systems."""

    def __init__(self, url, timeout=10):
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https") or not parts.hostname or parts.username or parts.password or parts.query or parts.fragment:
            raise SnapshotError("URL must be an HTTP(S) base URL without credentials, query or fragment.")
        self.url = url.rstrip("/")
        self.timeout = timeout
        self.opener = build_opener(NoRedirect())

    def query(self, expression, at):
        endpoint = self.url + "/api/v1/query?" + urlencode({"query": expression, "time": at})
        try:
            with self.opener.open(Request(endpoint, headers={"Accept": "application/json"}), timeout=self.timeout) as response:
                raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise SnapshotError("Response exceeded 2 MB")
            payload = json.loads(raw)
        except HTTPError as exc:
            raise SnapshotError(f"HTTP {exc.code}") from None
        except (URLError, TimeoutError, OSError, UnicodeError, ValueError) as exc:
            raise SnapshotError(f"Request failed ({type(exc).__name__})") from None
        if not isinstance(payload, dict) or payload.get("status") != "success":
            raise SnapshotError("Prometheus returned an unsuccessful response")
        data = payload.get("data", {})
        if not isinstance(data, dict) or data.get("resultType") != "vector":
            raise SnapshotError("Expected an instant vector")
        results = data.get("result")
        if not isinstance(results, list):
            raise SnapshotError("Missing result vector")
        if not results:
            return None
        if len(results) != 1:
            raise SnapshotError("Expected one aggregated series")
        try:
            val = float(results[0]["value"][1])
        except (KeyError, IndexError, TypeError, ValueError):
            raise SnapshotError("Malformed sample") from None
        return val if math.isfinite(val) else None


def parse_matcher(text):
    key, sep, value = text.partition("=")
    if not sep or not LABEL.fullmatch(key) or key == "__name__":
        raise argparse.ArgumentTypeError("Matcher must be label=value (not __name__)")
    return key, value


def expressions(counter, histogram, status, matchers, window):
    if not METRIC.fullmatch(counter) or not METRIC.fullmatch(histogram):
        raise ValueError("Invalid metric name")
    if not LABEL.fullmatch(status) or status == "__name__":
        raise ValueError("Invalid status label")
    if not WINDOW.fullmatch(window):
        raise ValueError("Window must be a positive duration such as 5m")
    if len({key for key, _ in matchers}) != len(matchers):
        raise ValueError("Duplicate matchers")
    if status in {key for key, _ in matchers}:
        raise ValueError("Do not filter the status label: the report needs the full denominator")
    if "le" in {key for key, _ in matchers}:
        raise ValueError("Do not filter histogram bucket boundaries")

    def select(metric, extra=""):
        parts = [f"{key}={json.dumps(value, ensure_ascii=False)}" for key, value in matchers]
        if extra:
            parts.append(extra)
        return metric + ("{" + ",".join(parts) + "}" if parts else "")

    total = select(counter)
    known = select(counter, f'{status}=~"[1-5][0-9][0-9]"')
    errors = select(counter, f'{status}=~"5[0-9][0-9]"')
    buckets = select(histogram + "_bucket")
    return {
        "requests": f"sum(increase({total}[{window}]))",
        "known_statuses": f"sum(increase({known}[{window}]))",
        "server_errors": f"sum(increase({errors}[{window}]))",
        "p95_seconds": f"histogram_quantile(0.95, sum by (le) (rate({buckets}[{window}])))",
    }


def summarize(values, problems):
    result = dict(values)
    total, known, errors = (result.get(k) for k in FIELDS[:3])
    # An absent 5xx series is common before the first error. Only interpret it
    # as zero when known-status traffic exists and the query itself succeeded.
    if errors is None and "server_errors" not in problems and known is not None and known > 0:
        result["server_errors"] = errors = 0.0
    result["status_coverage_pct"] = 100 * known / total if total is not None and total > 0 and known is not None and 0 <= known <= total else None
    result["server_error_pct"] = 100 * errors / known if known is not None and known > 0 and errors is not None and 0 <= errors <= known else None
    if total == 0:
        result["p95_seconds"] = None
    notes = []
    if total is None:
        notes.append("Request telemetry missing; do not infer health.")
    elif total == 0:
        notes.append("No observed traffic in this window; no meaningful error rate.")
    if result["status_coverage_pct"] is None:
        notes.append("Status coverage cannot be established.")
    elif result["status_coverage_pct"] < 100:
        notes.append("Some requests lack a recognized HTTP status.")
    if result["server_error_pct"] is None:
        notes.append("5xx rate unavailable.")
    if result["p95_seconds"] is None:
        notes.append("Latency quantile unavailable (verify histogram and traffic).")
    if problems:
        notes.append("One or more metric queries failed; inspect errors.")
    result["query_errors"] = problems
    result["notes"] = notes
    return result


def collect(client, queries, at):
    values, problems = {}, {}
    for field, query in queries.items():
        try:
            values[field] = client.query(query, at)
        except SnapshotError as exc:
            values[field] = None
            problems[field] = str(exc)
    return summarize(values, problems)


def utc(at):
    return dt.datetime.fromtimestamp(at, dt.timezone.utc).isoformat(timespec="seconds")


def report(current, baseline, at, offset, window, queries):
    return {
        "window": window,
        "current_end_utc": utc(at),
        "baseline_end_utc": utc(at - offset),
        "current": current,
        "baseline": baseline,
        "promql": queries,
    }


def fmt(value, unit=""):
    return "N/A" if value is None else f"{value:,.2f}{unit}"


def markdown(data):
    lines = [
        "# SRE incident snapshot",
        "",
        f"Window: {data['window']} | Current end: {data['current_end_utc']} | Baseline end: {data['baseline_end_utc']}",
        "",
        "| Signal | Baseline | Current |",
        "|---|---:|---:|",
    ]
    for key, name, unit in (
        ("requests", "Estimated requests", ""),
        ("known_statuses", "Requests with known status", ""),
        ("status_coverage_pct", "Status coverage", "%"),
        ("server_errors", "Estimated 5xx responses", ""),
        ("server_error_pct", "5xx / known statuses", "%"),
        ("p95_seconds", "p95 duration", " s"),
    ):
        lines.append(f"| {name} | {fmt(data['baseline'].get(key), unit)} | {fmt(data['current'].get(key), unit)} |")
    for section in ("baseline", "current"):
        item = data[section]
        if item["notes"] or item["query_errors"]:
            lines.extend(["", f"## {section.title()} caveats"])
            lines.extend("- " + note for note in item["notes"])
            lines.extend(f"- {field}: {error}" for field, error in item["query_errors"].items())
    lines.extend(["", "Use this snapshot to form a hypothesis, not to declare recovery. Confirm the user-facing path, correlate logs/traces, and repeat after mitigation.", "", "## PromQL", ""])
    for field, query in data["promql"].items():
        # A matcher could contain Markdown syntax; keep queries in indented code.
        lines.extend([f"{field}:", "", "    " + query, ""])
    return "\n".join(lines)


def demo():
    queries = expressions("http_requests_total", "http_request_duration_seconds", "status", [], "5m")
    baseline = summarize(dict(zip(FIELDS, [1000, 1000, 3, 0.2])), {})
    current = summarize(dict(zip(FIELDS, [1000, 990, 50, 1.8])), {})
    return report(current, baseline, 1767229200, 3600, "5m", queries)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", help="Use synthetic offline data; no network access")
    parser.add_argument("--url", default="http://127.0.0.1:9090", help="Prometheus base URL")
    parser.add_argument("--counter", default="http_requests_total")
    parser.add_argument("--histogram", default="http_request_duration_seconds", help="Classic histogram base name (without _bucket)")
    parser.add_argument("--status-label", default="status")
    parser.add_argument("--match", type=parse_matcher, action="append", default=[], metavar="LABEL=VALUE")
    parser.add_argument("--window", default="5m")
    parser.add_argument("--baseline-minutes", type=int, default=60)
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.add_argument("--timeout", type=float, default=10)
    args = parser.parse_args(argv)
    if args.baseline_minutes <= 0 or not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("Baseline and timeout must be positive")
    try:
        if args.demo:
            data = demo()
        else:
            queries = expressions(args.counter, args.histogram, args.status_label, args.match, args.window)
            at = int(time.time())
            client = Prometheus(args.url, timeout=args.timeout)
            data = report(collect(client, queries, at), collect(client, queries, at - args.baseline_minutes * 60), at, args.baseline_minutes * 60, args.window, queries)
    except (ValueError, SnapshotError) as exc:
        parser.error(str(exc))
    print(json.dumps(data, indent=2, allow_nan=False) if args.format == "json" else markdown(data))
    return 2 if any(data[section]["query_errors"] for section in ("current", "baseline")) else 0


if __name__ == "__main__":
    sys.exit(main())
