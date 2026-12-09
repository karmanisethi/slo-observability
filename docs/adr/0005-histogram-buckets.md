# 0005: Add histogram buckets above 1 second

**Status:** Proposed. Found in testing, not applied.

## Context
The app's latency histogram only has buckets at 0.1, 0.5, 1.0 and +Inf seconds. `histogram_quantile` cannot report past the highest finite bucket, so any P95 above 1s shows as exactly 1.0. Values inside a bucket are interpolated, not measured.

## Decision
Use buckets 0.05, 0.1, 0.25, 0.5, 0.75, 1, 2.5 and 5 seconds. That gives more detail around the 0.5s target and room to report slow requests up to 5s.

## Consequences
- P95 is reported accurately up to 5s.
- About twice as many histogram series per handler, method and status. That's fine at this scale, but buckets shouldn't be added freely on high-traffic services.
- Needs an app change, an image rebuild and a redeploy.

## Evidence
- During the latency test, about 12.6% of requests took over 1s, so P95 sat flat at 1.0 (P2-fault-02).
- The real P95 was about 1.3s, worked out from the fault's 0.5 to 1.5s spread.
- The baseline P95 of 0.095s is interpolation inside the 0 to 0.1 bucket.
