# 0004: Exclude /metrics scrapes from the SLI

**Status:** Proposed. Found in testing, not applied.

## Context
The recording rules count every request in `http_requests_total`, including Prometheus scraping `/metrics` every 15 seconds. Those scrapes always succeed, so they pad the success rate and hide a total loss of real traffic.

## Decision
Add `handler!="/metrics"` to the request and error recording rules, so the SLI only counts requests from users.

## Consequences
- The SLI shows real user traffic only.
- With zero users the ratio has nothing to divide, so it goes empty instead of showing 100%. That has to be paired with a zero-traffic alert (0006). Dashboards already use `or vector(0)` for empty results.

## Evidence
- 57,600 scrapes counted in the 10-day baseline.
- With zero real users, the SLI still showed 0.0667 req/s (exactly one per 15s) at 100% success (P2-fault-04).
