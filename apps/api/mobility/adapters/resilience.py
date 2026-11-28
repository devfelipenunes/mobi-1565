"""Process-local policy for read-only feed clients. Not a distributed cache."""
from collections import OrderedDict
from copy import deepcopy
from math import isfinite
from threading import Lock
from time import monotonic, sleep
from urllib.parse import urlsplit
from .http import FeedUnavailable

class ResilientReader:
    def __init__(self, reader, *, ttl_s=0, min_interval_s=0.35, attempts=2, max_entries=32, backoff_s=0.5, clock=monotonic, pause=sleep):
        if any(not isfinite(v) or v < 0 for v in (ttl_s,min_interval_s,backoff_s)) or not 1 <= attempts <= 3 or max_entries < 1:
            raise ValueError("invalid read policy")
        self.reader, self.ttl, self.interval, self.attempts = reader, ttl_s, min_interval_s, attempts
        self.max_entries, self.backoff, self.clock, self.pause = max_entries, backoff_s, clock, pause
        self.cache, self.last_start, self.lock = OrderedDict(), {}, Lock()

    def read(self, url):
        host = urlsplit(url).hostname
        with self.lock:
            entry = self.cache.get(url)
            if entry is not None:
                if self.clock() < entry[0]:
                    self.cache.move_to_end(url)
                    return deepcopy(entry[1])
                self.cache.pop(url)
            for attempt in range(self.attempts):
                now = self.clock()
                last = self.last_start.get(host)
                if last is not None and now-last < self.interval:
                    self.pause(self.interval-(now-last))
                self.last_start[host] = self.clock()
                try:
                    data = self.reader.read(url)
                    if self.ttl > 0:
                        self.cache[url] = (self.clock()+self.ttl, deepcopy(data))
                        if len(self.cache)>self.max_entries:
                            self.cache.popitem(last=False)
                    return data
                except FeedUnavailable as exc:
                    # The transport exposes a status-specific retryable flag.
                    if not getattr(exc, "retryable", False) or attempt+1 == self.attempts:
                        raise
                    self.pause(self.backoff * 2**attempt)
