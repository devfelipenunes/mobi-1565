import test from "node:test";
import assert from "node:assert/strict";
import {analyticsQuery,validateAnalytics} from "../app/lib/cco-analytics.ts";
test("strict analytics filters",()=>{assert.equal(analyticsQuery(new URLSearchParams("view=hotspots&day=2026-11-21&line=483")).line,"483");for(const q of ["view=overview&line=483","view=recurrence&day=2026-11-21","view=hotspots&direction=2","view=quality&offset=0","view=operator-links","view=overview&day=bad","view=overview&day=&day="])assert.throws(()=>analyticsQuery(new URLSearchParams(q)));});
test("reject invalid upstream envelope",()=>assert.throws(()=>validateAnalytics({historical_only:false},analyticsQuery(new URLSearchParams("view=overview")))));
