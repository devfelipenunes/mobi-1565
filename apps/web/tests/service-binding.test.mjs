import {test,afterEach} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {GET} from "../app/api/vehicles/route.ts";
const envs=["MOBILITY_API_URL","MOBILITY_LIVE_SAMPLE_ENABLED"],old=Object.fromEntries(envs.map(k=>[k,process.env[k]]));
afterEach(()=>{for(const k of envs){if(old[k]===undefined)delete process.env[k];else process.env[k]=old[k];}});
test("root config grants private api binding and keeps Next public routes",()=>{
 const c=JSON.parse(readFileSync(new URL("../../../vercel.json",import.meta.url),"utf8"));
 assert.equal(c.services.api.entrypoint,"main:app");
 assert.deepEqual(c.services.web.bindings,[{type:"service",service:"api",format:"url",env:"MOBILITY_API_URL"}]);
 assert.deepEqual(c.rewrites,[{source:"/(.*)",destination:{service:"web"}}]);
});
test("vehicle bridge reads binding at runtime and preserves prefix",async(t)=>{
 process.env.MOBILITY_LIVE_SAMPLE_ENABLED="1";
 process.env.MOBILITY_API_URL="http://internal.test/prefix";
 t.mock.method(globalThis,"fetch",async(url,opts)=>{
  assert.equal(url.href,"http://internal.test/prefix/v1/vehicles/sample?mode=bus&limit=5");
  assert.equal(opts.redirect,"error");
  return Response.json({type:"FeatureCollection",state:"empty",features:[]});
 });
 const r=await GET(new Request("http://public.test/api/vehicles?mode=bus"));
 assert.equal(r.status,200);
});
test("bike sample uses private bicycle endpoint",async(t)=>{
 process.env.MOBILITY_LIVE_SAMPLE_ENABLED="1";process.env.MOBILITY_API_URL="https://internal.test/";
 t.mock.method(globalThis,"fetch",async(url)=>{assert.equal(url.href,"https://internal.test/v1/bicycles/sample?limit=5");return Response.json({type:"FeatureCollection",state:"empty",features:[]});});
 assert.equal((await GET(new Request("https://public.test/api/vehicles?mode=bicycle"))).status,200);
});
test("no binding returns 503 and invalid binding fails closed",async()=>{
 process.env.MOBILITY_LIVE_SAMPLE_ENABLED="1";delete process.env.MOBILITY_API_URL;
 const req=new Request("https://public.test/api/vehicles");
 assert.equal((await GET(req)).status,503);
 process.env.MOBILITY_API_URL="file:///tmp/data";
 assert.equal((await GET(req)).status,503);
});
