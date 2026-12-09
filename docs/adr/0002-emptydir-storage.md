# 0002: Keep emptyDir storage on the dev box

**Status:** Accepted for a dev box, with known limits (28 Nov 2026)

## Context
kube-prometheus-stack was installed with chart defaults, so Prometheus stores its data on emptyDir (no PersistentVolumeClaim), with 10 days of retention. The box is a single-node kind cluster that gets stopped between sessions.

## Decision
Keep emptyDir and don't change retention. Avoid anything that recreates the monitoring pods: no `helm upgrade` of kube-prom, and the Loki data source was added through a ConfigMap picked up by Grafana's sidecar instead of an upgrade.

## Consequences
- Data survives an instance stop and start, because the pods restart rather than get recreated.
- Data is lost if the Prometheus pod is deleted or the chart is upgraded. No TSDB backup is possible.
- Windowed numbers shift after a stop, because the windows hold fewer requests.
- For production: a PVC on a real StorageClass, or remote write to long-term storage.

## Evidence
- No PVCs found in the 28 Nov storage check.
- The 28 Nov error peak (err5m 0.3497) was still queryable on 29 Nov, and the same pods were running on 8 Dec.
- `helm list` shows kube-prom still at revision 1, never upgraded.
- The 3d error budget moved from about -100% to about -150% after a 16h stop, with no new errors.
