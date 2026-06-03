"""
Prometheus metrics middleware and endpoint.
"""
from __future__ import annotations

import re
import time

from fastapi import Request, Response
from prometheus_client import (
    CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest,
)
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response as StarletteResponse

REQUEST_COUNT = Counter("http_requests_total", "Total HTTP requests", ["method", "endpoint", "status"])
REQUEST_LATENCY = Histogram("http_request_duration_seconds", "Latency", ["method", "endpoint"],
                            buckets=[.01, .05, .1, .25, .5, 1, 2.5, 5, 10])
ACTIVE_REQUESTS = Gauge("http_active_requests", "Active requests")
RECOGNITION_LATENCY = Histogram("face_recognition_seconds", "Recognition latency",
                                buckets=[.1, .5, 1, 2, 5])
ATTENDANCE_COUNT = Counter("attendance_marked_total", "Attendance events", ["status"])
ERROR_COUNT = Counter("http_errors_total", "Error count", ["status"])

_UUID_RE = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.I)


class MetricsMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        path = _UUID_RE.sub("{id}", request.url.path)
        ACTIVE_REQUESTS.inc()
        start = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            REQUEST_COUNT.labels(request.method, path, "500").inc()
            ERROR_COUNT.labels("500").inc()
            raise
        finally:
            ACTIVE_REQUESTS.dec()
        elapsed = time.perf_counter() - start
        REQUEST_LATENCY.labels(request.method, path).observe(elapsed)
        REQUEST_COUNT.labels(request.method, path, str(response.status_code)).inc()
        if response.status_code >= 400:
            ERROR_COUNT.labels(str(response.status_code)).inc()
        return response


async def metrics_endpoint(request: Request) -> StarletteResponse:
    return StarletteResponse(generate_latest(), media_type=CONTENT_TYPE_LATEST)
