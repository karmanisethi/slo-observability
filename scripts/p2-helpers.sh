q () 
{ 
    curl -sG "$PROM/api/v1/query" --data-urlencode "query=$1" | python3 -c '
import sys, json
d = json.load(sys.stdin)
res = d.get("data", {}).get("result", [])
if not res:
    print("  EMPTY", d.get("error", ""))
for r in res:
    print(" ", r["metric"] or "{}", r["value"][1])
'
}
flog () 
{ 
    echo "$(date -u '+%Y-%m-%d %H:%M:%S UTC') $*" | tee -a ~/p2-fault-times.log
}
grab () 
{ 
    ts=$(date -u +%Y%m%dT%H%M%SZ);
    curl -s localhost:9093/api/v2/alerts > ~/p4-payloads/am-v2-alerts-$1-$ts.json;
    curl -s "$PROM/api/v1/alerts" > ~/p4-payloads/prom-v1-alerts-$1-$ts.json;
    flog "payload saved: $1";
    python3 -c 'import json,sys; print("AM alerts:", [a["labels"]["alertname"] for a in json.load(open(sys.argv[1]))])' ~/p4-payloads/am-v2-alerts-$1-$ts.json
}
export PROM=http://localhost:30090
