# 0006: Alert on zero real traffic

**Status:** Proposed. Found in testing, not applied.

## Context
Burn-rate alerts measure the share of failed requests. If no requests arrive at all, nothing fails, and the SLO looks perfect. In testing, real traffic was zero for 14 minutes and no alert fired.

## Decision
- Add an alert when real traffic (with the 0004 filter) is zero for 10 minutes:
  `sum(rate(http_requests_total{job="sample-app",handler!="/metrics"}[5m])) == 0`, `for: 10m`, severity page.
- Add `absent()` on the same series, to catch the metric disappearing completely.
- A blackbox probe is the stronger option, but it adds another exporter, so it's left for later.

## Consequences
- Depends on 0004 first. Without the filter, scrapes keep the rate above zero.
- Services with quiet hours would need a lower threshold or a time-based rule. Here loadgen guarantees constant traffic, so zero always means something is wrong.

## Evidence
- No-traffic test (28 Nov): zero real traffic for 14m13s and no SLO alert. The `notraffic` payload holds only the 10 background alerts.
- SLI still reported 0.0667 req/s at 100% success (P2-fault-04).
