"""ArcGIS point queries; WGS84 requested, checked, and normalized."""
from dataclasses import dataclass
from urllib.parse import urlencode
from ..domain import GeoPoint, SourceRef
from .feeds import JsonReader

BASE = "https://pgeo3.rio.rj.gov.br/arcgis/rest/services/Transporte_Trafego/Transporte_publico/FeatureServer/19/query"

@dataclass(frozen=True, slots=True)
class Feature:
    ref: SourceRef
    point: GeoPoint
    attributes: dict

def metro_stations(reader: JsonReader, offset: int = 0, limit: int = 100):
    if offset < 0 or not 1 <= limit <= 200:
        raise ValueError("invalid pagination")
    query = urlencode({"where": "1=1", "outFields": "*", "outSR": 4326, "returnGeometry": "true", "resultOffset": offset, "resultRecordCount": limit, "orderByFields": "OBJECTID ASC", "f": "json"})
    p = reader.read(BASE + "?" + query)
    sr = p.get("spatialReference", {})
    if sr.get("latestWkid", sr.get("wkid")) != 4326:
        raise ValueError("expected WGS84")
    if p.get("geometryType") != "esriGeometryPoint" or not isinstance(p.get("features"), list):
        raise ValueError("invalid feature collection")
    key = p.get("objectIdFieldName", "OBJECTID")
    rows = []
    for feature in p["features"]:
        a, g = feature["attributes"], feature["geometry"]
        ident = a[key]
        if type(ident) not in (int, str) or not str(ident).strip():
            raise ValueError("invalid object ID")
        rows.append(Feature(SourceRef("arcgis:metro:19", str(ident)), GeoPoint(float(g["y"]), float(g["x"])), dict(a)))
    return tuple(rows), bool(p.get("exceededTransferLimit", False))
