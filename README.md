# slo-observability

SLO-based alerting for a small FastAPI service on Kubernetes, with Prometheus, Grafana, Alertmanager and Loki, all installed with Helm on a single-node kind cluster. I set a 99.9% availability SLO, built multi-window multi-burn-rate alerts for it, then broke the service on purpose to measure how fast the alerts fire and to find what they miss.

The headline: error spikes page in 3m27s, a slow burn raises a ticket without waking anyone, and three things go completely unnoticed (zero traffic, pod restarts and latency over 1 second). Each one is written up as an ADR.

## Architecture

```mermaid
flowchart LR
  subgraph kind["kind cluster karmani-p2, namespace monitoring"]
    LG["loadgen<br/>GET / every 0.2s"] --> APP["sample-app<br/>FastAPI + /metrics"]
    WT["worktraffic<br/>test traffic to /api/work"] --> APP
    PROM["Prometheus<br/>recording + burn-rate rules"] -->|scrape every 15s| APP
    PROM --> AM["Alertmanager<br/>receiver: null"]
    ALLOY["Alloy DaemonSet<br/>reads /var/log/pods"] --> LOKI["Loki<br/>single binary"]
    GRAF["Grafana<br/>SLO Burn Down dashboard"] --> PROM
    GRAF --> LOKI
  end
  LG -. pod logs .-> ALLOY
```

## SLO and alerts

| Item | Value |
|---|---|
| SLO | 99.9% availability over 28 days, P95 latency under 0.5s |
| Fast burn (page) | error ratio over 14.4x budget on 1h AND 5m, `for: 2m` |
| Slow burn (ticket) | over 1x budget on 3d AND 6h, `for: 1h` |
| Latency (page) | P95 over 0.5s, `for: 5m` |

Why two tiers and not three: [ADR 0001](docs/adr/0001-two-tier-burn-rate.md).

## Versions

| Component | Version |
|---|---|
| Host | EC2 t3.large, Ubuntu 24.04 |
| kind | v0.30.0 |
| kubectl | v1.37.1 |
| Helm | v3.22.0 |
| kube-prometheus-stack chart | 91.5.1 (operator v0.94.1, Grafana 13.2.2) |
| Loki chart | 7.7.0 (Loki 3.6.20) |
| Alloy chart | 1.16.0 (Alloy v1.22.0) |
| sample-app | python:3.12-slim, fastapi 0.115.0, uvicorn 0.30.6, prometheus-fastapi-instrumentator 7.0.0 |

## Reproduce

Run from the repo root, with Docker, kind, kubectl and Helm installed.

```bash
# cluster
kind create cluster --name karmani-p2 --config k8s/kind-config.yaml

# Prometheus, Grafana, Alertmanager
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm install kube-prom prometheus-community/kube-prometheus-stack --version 91.5.1 \
  --namespace monitoring --create-namespace \
  --set grafana.service.type=NodePort --set grafana.service.nodePort=30080 \
  --set prometheus.service.type=NodePort --set prometheus.service.nodePort=30090

# sample app and traffic
docker build -t sample-app:v1 sample-app/
kind load docker-image sample-app:v1 --name karmani-p2
kubectl apply -f sample-app/deploy.yaml -f sample-app/servicemonitor.yaml
kubectl apply -f k8s/loadgen-deploy.yaml

# SLO rules
kubectl apply -f monitoring/slo-rules.yaml

# logs
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update
helm install loki grafana/loki --version 7.7.0 -n monitoring -f monitoring/loki-values.yaml
helm install alloy grafana/alloy --version 1.16.0 -n monitoring -f monitoring/alloy-values.yaml
kubectl apply -f monitoring/grafana-loki-datasource.yaml
```

Grafana is on port 30080 and Prometheus on 30090. Import `dashboards/slo-burn-down.json` in Grafana.

Faults (they only affect `/api/work`, so start test traffic first):

```bash
kubectl -n monitoring run worktraffic --image=busybox:1.36 --restart=Never -- sh -c \
  'for n in 1 2; do (while true; do wget -q -O /dev/null http://sample-app:8000/api/work 2>/dev/null; sleep 0.2; done) & done; wait'

kubectl -n monitoring port-forward svc/sample-app 8000:8000 &
curl -X POST localhost:8000/fault/errors/on      # 50% of /api/work returns 500
curl -X POST localhost:8000/fault/latency/on     # /api/work sleeps 0.5 to 1.5s
```

