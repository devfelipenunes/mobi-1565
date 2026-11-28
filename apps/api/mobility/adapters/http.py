"""Bounded synchronous HTTP for allowlisted, read-only mobility feeds."""
import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

class FeedUnavailable(Exception):
    pass

class InvalidPayload(Exception):
    pass

class JsonClient:
    def __init__(self, allowed_hosts: frozenset[str], timeout_s: float = 8, max_bytes: int = 4 * 1024 * 1024):
        if timeout_s <= 0 or max_bytes <= 0:
            raise ValueError("positive limits required")
        self.allowed_hosts = allowed_hosts
        self.timeout_s = timeout_s
        self.max_bytes = max_bytes

    def _validate(self, url):
        p = urlsplit(url)
        if p.scheme != "https" or p.hostname not in self.allowed_hosts or p.username or p.password or p.port not in (None, 443):
            raise ValueError("URL not allowed")

    def read(self, url: str) -> dict:
        self._validate(url)
        req = Request(url, headers={"Accept": "application/json", "User-Agent": "mobi-1565/0.1"})
        # Never follow external redirects: the source host is part of the trust boundary.
        from urllib.request import build_opener, HTTPRedirectHandler
        class NoRedirect(HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, headers, newurl):
                return None
        try:
            with build_opener(NoRedirect()).open(req, timeout=self.timeout_s) as response:
                body = response.read(self.max_bytes + 1)
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            raise FeedUnavailable(type(exc).__name__) from exc
        if len(body) > self.max_bytes:
            raise InvalidPayload("size limit")
        try:
            data = json.loads(body)
        except (ValueError, UnicodeError) as exc:
            raise InvalidPayload("invalid JSON") from exc
        if not isinstance(data, dict) or "error" in data:
            raise InvalidPayload("unexpected JSON")
        return data
