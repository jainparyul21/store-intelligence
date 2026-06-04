import builtins; setattr(builtins, "NaN", float("nan"))
NaN = float("nan")
"""
Store Intelligence API — Brigade Road, Bangalore
FastAPI backend serving CCTV + POS analytics
"""

import logging
import os
from datetime import datetime
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import json
import math

from routes.metrics import router as metrics_router
from routes.funnel import router as funnel_router
from routes.anomalies import router as anomalies_router
from routes.events import router as events_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Custom JSON encoder that converts NaN/Inf to null
class SafeJSONResponse(JSONResponse):
    def render(self, content) -> bytes:
        return json.dumps(
            content,
            allow_nan=False,
            default=lambda o: None if (isinstance(o, float) and (math.isnan(o) or math.isinf(o))) else str(o)
        ).encode("utf-8")


app = FastAPI(
    title="Store Intelligence API",
    description="Real-time store analytics from CCTV + POS data — Purplle Brigade Road",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    default_response_class=SafeJSONResponse,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(metrics_router,   tags=["Metrics"])
app.include_router(funnel_router,    tags=["Funnel"])
app.include_router(anomalies_router, tags=["Anomalies"])
app.include_router(events_router,    tags=["Events"])


@app.get("/health", tags=["System"])
def health():
    return {"status": "ok", "service": "Store Intelligence API", "timestamp": datetime.now().isoformat()}


@app.get("/", tags=["System"])
def root():
    return {
        "message": "Store Intelligence API is running",
        "endpoints": {
            "/health":         "Health check",
            "/metrics":        "Core KPIs — footfall, dwell, conversion, sales",
            "/metrics/hourly": "Hourly breakdown",
            "/metrics/zones":  "Per-zone analytics",
            "/funnel":         "Customer journey funnel",
            "/anomalies":      "Rule + ML anomaly detection",
            "/events":         "Raw event log",
            "/persons":        "Tracked persons",
            "/docs":           "Interactive API docs (Swagger)",
        },
    }
NaN = float('nan') 
NaN = float('nan') 