Use `/off` to stop a fault. `scripts/` has the helpers I used: `p2-watch.py` polls alert state every 15s, and `p2-helpers.sh` saves alert payloads.

## Results

Baseline: 100% availability over a 10-day synthetic-load run, 0 errors in about 4.19M requests. This is a 10-day measurement, not a 28-day SLO result.

| Test | What happened | Time to alert | Time to clear |
|---|---|---|---|
| Error spike (50% of `/api/work`) | Fast burn paged | 3m27s | 5m31s |
| Latency (0.5 to 1.5s on `/api/work`) | Latency alert paged | 7m19s | 3m56s |
| Slow burn (about 1% errors) | Ticket raised, no page | 1h21m46s | not measured |
| Zero real traffic for 14m13s | **No alert** | blind spot | [ADR 0006](docs/adr/0006-zero-traffic-alerting.md) |
| Pod deleted | **No alert**, about 130s of client traffic lost (likely) | blind spot | [ADR 0007](docs/adr/0007-client-side-visibility.md) |

Alert times come from Prometheus and Alertmanager timestamps. Alert payloads for every test are in `evidence/payloads/`.

## What testing found

- **Scrapes count as traffic.** Prometheus scraping `/metrics` kept the SLI at 100% with zero users. [ADR 0004](docs/adr/0004-sli-handler-filter.md)
- **P95 can't go past 1 second.** The top histogram bucket is 1.0, so a real P95 of about 1.3s showed as 1.0. [ADR 0005](docs/adr/0005-histogram-buckets.md)
- **Zero traffic is silent.** No requests means no failures, so the SLO looks perfect. [ADR 0006](docs/adr/0006-zero-traffic-alerting.md)
- **Pod restarts are invisible server side.** Loki showed the client side: 4 refused connections and 1 timeout within 6 seconds of the delete. [ADR 0007](docs/adr/0007-client-side-visibility.md)
- **Multi-window alerting works.** During the slow burn, the 5m fast burn line touched 14.7x, but the 1h window stayed under 14.4x, so nothing paged. [ADR 0001](docs/adr/0001-two-tier-burn-rate.md)

Storage and logging choices: [ADR 0002](docs/adr/0002-emptydir-storage.md), [ADR 0003](docs/adr/0003-loki-single-binary-with-alloy.md).

## Screenshots

Grafana shows IST (UTC + 5:30). Logs and the tables above use UTC.

| | |
|---|---|
| ![Baseline](docs/images/01-baseline.png) | Baseline before fault injection: 100% success, full budget, burn rates at 0. |
| ![Fast burn](docs/images/02-fast-burn.png) | Error fault: success drops to about 65%, the 5m burn peaks near 350x and the 1h near 105x, and the page fires. |
| ![All tests](docs/images/03-dashboard-fault-tests.png) | All 5 panels during the error and latency tests. |
| ![P95 cap](docs/images/04-p95-bucket-cap.png) | P95 jumps from 95ms to a flat 1.0s, the top bucket, not the real value. |
| ![Zero traffic](docs/images/05-zero-traffic-sli.png) | Zero real users, but the SLI still reports scrape traffic at 100% success. |
| ![Slow burn](docs/images/06-slow-burn-dashboard.png) | About 1% errors: slow burn crosses 1x, the 5m line touches 14.4x once, and the 1h window blocks the page. |
| ![Pod crash](docs/images/07-pod-crash-no-alert.png) | Pod deleted: `up` never dropped and no alert fired, only an rps dip. |
| ![Loki](docs/images/08-loki-stall-fail.png) | `{app="loadgen"} \|= "FAIL"` in Loki: the client failures behind the pod-crash dip. |

## Repo layout

```
sample-app/       FastAPI app, Dockerfile, Deployment, Service, ServiceMonitor
k8s/              kind config, load generator
monitoring/       SLO rules, Loki and Alloy values, Grafana data source
dashboards/       SLO Burn Down dashboard JSON
scripts/          alert watcher and helper scripts
evidence/         alert payloads and logs from the tests
docs/adr/         architecture decision records
docs/images/      screenshots
```

## Not included

- Alertmanager sends to the `null` receiver, so alerts fire but go nowhere. A real webhook comes in a separate project.
- The fixes in ADRs 0004 to 0006 are proposed, not applied. ADR 0007 is partly applied.
- No distributed tracing.
