import test from "node:test";
import assert from "node:assert/strict";
import {fetchForEffect} from "../app/lib/effect-fetch.ts";
test("discarded effect is never sent; replacement effect sends one request",async()=>{
 let count=0;const mock=async()=>{count++;return new Response("{}")};
 const first=new AbortController(),second=new AbortController();
 const abandoned=fetchForEffect("/api/cco/catalog",first.signal,6000,mock);
 first.abort();
 const active=fetchForEffect("/api/cco/catalog",second.signal,6000,mock);
 await assert.rejects(abandoned,{name:"AbortError"});assert.equal((await active).status,200);assert.equal(count,1);
});
test("active request still cancels on cleanup",async()=>{
 const controller=new AbortController();let combined;
 const pending=fetchForEffect("/api/operations/context",controller.signal,6000,async(_url,init)=>{combined=init.signal;return new Promise((_,reject)=>combined.addEventListener("abort",()=>reject(combined.reason),{once:true}));});
 await Promise.resolve();assert.equal(combined.aborted,false);controller.abort();await assert.rejects(pending,{name:"AbortError"});assert.equal(combined.aborted,true);
});
test("failed HTTP response remains visible to caller",async()=>{
 const c=new AbortController();const r=await fetchForEffect("/api/test",c.signal,6000,async()=>new Response("{}",{status:503}));assert.equal(r.status,503);
});
