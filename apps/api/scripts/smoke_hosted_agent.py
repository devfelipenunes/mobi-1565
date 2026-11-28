"""One explicit hosted agent check. Never prints the token or generated text."""
import json
import os
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.parse import urlsplit

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def main():
    base = os.environ.get("RIO_INTEGRA_DEPLOY_URL", "")
    token = os.environ.get("CCO_ANALYSIS_TOKEN", "")
    u = urlsplit(base)
    if u.scheme != "https" or not u.hostname or u.username or u.password or u.query or u.fragment or u.path not in ("", "/") or u.port not in (None, 443):
        raise SystemExit("Set an authorized HTTPS deployment origin")
    if len(token) < 32:
        raise SystemExit("Configure the authorized analysis token privately")
    episode = "2ff8d9e21d68f93d0f3d9898"
    req = Request(base.rstrip("/")+"/api/cco/analise", method="POST",
                  data=json.dumps({"id": episode}).encode(),
                  headers={"Content-Type":"application/json","Authorization":"Bearer "+token})
    with build_opener(NoRedirect()).open(req, timeout=35) as r:
        raw = r.read(65537)
    if len(raw)>65536:
        raise SystemExit("Response exceeded bound")
    d=json.loads(raw)
    traces=d.get("trace")
    if d.get("mode")!="ai" or d.get("id")!=episode or not isinstance(traces,list) or not 1<=len(traces)<=3 or not d.get("text"):
        raise SystemExit("Generative tool flow not verified (fallback or invalid response)")
    names=[t.get("tool") for t in traces]
    if len(set(names))!=len(names) or not set(names)<={"line_profile","line_metrics","reference_coverage"}:
        raise SystemExit("Invalid tool trace")
    print(json.dumps({"mode":"ai","episode":episode,"tools":names,"human_review_still_required":True}))

if __name__=="__main__":
    main()
