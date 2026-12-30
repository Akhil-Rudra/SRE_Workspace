# SRE incident snapshot

Window: 5m | Current end: 2026-01-01T01:00:00+00:00 | Baseline end: 2026-01-01T00:00:00+00:00

| Signal | Baseline | Current |
|---|---:|---:|
| Estimated requests | 1,000.00 | 1,000.00 |
| Requests with known status | 1,000.00 | 990.00 |
| Status coverage | 100.00% | 99.00% |
| Estimated 5xx responses | 3.00 | 50.00 |
| 5xx / known statuses | 0.30% | 5.05% |
| p95 duration | 0.20 s | 1.80 s |

## Current caveats
- Some requests lack a recognized HTTP status.

Use this snapshot to form a hypothesis, not to declare recovery. Confirm the user-facing path, correlate logs/traces, and repeat after mitigation.

## PromQL

requests:

    sum(increase(http_requests_total[5m]))

known_statuses:

    sum(increase(http_requests_total{status=~"[1-5][0-9][0-9]"}[5m]))

server_errors:

    sum(increase(http_requests_total{status=~"5[0-9][0-9]"}[5m]))

p95_seconds:

    histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket[5m])))

