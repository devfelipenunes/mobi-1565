import {test} from "node:test";
import assert from "node:assert/strict";
import {parseGeometry,GTFS_HASH} from "../app/lib/cco-geometry.ts";
const id="a".repeat(24),snapshot="b".repeat(64),point={id,stop_id:"stop",longitude:-43.2,latitude:-22.9};
const good={historical_only:true,kind:"gtfs_stop_geometry",catalog_sha256:snapshot,gtfs_sha256:GTFS_HASH,geometry_sha256:"c".repeat(64),points:[point]};
test("geometry is bound to the candidate and snapshot",()=>{assert.deepEqual(parseGeometry(good,[id],snapshot).points,[point]);for(const x of [{...good,catalog_sha256:"d".repeat(64)},{...good,points:[{...point,id:"d".repeat(24)}]},{...good,points:[{...point,latitude:91}]},{...good,gtfs_sha256:"d".repeat(64)}])assert.throws(()=>parseGeometry(x,[id],snapshot));});
