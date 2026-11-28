import test from "node:test";import assert from "node:assert/strict";
import {parseRede,capabilityTone,redeTotals} from "../app/lib/cco-rede.ts";
const SRC="https://github.com/devfelipenunes/mobi-1565/actions/runs/46161993916";
const day=(date,over={})=>({date,intervals:1000,movement:{accepted_pairs:100,valid_shape_progress_pairs:80,conflicting_timestamps:10,chord_km:12.5,shape_progress_km:10.25,speed_unit_comparison:{onibus:{pairs:50,mae_if_kmh:4.6,mae_if_mps:69}}},replay:{reference:90,matched:88,outputs:95,availability_p95_s:100,drop20_matched:80},ewt:{p95_minutes:6.1},supply:{counts:{},observed_to_nominal_distribution:{n:5,p50:1.1,p90:2,p95:2.6}},...over});
const caps=()=>Object.fromEntries(["regularity","planned_observed","recurrence","trajectory","irregularity","financial","safety","demand"].map(k=>[k,{state:k==="financial"?"blocked_for_financial_claims":"historical_supported",next_gate:"gate"}]));
const raw=(over={})=>({kind:"historical_research_evidence",schema_version:1,window_minutes:90,source_runs:[SRC],days:["2026-11-07","2026-11-14","2026-11-21"].map(d=>day(d)),capabilities:caps(),...over});
test("parses a valid payload and totals",()=>{const r=parseRede(raw());assert.equal(r.days.length,3);assert.equal(r.capabilities.length,8);const t=redeTotals(r.days);assert.equal(t.matched,264);assert.equal(t.intervals,3000);assert.ok(Math.abs(t.shapeKm-30.75)<1e-9);});
test("speed comparison is optional",()=>{const d=day("2026-11-07");delete d.movement.speed_unit_comparison;const r=parseRede(raw({days:[d,day("2026-11-14"),day("2026-11-21")]}));assert.equal(r.days[0].speedMaeKmh,null);});
test("capability tones",()=>{assert.equal(capabilityTone("blocked_for_demand_claims"),"blocked");assert.equal(capabilityTone("historical_supported"),"ok");assert.equal(capabilityTone("candidate_only"),"partial");});
test("rejects bad scope and inconsistent denominators",()=>{
 assert.throws(()=>parseRede(raw({kind:"x"})));
 assert.throws(()=>parseRede(raw({source_runs:[]})));
 assert.throws(()=>parseRede(raw({days:[day("2026-11-07",{replay:{reference:5,matched:9,drop20_matched:1}}),day("2026-11-14"),day("2026-11-21")]})));
 assert.throws(()=>parseRede(raw({days:[day("2026-11-07"),day("2026-11-07"),day("2026-11-21")]})));
 assert.throws(()=>parseRede(raw({days:[day("2026-11-07",{supply:{counts:{},observed_to_nominal_distribution:{n:1,p50:3,p90:2,p95:2}}}),day("2026-11-14"),day("2026-11-21")]})));
});
test("rejects missing capability",()=>{const c=caps();delete c.safety;assert.throws(()=>parseRede(raw({capabilities:c})));});
