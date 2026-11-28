from math import radians, sin, cos, asin, sqrt
from .domain import GeoPoint

def distance_m(a: GeoPoint, b: GeoPoint) -> float:
    """Great-circle approximation in meters, WGS84 latitude/longitude."""
    lat1, lat2 = radians(a.latitude), radians(b.latitude)
    dlat = lat2 - lat1
    dlon = radians(b.longitude - a.longitude)
    h = sin(dlat / 2)**2 + cos(lat1)*cos(lat2)*sin(dlon / 2)**2
    return 2 * 6371008.8 * asin(sqrt(max(0.0, min(1.0, h))))
