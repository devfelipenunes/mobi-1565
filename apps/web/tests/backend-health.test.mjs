import {test, afterEach} from "node:test";
import assert from "node:assert/strict";
import {GET} from "../app/api/backend-health/route.ts";
const previous=process.env.MOBILITY_API_URL;
afterEach(()=>{if(previous===undefined)delete process.env.MOBILITY_API_URL;else process.env.MOBILITY_API_URL=previous;});
test("missing origin is explicit",async()=>{
  delete process.env.MOBILITY_API_URL;
  const r=await GET();assert.equal(r.status,503);assert.equal((await r.json()).status,"not_configured");
});
test("unsupported binding scheme rejected",async()=>{
  process.env.MOBILITY_API_URL="ftp://example.test";
  assert.equal((await GET()).status,503);
});
test("valid upstream health",async(t)=>{
  process.env.MOBILITY_API_URL="https://example.test";
  t.mock.method(globalThis,"fetch",async(url,opts)=>{
    assert.equal(url.href,"https://example.test/health");assert.equal(opts.redirect,"error");
    return Response.json({status:"ok",service:"mobility-api"});
  });
  const r=await GET();assert.equal(r.status,200);assert.equal((await r.json()).service,"mobility-api");
});
test("upstream failure is not success",async(t)=>{
  process.env.MOBILITY_API_URL="https://example.test";
  t.mock.method(globalThis,"fetch",async()=>new Response("protected",{status:401}));
  const r=await GET();assert.equal(r.status,502);assert.equal((await r.json()).upstream_status,401);
});
test("unexpected response is rejected",async(t)=>{
  process.env.MOBILITY_API_URL="https://example.test";
  t.mock.method(globalThis,"fetch",async()=>Response.json({status:"ok",service:"other"}));
  const r=await GET();assert.equal(r.status,502);assert.equal((await r.json()).status,"invalid_response");
});

test("binding path prefix is preserved and HTTP is accepted in local dev",async(t)=>{
  process.env.MOBILITY_API_URL="http://127.0.0.1:8443/internal/api";
  t.mock.method(globalThis,"fetch",async(url)=>{assert.equal(url.href,"http://127.0.0.1:8443/internal/api/health");return Response.json({status:"ok",service:"mobility-api"});});
  assert.equal((await GET()).status,200);
});
test("legacy external origin is ignored",async()=>{
  delete process.env.MOBILITY_API_URL;
  const old=process.env.MOBILITY_API_ORIGIN;
  try{process.env.MOBILITY_API_ORIGIN="https://example.test";assert.equal((await GET()).status,503);}
  finally{if(old===undefined)delete process.env.MOBILITY_API_ORIGIN;else process.env.MOBILITY_API_ORIGIN=old;}
});
