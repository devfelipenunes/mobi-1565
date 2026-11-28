import {test, afterEach} from "node:test";
import assert from "node:assert/strict";
import {GET} from "../app/api/backend-health/route.ts";
const previous=process.env.MOBILITY_API_ORIGIN;
afterEach(()=>{if(previous===undefined)delete process.env.MOBILITY_API_ORIGIN;else process.env.MOBILITY_API_ORIGIN=previous;});
test("missing origin is explicit",async()=>{
  delete process.env.MOBILITY_API_ORIGIN;
  const r=await GET();assert.equal(r.status,503);assert.equal((await r.json()).status,"not_configured");
});
test("non-HTTPS origin rejected",async()=>{
  process.env.MOBILITY_API_ORIGIN="http://example.test";
  assert.equal((await GET()).status,503);
});
test("valid upstream health",async(t)=>{
  process.env.MOBILITY_API_ORIGIN="https://example.test";
  t.mock.method(globalThis,"fetch",async(url,opts)=>{
    assert.equal(url.href,"https://example.test/health");assert.equal(opts.redirect,"error");
    return Response.json({status:"ok",service:"mobility-api"});
  });
  const r=await GET();assert.equal(r.status,200);assert.equal((await r.json()).service,"mobility-api");
});
test("upstream failure is not success",async(t)=>{
  process.env.MOBILITY_API_ORIGIN="https://example.test";
  t.mock.method(globalThis,"fetch",async()=>new Response("protected",{status:401}));
  const r=await GET();assert.equal(r.status,502);assert.equal((await r.json()).upstream_status,401);
});
test("unexpected response is rejected",async(t)=>{
  process.env.MOBILITY_API_ORIGIN="https://example.test";
  t.mock.method(globalThis,"fetch",async()=>Response.json({status:"ok",service:"other"}));
  const r=await GET();assert.equal(r.status,502);assert.equal((await r.json()).status,"invalid_response");
});
