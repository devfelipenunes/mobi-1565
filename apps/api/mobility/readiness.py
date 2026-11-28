"""Offline readiness for the V1 historical demo, not external uptime."""
import os
from functools import lru_cache
from typing import Literal
from pydantic import BaseModel
from .investigation import _catalog
from .cco_geometry import geometry
from .cco_replay import _replay
from .cco_display import network_asset, positions_asset, minute_segment, MINUTE_ASSETS
from .cco_operational_detail import asset
from .cco_drilldown import data

class ReadinessResponse(BaseModel):
    status: Literal["ready", "degraded"]
    scope: Literal["historical_demo"] = "historical_demo"
    checks: dict[str, Literal["ready", "unavailable"]]
    upstream_checked: bool = False
    live_sample_enabled: bool
    pilot_configured: bool
    pilot_verified: bool = False

@lru_cache(maxsize=1)
def verify_minute_assets():
    # Bundled immutable assets: verify all segments once per successful process
    # lifetime. Failures are not cached; the legacy five-minute path remains usable.
    for segment in range(len(MINUTE_ASSETS)):
        minute_segment(segment)
    return True

def readiness():
    loaders = {
        "investigation": _catalog, "geometry": geometry, "replay": _replay,
        "network_display": network_asset, "positions": positions_asset,
        "operational_detail": asset, "drilldown": data,
        "minute_positions": verify_minute_assets,
    }
    checks = {}
    for name, load in loaders.items():
        try:
            load()
            checks[name] = "ready"
        except Exception:
            # Readiness must remain machine-readable when an asset cannot load.
            # The regular route logs its own failed request; never reveal paths.
            checks[name] = "unavailable"
    return ReadinessResponse(
        status="ready" if all(v == "ready" for v in checks.values()) else "degraded",
        checks=checks,
        live_sample_enabled=os.getenv("MOBILITY_LIVE_SAMPLE_ENABLED") == "1",
        pilot_configured=bool(os.getenv("MOBILITY_OPERATIONAL_DB") or os.getenv("MOBILITY_PILOT_READ_URL")),
    )
