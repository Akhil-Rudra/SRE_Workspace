# SRE Snapshot

A small, read-only Python CLI for the first five minutes of an HTTP incident. It captures a current Prometheus window and a historical baseline, then produces a Markdown or JSON evidence report. No production samples, credentials, Kubernetes write access or Python dependencies are required.

## Why this exists

A change in raw error count is not enough to conclude that a service is worse. A missing series is not proof of health, and averaging p95 values across replicas is misleading. SRE Snapshot puts traffic, status coverage, error rate, and a histogram-based latency quantile side by side with explicit data-quality caveats. It is an investigation aid, not an alerting system.

## Quick start

Python 3.10 or newer; no installation needed.

```bash
python3 sre_snapshot.py --demo
python3 sre_snapshot.py --demo --format json
python3 -m unittest discover -s tests -v
```

The offline demo includes only synthetic numbers; it never accesses a live server. See [examples/synthetic-report.md](examples/synthetic-report.md).

## Connect to a real Prometheus server

If Prometheus is deployed in Kubernetes and you have permission to read it, use a local port-forward (adjust namespace and service to your setup):

```bash
kubectl -n monitoring port-forward svc/prometheus 9090:9090
```

In another terminal:

```bash
python3 sre_snapshot.py --url http://127.0.0.1:9090 \
  --counter http_requests_total \
  --histogram http_request_duration_seconds \
  --status-label status --match job=orders \
  --window 5m --baseline-minutes 60 > incident.md
```

Specify the metric names and labels used by your app. The classic histogram base name excludes the `_bucket` suffix. Matchers are exact and can be repeated; avoid per-request labels. Use filters common to both metric families (for example, a service or job label) and include all status codes. Use `--format json` for programmatic consumption.

The endpoint must be reachable over a trusted HTTP(S) connection; use an approved local proxy if authentication is necessary. The first release does not accept credentials or follow redirects. It makes only GET requests to `/api/v1/query`. It performs no changes to the monitored system.

## What the report means

| Signal | How to interpret it |
| --- | --- |
| Estimated requests | Sum of counter increases over the window; Prometheus extrapolation can produce fractional estimates. |
| Status coverage | Recognized HTTP statuses / all observed requests. Missing statuses are not successful requests. |
| 5xx rate | 5xx responses / requests with recognized status. 4xx is not part of this numerator. |
| p95 | Approximate 95th percentile from compatible classic histogram buckets aggregated by `le` before computing the quantile. Not an exact observed duration. |

The comparison uses a single timestamp for all current queries and a fixed historical timestamp for all baseline queries. Both use the same window. Choose a baseline farther back than the window if you want non-overlapping windows. Account for changes to workload, deploys, and scrape availability. Aggregation assumes consistent classic histogram bucket boundaries and units (seconds).

A successful query may return no samples; N/A means unavailable. An absent 5xx series is interpreted as zero only if the query succeeds and known-status traffic exists. This relies on the instrumentation recording all relevant responses correctly. Zero traffic does not establish service health. Partial query failures are captured in the report and return exit code 2. Successful queries return 0, even if telemetry is missing; inspect the report caveats.

## Incident workflow

1. Save a baseline snapshot before changing anything, if possible.
2. Look at traffic, coverage, 5xx rate and p95 together. High p95 with stable error rates suggests a latency investigation; a 5xx increase suggests inspecting failures and dependencies.
3. Check the actual user path and use logs/traces to narrow the cause. A slow function is not automatically a slow database query.
4. Apply a mitigation only with the appropriate authorization. Repeat the snapshot through the same user path and document any remaining uncertainty. A quiet alert by itself does not prove recovery.

## Testing and contributing

Run the test command above. Tests include a local fake Prometheus HTTP server, query errors, absent data, denominator handling, fixed comparison windows and offline output. It is not a full integration test against a real Prometheus deployment; contributions adding verified integration coverage are welcome.

Useful next improvements: 4xx breakdown, histogram compatibility checks, additional signal adapters, reusable runbooks and a sample instrumented service. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT. See [LICENSE](LICENSE). This is an early-stage project; adoption and impact have not been established.
