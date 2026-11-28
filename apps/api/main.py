from fastapi import FastAPI

app = FastAPI(title="Mobi 1565 — Mobility foundation", version="0.1.0")

@app.get("/health")
def health():
    return {"status": "ok", "service": "mobility-api", "scope": "foundation", "upstream_checked": False}
