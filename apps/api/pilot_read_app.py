"""Dedicated restricted read-only pilot host; not the public Vercel service."""
import os
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from mobility.operational_live_routes import router

@asynccontextmanager
async def lifespan(app):
    if len(os.getenv("MOBILITY_PILOT_READ_TOKEN",""))<32:
        raise RuntimeError("configure a strong pilot read token")
    db=os.getenv("MOBILITY_OPERATIONAL_DB")
    if not db or not Path(db).is_file():
        raise RuntimeError("configure an existing persistent database")
    if os.getenv("MOBILITY_PILOT_READ_URL"):
        raise RuntimeError("dedicated read host cannot proxy upstream")
    yield

app=FastAPI(title="Rio Integra — restricted pilot host",lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
app.include_router(router)
