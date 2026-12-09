from fastapi import FastAPI, Response
from prometheus_fastapi_instrumentator import Instrumentator
import time, random

app = FastAPI()
Instrumentator().instrument(app).expose(app)

FAULT_MODE = {"errors": False, "latency": False}

@app.get("/")
def root():
    return {"status": "ok"}

@app.get("/api/work")
def work():
    if FAULT_MODE["latency"]:
        time.sleep(random.uniform(0.5, 1.5))
    if FAULT_MODE["errors"] and random.random() < 0.5:
        return Response(content="internal error", status_code=500)
    return {"result": "done"}

@app.post("/fault/{kind}/{state}")
def set_fault(kind: str, state: str):
    if kind not in FAULT_MODE:
        return Response(content="unknown fault kind", status_code=400)
    FAULT_MODE[kind] = (state == "on")
    return {"fault_mode": FAULT_MODE}
