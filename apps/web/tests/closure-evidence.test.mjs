import {test} from "node:test";import assert from "node:assert/strict";import {evidenceCSV,parseClosurePage} from "../app/lib/closure-evidence.ts";
test("CSV quotes and neutralizes formula",()=>{assert.equal(evidenceCSV([{line:"=1+1",note:'a"b'}],["line","note"]),'"line";"note"\r\n"\'=1+1";"a""b"');});
test("reject invalid pages and live labels",()=>{assert.throws(()=>parseClosurePage({historical_only:false},"rankings",0));assert.throws(()=>parseClosurePage({historical_only:true,total:0,offset:1,limit:25,has_more:false,items:[]},"official",0));});

test("reject inconsistent coverage and missing policy",()=>{
 const v={historical_only:true,support_policy:"R19-history3-stops3",reference_coverage:{scope:"all_eligible_intervals_in_selected_days_not_line_filter",days:["2026-11-07"],intervals:10,nominal_reference:11,source_run:"https://github.com/devfelipenunes/mobi-1565/actions/runs/46161993916"}};
 assert.throws(()=>parseClosurePage(v,"rankings",0),/coverage/);
});
