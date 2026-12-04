"""Prometheus metrics and JSON request logs for the FastAPI app (INF 345, Week 12).

Adapted from the course's Flask starter: the same two metric names and labels, so the
course's queries and the M6 marker work unchanged.

In app/main.py, right after app = FastAPI():

    from app.metrics import add_metrics
    add_metrics(app)
"""
import json
import sys
import time

from fastapi import Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

# A counter only ever goes up: how many requests were served.
REQUESTS = Counter("http_requests_total", "Requests served, by method, route and status code.",
                   ["method", "route", "code"])

# A histogram sorts each duration into buckets, so a percentile (p95) can be computed later
# and added up across Pods. An average would hide the one slow request in a hundred.
DURATION = Histogram("http_request_duration_seconds", "Time to answer a request, in seconds.",
                     ["method", "route"])


def _route(request: Request) -> str:
    # The route TEMPLATE FastAPI matched ("/notes/{id}"), never request.url.path
    # ("/notes/42"): one label value per URL would make one time series per URL, forever.
    route = request.scope.get("route")
    return getattr(route, "path", None) or "unmatched"


def add_metrics(app):
    @app.middleware("http")
    async def _record(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        seconds = time.perf_counter() - start
        route = _route(request)
        REQUESTS.labels(request.method, route, str(response.status_code)).inc()
        DURATION.labels(request.method, route).observe(seconds)
        # One JSON object per line, on stdout: `kubectl logs ... | jq` and Loki can read it.
        sys.stdout.write(json.dumps({"level": "info", "msg": "request", "method": request.method,
                                     "route": route, "status": response.status_code,
                                     "duration_s": round(seconds, 4)}) + "\n")
        sys.stdout.flush()
        return response

    @app.get("/metrics")
    def metrics():
        return Response(generate_latest(), headers={"Content-Type": CONTENT_TYPE_LATEST})
