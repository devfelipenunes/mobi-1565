import test from "node:test";
import assert from "node:assert/strict";
import {investigate,toolRequest,projectTool} from "../app/lib/cco-investigation-agent.ts";
const scope={id:"a".repeat(24),line:"301",date:"2026-11-21",direction:"0",snapshot_sha256:"a".repeat(64)};
const source="https://github.com/devfelipenunes/mobi-1565/actions/runs/123";
const selection=(name="line_profile",args="{}")=>({choices:[{message:{tool_calls:[{id:"call_1",type:"function",function:{name,arguments:args}}]}}]});
test("model selects a real tool, result reaches synthesis and trace reflects execution",async()=>{
 const steps=[];let n=0;
 const result=await investigate(scope,async body=>{steps.push(body);return n++===0?selection():{choices:[{message:{content:"Revisar line_profile"}}]};},async name=>({data:{intervals:266},trace:{tool:name,source_run:source,snapshot_sha256:scope.snapshot_sha256}}));
 assert.equal(steps.length,2);assert.equal(steps[1].tool_choice,"none");assert.deepEqual(steps[1].tools,steps[0].tools);assert.equal(steps[0].tool_choice,"required");assert.equal(steps[1].messages.at(-1).role,"tool");assert.equal(steps[1].messages.at(-1).tool_call_id,"call_1");assert.match(steps[1].messages.at(-1).content,/266/);assert.equal(result.trace[0].tool,"line_profile");
});
test("reject model-defined scope, unknown tools, repeated or absent tool calls",async()=>{
 for(const response of [selection("line_profile",'{"line":"other"}'),selection("fetch_url"),{choices:[{message:{content:"no tool"}}]},{choices:[{message:{tool_calls:[...selection().choices[0].message.tool_calls,...selection().choices[0].message.tool_calls]}}]}])await assert.rejects(investigate(scope,async()=>response,async()=>{throw Error("must not execute")}));
});
test("tool requests are scoped to episode and cannot choose arbitrary hosts",()=>{
 const u=toolRequest(new URL("https://private.example/"),scope,"line_metrics");assert.equal(u.pathname,"/v1/operations/detail/lines");assert.equal(u.searchParams.get("line"),"301");assert.equal(u.searchParams.get("day"),"2026-11-21");assert.equal(u.searchParams.get("direction"),"0");
 assert.throws(()=>toolRequest(new URL("https://private.example/"),{...scope,direction:"2"},"line_metrics"));
});
test("reject mismatched version, line, scope and provenance",()=>{
 const d={kind:"cco_line_metrics",historical_only:true,line:"301",day:scope.date,direction:"0",source_run:"https://github.com/devfelipenunes/mobi-1565/actions/runs/46172671937",snapshot_sha256:"2b325ab45225ce5b2a018cd9028603746e3605b16919b7f67aad4a6d279d4585",total:1,offset:0,limit:25,has_more:false,items:[{line:"301",date:scope.date,direction:"0",eligible:266,long:53,short:0,short_components:0,short_multistop:0,ewt_intervals:266,ewt_strata:71,ewt_weighted_minutes:5.1149,supply_scheduled:74,supply_comparable:71,supply_insufficient:3,supply_below_half:0,supply_expected:426,supply_observed:336}]};
 assert.equal(projectTool(d,scope,"line_metrics").trace.tool,"line_metrics");
 for(const x of [{...d,line:"302"},{...d,day:"2026-11-07"},{...d,source_run:"https://example.com"},{...d,items:[{...d.items[0],line:"302"}]}])assert.throws(()=>projectTool(x,scope,"line_metrics"));
 assert.throws(()=>projectTool({...d,kind:"historical_line_profile",groups:Array(6).fill({direction:"0"})},scope,"line_profile"));
});
test("tool error prevents an AI success response",async()=>{await assert.rejects(investigate(scope,async()=>selection(),async()=>{throw Error("upstream unavailable")}));});

test("agent rejects invalid metrics denominators, altered snapshot and incompatible coverage",()=>{
 const d={kind:"cco_line_reference_coverage",historical_only:true,line:"301",source_run:"https://github.com/devfelipenunes/mobi-1565/actions/runs/46172897747",snapshot_sha256:"bd0df2661caed64716a5d4f7948131173183876f0d4953dffb685368319bdc71",scope:"observed_intervals_reference_match_not_fleet_coverage",items:[{line:"301",date:scope.date,total:10,valid:8,no_key:1,outside_band:1,ambiguous:0}]};
 assert.equal(projectTool(d,scope,"reference_coverage").data.rows.length,1);
 for(const x of [{...d,snapshot_sha256:"b".repeat(64)},{...d,items:[{...d.items[0],valid:11}]},{...d,items:[d.items[0],d.items[0]]}])assert.throws(()=>projectTool(x,scope,"reference_coverage"));
});
test("profile validates six distinct date/direction rows and null denominators",()=>{
 const groups=["07","14","21"].flatMap(day=>["0","1"].map(direction=>({date:"2026-11-"+day,direction,candidates:0,dual:0,stops:0,eligible_intervals:null,nominal_long_rate:null})));
 const p={kind:"historical_line_profile",historical_only:true,line:"301",source_run:source,snapshot_sha256:scope.snapshot_sha256,groups};
 assert.equal(projectTool(p,scope,"line_profile").data.rows.length,3);
 assert.throws(()=>projectTool({...p,groups:[...groups.slice(0,5),groups[0]]},scope,"line_profile"));
 assert.throws(()=>projectTool({...p,groups:[{...groups[0],nominal_long_rate:0},...groups.slice(1)]},scope,"line_profile"));
});

import {POST} from "../app/api/cco/analise/route.ts";
test("analysis rejects oversized and malformed streamed requests before upstream",async(t)=>{
 const call=t.mock.method(globalThis,"fetch",async()=>{throw Error("must not fetch")});
 for(const body of ["x".repeat(513),JSON.stringify({id:scope.id,extra:true}),"not json"]){const r=await POST(new Request("https://public.test/api/cco/analise",{method:"POST",body}));assert.equal(r.status,400);}
 const streamed=new ReadableStream({start(c){c.enqueue(new Uint8Array(400));c.enqueue(new Uint8Array(200));c.close();}});
 const r=await POST(new Request("https://public.test/api/cco/analise",{method:"POST",body:streamed,duplex:"half"}));assert.equal(r.status,400);assert.equal(call.mock.callCount(),0);
});
