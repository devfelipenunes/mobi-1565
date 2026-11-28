import {test,afterEach} from "node:test";
import assert from "node:assert/strict";
import {CAPABILITIES,parseReadiness} from "../app/lib/backend-readiness.ts";
import {GET} from "../app/api/backend-ready/route.ts";
import {upstreamFailure,failureMessage} from "../app/lib/upstream-error.ts";
import {GET as analytics} from "../app/api/cco/analytics/route.ts";
const initial=process.env.MOBILITY_API_URL;
afterEach(()=>{if(initial===undefined)delete process.env.MOBILITY_API_URL;else process.env.MOBILITY_API_URL=initial;});
const id="a".repeat(32);
const payload=()=>({status:"ready",scope:"historical_demo",checks:Object.fromEntries(CAPABILITIES.map(k=>[k,"ready"])),upstream_checked:false,pilot_configured:false,pilot_verified:false,live_sample_enabled:false});
test("readiness validates completeness and refuses live claims",()=>{
 const d=payload();assert.equal(parseReadiness(d,200).status,"ready");
 assert.throws(()=>parseReadiness({...d,pilot_verified:true},200));
 assert.throws(()=>parseReadiness({...d,checks:{}},200));
 d.checks.geometry="unavailable";assert.throws(()=>parseReadiness(d,200));
 d.status="degraded";assert.equal(parseReadiness(d,503).checks.geometry,"unavailable");
});
test("degraded readiness retains validated checks and request reference",async(t)=>{
 process.env.MOBILITY_API_URL="https://internal.test/prefix/";
 const d=payload();d.status="degraded";d.checks.replay="unavailable";
 t.mock.method(globalThis,"fetch",async(url,options)=>{
  assert.equal(url.href,"https://internal.test/prefix/ready");assert.equal(options.cache,"no-store");
  return Response.json(d,{status:503,headers:{"X-Request-ID":id}});
 });
 const r=await GET();assert.equal(r.status,503);assert.equal(r.headers.get("x-request-id"),id);
 assert.equal(r.headers.get("cache-control"),"no-store");assert.equal((await r.json()).checks.replay,"unavailable");
});
test("missing or invalid binding fails closed",async()=>{
 delete process.env.MOBILITY_API_URL;assert.equal((await GET()).status,503);
 process.env.MOBILITY_API_URL="ftp://internal.test";assert.equal((await GET()).status,503);
});
test("upstream errors have safe status and never leak body",async()=>{
 for(const status of [400,404,409,422,429,500,503]){
  const r=upstreamFailure(new Response("private upstream detail",{status,headers:{"X-Request-ID":id,"Retry-After":"3"}}));
  assert.equal(r.status,status===500?502:status);assert.equal(r.headers.get("cache-control"),"no-store");
  assert.equal(r.headers.get("x-request-id"),id);assert.equal(r.headers.get("retry-after"),status===429?"3":null);
  assert.doesNotMatch(await r.clone().text(),/private/);assert.match(await failureMessage(r),new RegExp(id));
 }
 const r=upstreamFailure(new Response("",{status:401,headers:{"X-Request-ID":"not-valid"}}));
 assert.equal(r.status,502);assert.equal(r.headers.get("x-request-id"),null);
});
test("critical analytics bridge preserves conflict status and reference",async(t)=>{
 process.env.MOBILITY_API_URL="https://internal.test";
 t.mock.method(globalThis,"fetch",async()=>new Response("secret",{status:409,headers:{"X-Request-ID":id}}));
 const r=await analytics(new Request("https://public.test/api/cco/analytics?view=overview"));
 assert.equal(r.status,409);assert.equal((await r.json()).state,"snapshot_mismatch");assert.equal(r.headers.get("x-request-id"),id);
});

test("accepts legacy readiness and validates the optional minute capability",()=>{
 const old=payload();assert.equal(parseReadiness(old,200).checks.minute_positions,undefined);
 const d=payload();d.checks.minute_positions="ready";assert.equal(parseReadiness(d,200).checks.minute_positions,"ready");
 d.checks.minute_positions="unavailable";assert.throws(()=>parseReadiness(d,200));
 d.status="degraded";assert.equal(parseReadiness(d,503).checks.minute_positions,"unavailable");
 d.checks.minute_positions="unknown";assert.throws(()=>parseReadiness(d,503));
 const extra=payload();extra.checks.unknown="ready";assert.throws(()=>parseReadiness(extra,200));
});
