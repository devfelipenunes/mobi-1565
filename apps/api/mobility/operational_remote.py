"""Optional trusted HTTPS read bridge between serverless API and persistent pilot host."""
import json,os,hmac
from urllib.parse import urlsplit,urlencode
from urllib.request import Request,build_opener
from .adapters.http import NoRedirect
from fastapi import HTTPException

def authorize(header):
    key=os.getenv("MOBILITY_PILOT_READ_TOKEN")
    if key and (len(key)<32 or not hmac.compare_digest(("Bearer "+key).encode(),(header or "").encode())):
        raise HTTPException(401,"pilot authorization required")

def remote_read(path,params,expected_kind):
    base=os.getenv("MOBILITY_PILOT_READ_URL")
    if not base:return None
    token=os.getenv("MOBILITY_PILOT_UPSTREAM_TOKEN","")
    u=urlsplit(base)
    if u.scheme!="https" or not u.hostname or u.username or u.password or u.query or u.fragment or u.port not in (None,443) or len(token)<32:
        raise HTTPException(503,"pilot bridge invalid configuration")
    if path not in ("freshness","collection-summary","pilot-metrics","recent-positions"):
        raise ValueError("unsupported bridge route")
    url=base.rstrip("/")+"/v1/sources/"+path
    if params:url+="?"+urlencode(params)
    try:
        req=Request(url,headers={"Authorization":"Bearer "+token,"Accept":"application/json"})
        with build_opener(NoRedirect()).open(req,timeout=3) as response:
            raw=response.read(512*1024+1)
        if len(raw)>512*1024:raise ValueError("response bound")
        data=json.loads(raw)
        if not isinstance(data,dict) or data.get("kind")!=expected_kind or data.get("coverage_verified") is not False:
            raise ValueError("invalid remote response")
        return data
    except (OSError,ValueError,UnicodeError):
        raise HTTPException(503,"pilot bridge unavailable")
