import {test} from "node:test";import assert from "node:assert/strict";import {evidenceCSV,parseClosurePage} from "../app/lib/closure-evidence.ts";
test("CSV quotes and neutralizes formula",()=>{assert.equal(evidenceCSV([{line:"=1+1",note:'a"b'}],["line","note"]),'"line";"note"\r\n"\'=1+1";"a""b"');});
test("reject invalid pages and live labels",()=>{assert.throws(()=>parseClosurePage({historical_only:false},"rankings",0));assert.throws(()=>parseClosurePage({historical_only:true,total:0,offset:1,limit:25,has_more:false,items:[]},"official",0));});
