export type EvidenceDay={date:string;rows:number;groups:number;eligible_groups:number;intervals:number;median_min:number;over_20_min:number;under_2_min:number;p95_min:number};
export type Evidence={schema_version:1;kind:"historical";source:string;method:string;limitation:string;days:EvidenceDay[];totals:{rows:number;intervals:number;over_20_min:number;under_2_min:number}};
export const evidenceDays:EvidenceDay[]=[
 {date:"2026-11-07",rows:73044,groups:21480,eligible_groups:8319,intervals:39969,median_min:12.43,over_20_min:10336,under_2_min:3772,p95_min:33.52},
 {date:"2026-11-14",rows:78438,groups:23033,eligible_groups:8884,intervals:43050,median_min:13.13,over_20_min:10862,under_2_min:3932,p95_min:31.58},
 {date:"2026-11-21",rows:71388,groups:19967,eligible_groups:8119,intervals:40092,median_min:13.13,over_20_min:9876,under_2_min:3915,p95_min:30.82}
];
export const evidenceSource="https://github.com/devfelipenunes/mobi-1565/actions/runs/46153370236";
export function totals(days:EvidenceDay[]){return days.reduce((a,d)=>({rows:a.rows+d.rows,intervals:a.intervals+d.intervals,over_20_min:a.over_20_min+d.over_20_min,under_2_min:a.under_2_min+d.under_2_min}),{rows:0,intervals:0,over_20_min:0,under_2_min:0});}
export const evidenceFallback:Evidence={schema_version:1,kind:"historical",source:evidenceSource,method:"Intervalos entre veículos distintos na mesma linha, geometria, parada e sequência; grupos com pelo menos quatro observações.",limitation:"Limiares descritivos; não representam infrações, comboios confirmados ou oferta planejada. Cobertura sujeita a viés.",days:evidenceDays,totals:totals(evidenceDays)};
export function parseEvidence(raw:unknown):Evidence{
 if(!raw||typeof raw!=="object")throw Error("invalid evidence");
 const x=raw as Evidence;
 if(x.schema_version!==1||x.kind!=="historical"||x.source!==evidenceSource||typeof x.method!=="string"||typeof x.limitation!=="string"||!Array.isArray(x.days)||x.days.length!==3)throw Error("invalid evidence contract");
 const keys=["rows","groups","eligible_groups","intervals","over_20_min","under_2_min","median_min","p95_min"] as const;
 for(const [i,d] of x.days.entries()){
  if(d.date!==evidenceDays[i].date||keys.some(k=>typeof d[k]!=="number"||!Number.isFinite(d[k])||d[k]<0)||keys.slice(0,6).some(k=>!Number.isInteger(d[k]))||d.over_20_min+d.under_2_min>d.intervals||d.eligible_groups>d.groups)throw Error("invalid evidence day");
 }
 const expected=totals(x.days);
 for(const k of Object.keys(expected) as (keyof typeof expected)[])if(x.totals?.[k]!==expected[k])throw Error("invalid evidence totals");
 return x;
}
