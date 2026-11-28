import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {localBasemap} from "../app/lib/cco-local-basemap.ts";
test("pinned local base parses with cartographic attribution",()=>{const d=JSON.parse(readFileSync(new URL("../public/cco/base.json",import.meta.url),"utf8"));const style=localBasemap(d);assert.equal(style.version,8);assert.ok(style.sources.local.attribution.includes("OpenStreetMap"));assert.ok(style.sources.local.data.features.length>0);assert.ok(style.layers.some(x=>x.id==="local-land"));});
test("local base rejects invalid coordinates",()=>{assert.throws(()=>localBasemap({terra:[[181,0,0,0,1,1]],verde:[],agua:[],vias:[]}));});
