"""Reject concurrent live samples instead of accumulating upstream work.

Process-local only: not a distributed quota or authentication mechanism.
"""
from contextlib import contextmanager
from threading import Lock
from fastapi import HTTPException

_locks={"its":Lock(),"gbfs":Lock()}

@contextmanager
def sample_slot(source:str):
    lock=_locks[source]
    if not lock.acquire(blocking=False):
        raise HTTPException(429,"sample already in progress",headers={"Retry-After":"3","Cache-Control":"no-store"})
    try:
        yield
    finally:
        lock.release()
