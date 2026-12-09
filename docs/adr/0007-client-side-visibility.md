# 0007: Client-side visibility for pod restarts

**Status:** Partly applied. Client timeout and logging done (8 Dec 2026), the rest proposed.

## Context
On 29 Nov, deleting the sample-app pod caused no alert. `up` stayed 1 and the replacement was Running within a second. But the request rate showed about 130 seconds of load-generator traffic simply missing (likely). The load generator sent its errors to `/dev/null`, so nobody saw why.

## Decision
- **Applied:** loadgen v2 uses `wget -T 5` (5 second timeout) and logs every failure with a timestamp. Alloy ships those logs to Loki (0003).
- **Proposed:** a readiness probe and a short preStop delay on sample-app, so it stops getting traffic before it shuts down.
- **Proposed:** 2 replicas.
- **Proposed:** a blackbox or synthetic probe alert, so the failure shows up even without client logs.

## Consequences
- The timeout caps a stuck request at 5 seconds instead of about 2 minutes, and failures are now visible and searchable.
- Requests still fail during a restart until the probe, preStop and replicas are in place.

## Evidence
- 29 Nov: rps dropped from 4.94 to about 2.75 with no alert (P2-fault-06).
- 8 Dec, same test with loadgen v2: 4 "Connection refused" and 1 "download timed out" within 6 seconds of the delete, all found with `{app="loadgen"} |= "FAIL"` (P2-loki-06, P2-fault-07, `evidence/logs/p2-loki-stall-fail.json`).
