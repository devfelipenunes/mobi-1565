type Provider={provider:string;system:string;n:number;service:number;shape:number;trip:number;direction:number;planned_trip:number;hdop:number;signal:number;server_time:number;send_time:number;delay_min:number;delay_upper_median:number;delay_max:number};
export type SourceEvidence={schema_version:1;kind:"source_evidence_snapshot";historical_only:true;telemetry:{source:string;minute_utc:string;total:number;sampling:string;providers:Provider[]};official:{source:string;sheet:string;range:string;start:string;end:string;system:string;consortia:string[];rows:number;services:number;planned:number;performed:number;above_planned_rows:number;zero_performed_rows:number;duplicate_keys:number;attendance_ratio_mismatches:number;attendance_pct:number;reconciliation:"not_comparable";reason:string}};
const object=(x:unknown):x is Record<string,unknown>=>!!x&&typeof x==="object"&&!Array.isArray(x);
const count=(x:unknown):x is number=>typeof x==="number"&&Number.isSafeInteger(x)&&x>=0;
const finite=(x:unknown):x is number=>typeof x==="number"&&Number.isFinite(x)&&x>=0;
export function parseSourceEvidence(x:unknown):SourceEvidence{
 if(!object(x)||x.schema_version!==1||x.kind!=="source_evidence_snapshot"||x.historical_only!==true||!object(x.telemetry)||!object(x.official))throw Error("schema");
 const t=x.telemetry,o=x.official;
 if(t.source!=="https://its.mobilidade.rio/v1/geolocalizacao/veiculos"||t.minute_utc!=="2026-11-28T16:10:00Z"||typeof t.sampling!=="string"||!Array.isArray(t.providers)||t.providers.length!==4||t.total!==120)throw Error("telemetry scope");
 const expected=new Map([["conecta","SPPO"],["conecta_sistema_rio","RIO"],["maxtrack","RIO"],["zirix","SPPO"]]); 
 for(const p of t.providers){if(!object(p)||typeof p.provider!=="string"||!expected.has(p.provider)||expected.get(p.provider)!==p.system||p.n!==30)throw Error("provider");expected.delete(p.provider);
 for(const k of ["service","shape","trip","direction","planned_trip","hdop","signal","server_time","send_time"]){const v=p[k];if(!count(v)||v>30)throw Error("count");}
 const a=p.delay_min,b=p.delay_upper_median,c=p.delay_max;if(!finite(a)||!finite(b)||!finite(c)||a>b||b>c)throw Error("delay");}
 if(o.source!=="https://docs.google.com/spreadsheets/d/15YGAXCdHeDH2kANS_vo1jvK9oJPG2oupLl6nTZWMBco/edit"||o.start!=="2026-08-24"||o.end!=="2026-08-31"||o.system!=="RIO"||o.reconciliation!=="not_comparable"||typeof o.reason!=="string"||typeof o.sheet!=="string"||typeof o.range!=="string"||!Array.isArray(o.consortia)||o.consortia.join(",")!=="GTU,TUSE")throw Error("official scope");
 for(const k of ["rows","services","planned","performed","above_planned_rows","zero_performed_rows","duplicate_keys","attendance_ratio_mismatches"]){if(!count(o[k]))throw Error("official count");}
 if(!count(o.planned)||o.planned===0||!count(o.performed)||!finite(o.attendance_pct)||Math.abs(o.attendance_pct-100*o.performed/o.planned)>1e-8||!count(o.rows)||!count(o.above_planned_rows)||!count(o.zero_performed_rows)||o.above_planned_rows+o.zero_performed_rows>o.rows)throw Error("ratio");
 return x as unknown as SourceEvidence;
}
