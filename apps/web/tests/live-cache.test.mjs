import {test} from "node:test";import assert from "node:assert/strict";
import {GET} from "../app/api/vehicles/route.ts";
test("canonical query and bounded CDN cache",async(t)=>{const old={};for(const k of ["MOBILITY_API_URL","MOBILITY_LIVE_SAMPLE_ENABLED","MOBILITY_LIVE_CACHE_ENABLED"]){old[k]=process.env[k];}try{process.env.MOBILITY_API_URL="http://internal.test";process.env.MOBILITY_LIVE_SAMPLE_ENABLED="1";process.env.MOBILITY_LIVE_CACHE_ENABLED="1";
t.mock.method(globalThis,"fetch",async()=>Response.json({type:"FeatureCollection",state:"data",features:[{type:"Feature",geometry:{type:"Point",coordinates:[-43.2,-22.9]},properties:{mode:"bus",observed_at:"2026-11-28T14:00:00Z",received_at:"2026-11-28T14:01:00Z"}}]}));
const r=await GET(new Request("https://public.test/api/vehicles?mode=bus"));assert.equal(r.status,200);assert.match(r.headers.get("vercel-cdn-cache-control"),/s-maxage=30/);assert.equal((await r.json()).points[0].observed_at,"2026-11-28T14:00:00Z");
const bad=await GET(new Request("https://public.test/api/vehicles?mode=bus&cachebust=1"));assert.equal(bad.status,400);assert.equal(bad.headers.get("cache-control"),"no-store");
}finally{for(const k of Object.keys(old)){if(old[k]===undefined)delete process.env[k];else process.env[k]=old[k];}}});
