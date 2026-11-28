import {test} from "node:test";
import assert from "node:assert/strict";
import {loadReviews,validReview,transition,exportReviews,reviewKey} from "../app/lib/cco-review.ts";
const r={candidateId:"a".repeat(24),snapshot:"b".repeat(64),decision:"accepted",note:"revisão",notice:"teste",decidedAt:"2026-11-28T14:00:00Z"};
test("local review persists with snapshot and candidate identity",()=>{assert.equal(validReview(r),true);assert.deepEqual(loadReviews(JSON.stringify([r])),[r]);assert.throws(()=>loadReviews(JSON.stringify([r,r])));assert.notEqual(reviewKey(r.snapshot,r.candidateId),reviewKey("c".repeat(64),r.candidateId));});
test("reject never publishes, confirm then close only",()=>{const rejected={...r,decision:"rejected",notice:""};assert.equal(validReview(rejected),true);assert.equal(validReview({...rejected,notice:"x"}),false);assert.throws(()=>transition(rejected,"confirm",r.decidedAt));assert.throws(()=>transition(r,"close",r.decidedAt));const c=transition(r,"confirm","2026-11-28T14:01:00Z");assert.equal(validReview(transition(c,"close","2026-11-28T14:02:00Z")),true);assert.throws(()=>transition(c,"confirm",r.decidedAt));});
test("CSV protects formula injection and malformed storage fails",()=>{assert.match(exportReviews([{...r,note:"=1+1"}]),/"'=1\+1"/);assert.throws(()=>loadReviews("null"));assert.throws(()=>loadReviews(JSON.stringify([{...r,snapshot:"invalid"}])));});
