"""One-time aggregate shadow audit; no raw positions or identifiers are logged."""
import json,hashlib
from datetime import datetime,timezone
from mobility.operational_gtfs import download,RT_URL,SCHEDULE_URL
from mobility.gtfs_association_audit import audit
if __name__=="__main__":
    schedule=download(SCHEDULE_URL,32*1024*1024)
    feed=download(RT_URL,16*1024*1024)
    result=audit(feed,schedule,datetime.now(timezone.utc))
    print(json.dumps({"gtfs_sha256":hashlib.sha256(schedule).hexdigest(),**result},sort_keys=True))
