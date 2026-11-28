import reference from "./cco-prototype-reference.json";
import access from "./cco-prototype-access.json";
export const prototypeReference=reference;
export function prototypeFinance(){
 const tariff=3.06;
 const items=reference.items.map(o=>{const gap=Math.max(0,o.km_planned-o.km_gps_unadjusted),adjusted=Math.max(0,o.km_planned-o.km_gps_unadjusted/o.coverage);
 if(![o.km_planned,o.km_gps_unadjusted,o.coverage,o.prototype_financial_max].every(Number.isFinite)||o.km_planned<=0||o.km_gps_unadjusted<0||o.coverage<=0||o.coverage>1||o.prototype_financial_max<0)throw Error("reference");
 return {nome:o.nome,coverage:o.coverage,unadjusted_gap_km:gap,coverage_adjusted_gap_km:adjusted,scenario_unadjusted:gap*tariff,scenario_adjusted:adjusted*tariff};});
 return {kind:"illustrative_financial_scenarios",verification:reference.verification,day:reference.day,window:reference.window,source:reference.source,assumed_tariff:tariff,tariff_verified:false,items,limitation:"Two arithmetic scenarios, not statistical bounds, actual payment, loss or official assessment. Aggregated kilometers, not line-level reconciliation."};
}
export function accessPage(q:string,offset:number,limit=25){
 if(q.length>80||!Number.isSafeInteger(offset)||offset<0||offset>1072||limit!==25)throw Error("filter");
 const norm=(s:string)=>s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
 const rows=access.items.filter(x=>norm(x.name+" "+x.neighborhood).includes(norm(q)));
 return {kind:access.kind,verification:access.verification,source:access.source,description:access.description,total:rows.length,offset,limit,has_more:offset+limit<rows.length,items:rows.slice(offset,offset+limit)};
}
