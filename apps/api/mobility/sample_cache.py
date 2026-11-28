"""Bounded normalized-response cache. Original observed/received timestamps preserved."""
from collections import OrderedDict
from copy import deepcopy
from threading import Lock
from time import monotonic
class SampleCache:
    def __init__(self,ttl=30,limit=64,clock=monotonic):
        self.ttl,self.limit,self.clock=ttl,limit,clock
        self.entries=OrderedDict()
        self.lock=Lock()
    def get(self,key):
        with self.lock:
            row=self.entries.get(key)
            if row is None:return None
            if self.clock()>=row[0]:
                self.entries.pop(key);return None
            self.entries.move_to_end(key)
            return deepcopy(row[1])
    def put(self,key,value):
        if value.get("state") not in ("data","empty"):return
        with self.lock:
            self.entries[key]=(self.clock()+self.ttl,deepcopy(value))
            self.entries.move_to_end(key)
            while len(self.entries)>self.limit:self.entries.popitem(last=False)
cache=SampleCache()
