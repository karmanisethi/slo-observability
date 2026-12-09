# 0003: Loki as a single binary, with Grafana Alloy shipping logs

**Status:** Accepted, built (8 Dec 2026)

## Context
Metrics could not explain the pod-crash blind spot (see 0007). I needed logs from the load generator, on an 8 GB box that already runs the Prometheus stack, using a setup I can explain end to end.

## Decision
- **Loki 3.6.20** (chart 7.7.0) in SingleBinary mode: one pod, filesystem storage, caches off, no S3. The chart defaults to SimpleScalable, so SingleBinary is set explicitly.
- **Grafana Alloy v1.22.0** (chart 1.16.0) as a DaemonSet that reads the node's `/var/log/pods` files. Promtail reached end of life on 2 March 2026, so Alloy is the supported agent.
- Loki added to Grafana with a ConfigMap labelled `grafana_datasource="1"`, so there was no Grafana restart.
- Both chart versions pinned.
- OpenTelemetry tracing was not added. It fits P3 better.

## Consequences
- About 0.3 to 0.4 GiB extra RAM.
- Not highly available and not durable, the same as 0002.
- Alloy backfills existing log files. Loki rejects lines older than 7 days with "timestamp too old".

## Evidence
- RAM before and after: P2-loki-01, P2-loki-03.
- Data source connected: P2-loki-04. First logs: P2-loki-05.
- `{app="loadgen"} |= "FAIL"` found the pod-crash failures: P2-loki-06.
