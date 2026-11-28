import {test} from "node:test";
import assert from "node:assert/strict";
import {fromVehicleGeoJSON,parseSample,isMode} from "../app/lib/mobility-contract.ts";
test("typed GeoJSON boundary",()=>{
  const raw={type:"FeatureCollection",state:"data",features:[{type:"Feature",geometry:{type:"Point",coordinates:[-43.2,-22.9]},properties:{mode:"bus",received_at:"2026-11-28T14:00:00Z"}}]};
  const value=fromVehicleGeoJSON(raw,"bus");
  assert.deepEqual(parseSample(value),value);
  assert.throws(()=>fromVehicleGeoJSON(raw,"brt"));
  assert.throws(()=>parseSample({...value,state:"empty"}));
  assert.throws(()=>parseSample({...value,points:[{id:"a",longitude:181,latitude:0}]}));
  assert.equal(isMode("metro"),false);
});

test("bicycle station geometry",()=>{const raw={type:"FeatureCollection",state:"data",features:[{type:"Feature",geometry:{type:"Point",coordinates:[-43.2,-22.9]},properties:{mode:"bicycle",station_id:"s",bikes:0}}]};const s=fromVehicleGeoJSON(raw,"bicycle");assert.equal(s.points[0].mode,"bicycle");assert.equal(s.received_at,null);});
