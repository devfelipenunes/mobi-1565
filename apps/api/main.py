import logging
import time
from uuid import uuid4
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from mobility.readiness import readiness, ReadinessResponse
from mobility.query_routes import router
from mobility.network_routes import router as network_router

logger = logging.getLogger("mobility")
app = FastAPI(title="Mobi 1565 — Mobility foundation", version="0.1.0")
app.include_router(router)
app.include_router(network_router)
from mobility.static_routes import router as static_router
app.include_router(static_router)
from mobility.operational_routes import router as operations_router
app.include_router(operations_router)
from mobility.cco_geometry import router as cco_geometry_router
app.include_router(cco_geometry_router)
from mobility.cco_replay import router as cco_replay_router
app.include_router(cco_replay_router)
from mobility.cco_intelligence import router as cco_intelligence_router
app.include_router(cco_intelligence_router)
from mobility.cco_display import router as cco_display_router
app.include_router(cco_display_router)
from mobility.cco_analytics import router as cco_analytics_router
app.include_router(cco_analytics_router)
from mobility.cco_operational_detail import router as cco_detail_router
app.include_router(cco_detail_router)
from mobility.cco_drilldown import router as cco_drilldown_router
app.include_router(cco_drilldown_router)
from mobility.operational_live_routes import router as live_sources_router
app.include_router(live_sources_router)
from mobility.cco_chat import router as cco_chat_router
app.include_router(cco_chat_router)

@app.middleware("http")
async def observe(request: Request, call_next):
    started = time.monotonic()
    request_id = uuid4().hex
    request.state.request_id = request_id
    try:
        response = await call_next(request)
    except Exception:
        logger.error("request_id=%s method=%s status=500 elapsed_ms=%d",request_id,request.method,int((time.monotonic()-started)*1000))
        raise
    response.headers["X-Request-ID"] = request_id
    route = request.scope.get("route")
    template = getattr(route,"path","unmatched")
    logger.info("request_id=%s method=%s route=%s status=%d elapsed_ms=%d",request_id,request.method,template,response.status_code,int((time.monotonic()-started)*1000))
    return response

@app.get("/health")
def health():
    return {"status":"ok","service":"mobility-api","scope":"foundation","upstream_checked":False}

@app.exception_handler(Exception)
async def unexpected_error(request: Request, exc: Exception):
    # Do not expose exception text, paths, query parameters or upstream secrets.
    request_id = getattr(request.state, "request_id", None) or uuid4().hex
    return JSONResponse(
        {"detail": "Internal server error", "request_id": request_id},
        status_code=500, headers={"X-Request-ID": request_id, "Cache-Control": "no-store"},
    )

@app.get("/ready", response_model=ReadinessResponse, responses={503: {"model": ReadinessResponse}})
def ready():
    result = readiness()
    return JSONResponse(result.model_dump(), status_code=200 if result.status == "ready" else 503,
                        headers={"Cache-Control": "no-store"})

@app.get("/version")
def version():
    return {"service":"mobility-api","api_version":app.version}
