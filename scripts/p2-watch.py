#!/usr/bin/env python3
# Polls Prometheus every 15s, prints SLO alert states and key ratios (UTC).
import json, os, time, urllib.parse, urllib.request
from datetime import datetime, timezone

PROM = os.environ.get("PROM", "http://localhost:30090").rstrip("/")
ERR_Q = "slo:error_ratio:rate5m or vector(0)"
P95_Q = "slo:latency_p95:rate5m"
RPS_Q = "slo:requests:rate5m"
UP_Q = 'min(up{job="sample-app"})'

def get(path, params):
    url = PROM + path + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=10) as r:
        return json.load(r)

def val(query):
    try:
        res = get("/api/v1/query", {"query": query})["data"]["result"]
        return f"{float(res[0]['value'][1]):.5f}" if res else "empty"
    except Exception:
        return "err"

last = {}
while True:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    try:
        states = {}
        for g in get("/api/v1/rules", {"type": "alert"})["data"]["groups"]:
            if "slo-burn-rate-rules" in g.get("file", ""):
                for r in g["rules"]:
                    states[r["name"]] = r.get("state", "?")
        line = " ".join(f"{k}={v}" for k, v in sorted(states.items())) or "NO SLO RULES MATCHED"
        print(f"{now} {line} err5m={val(ERR_Q)} p95={val(P95_Q)} rps={val(RPS_Q)} up={val(UP_Q)}", flush=True)
        for k, v in sorted(states.items()):
            if k in last and last[k] != v:
                print(f"{now} CHANGE {k}: {last[k]} -> {v}", flush=True)
        last = states
    except Exception as e:
        print(f"{now} ERROR {e}", flush=True)
    time.sleep(15)
