import test from "node:test";
import assert from "node:assert/strict";
import {investigate,toolRequest,projectTool} from "../app/lib/cco-investigation-agent.ts";
const scope={id:"a".repeat(24),line:"301",date:"2026-11-21",direction:"0",snapshot_sha256:"a".repeat(64)};
const source="https://github.com/devfelipenunes/mobi-1565/actions/runs/123";
const selection=(name="line_profile",args="{}")=>({choices:[{message:{tool_calls:[{id:"call_1",type:"function",function:{name,arguments:args}}]}}]});
test("model selects a real tool, result reaches synthesis and trace reflects execution",async()=>{
 const steps=[];let n=0;
 const result=await investigate(scope,async body=>{steps.push(body);return n++===0?selection():{choices:[{message:{content:"Revisar line_profile"}}]};},async name=>({data:{intervals:266},trace:{tool:name,source_run:source,snapshot_sha256:scope.snapshot_sha256}}));
 assert.equal(steps.length,2);assert.equal(steps[0].tool_choice,"required");assert.equal(steps[1].messages.at(-1).role,"tool");assert.equal(steps[1].messages.at(-1).tool_call_id,"call_1");assert.match(steps[1].messages.at(-1).content,/266/);assert.equal(result.trace[0].tool,"line_profile");
});
test("reject model-defined scope, unknown tools, repeated or absent tool calls",async()=>{
 for(const response of [selection("line_profile",'{"line":"other"}'),selection("fetch_url"),{choices:[{message:{content:"no tool"}}]},{choices:[{message:{tool_calls:[...selection().choices[0].message.tool_calls,...selection().choices[0].message.tool_calls]}}]}])await assert.rejects(investigate(scope,async()=>response,async()=>{throw Error("must not execute")}));
});
test("tool requests are scoped to episode and cannot choose arbitrary hosts",()=>{
 const u=toolRequest(new URL("https://private.example/"),scope,"line_metrics");assert.equal(u.pathname,"/v1/operations/detail/lines");assert.equal(u.searchParams.get("line"),"301");assert.equal(u.searchParams.get("day"),"2026-11-21");assert.equal(u.searchParams.get("direction"),"0");
 assert.throws(()=>toolRequest(new URL("https://private.example/"),{...scope,direction:"2"},"line_metrics"));
});
test("reject mismatched version, line, scope and provenance",()=>{
 const d={kind:"cco_line_metrics",historical_only:true,line:"301",day:scope.date,direction:"0",source_run:source,snapshot_sha256:"b".repeat(64),total:1,items:[{line:"301",date:scope.date,direction:"0"}]};
 assert.equal(projectTool(d,scope,"line_metrics").trace.tool,"line_metrics");
 for(const x of [{...d,line:"302"},{...d,day:"2026-11-07"},{...d,source_run:"https://example.com"},{...d,items:[{...d.items[0],line:"302"}]}])assert.throws(()=>projectTool(x,scope,"line_metrics"));
 assert.throws(()=>projectTool({...d,kind:"historical_line_profile",groups:Array(6).fill({direction:"0"})},scope,"line_profile"));
});
test("tool error prevents an AI success response",async()=>{await assert.rejects(investigate(scope,async()=>selection(),async()=>{throw Error("upstream unavailable")}));});
