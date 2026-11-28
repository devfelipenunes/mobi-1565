"""Product-independent, deterministic temporal and spatial aggregations."""
from collections import Counter
from heapq import nsmallest
from datetime import datetime
from math import isfinite
from .domain import GeoPoint, utc
from .geospatial import distance_m

def intervals_seconds(times):
    ordered=sorted(set(utc(t) for t in times))
    return tuple((b-a).total_seconds() for a,b in zip(ordered,ordered[1:]))

def window_counts(times,start:datetime,end:datetime,bucket_seconds:int):
    start,end=utc(start),utc(end)
    if type(bucket_seconds) is not int or bucket_seconds<=0 or end<=start:
        raise ValueError("invalid window")
    duration=(end-start).total_seconds()
    if duration/bucket_seconds>10000:
        raise ValueError("too many buckets")
    counts=Counter(int((utc(t)-start).total_seconds()//bucket_seconds) for t in times if start<=utc(t)<end)
    return dict(sorted(counts.items()))

def inside_bbox(point:GeoPoint,west:float,south:float,east:float,north:float):
    if not all(isfinite(x) for x in (west,south,east,north)) or not -180<=west<=180 or not -180<=east<=180 or not -90<=south<=north<=90:
        raise ValueError("invalid bounds")
    longitude_ok=west<=point.longitude<=east if west<=east else point.longitude>=west or point.longitude<=east
    return south<=point.latitude<=north and longitude_ok

def nearest(origin:GeoPoint,candidates,limit:int=5):
    if not 1<=limit<=100:
        raise ValueError("invalid limit")
    return tuple(nsmallest(limit, ((ref,distance_m(origin,p)) for ref,p in candidates),key=lambda r:(r[1],r[0].namespace,r[0].identifier)))
