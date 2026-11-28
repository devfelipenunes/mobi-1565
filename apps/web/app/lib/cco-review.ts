export type Decision="accepted"|"adjusted"|"rejected";
export type Review={candidateId:string; snapshot:string; decision:Decision; note:string; notice:string; decidedAt:string; confirmedAt?:string; closedAt?:string};
export const reviewKey=(snapshot:string,id:string)=>snapshot+":"+id;
export const STORAGE_KEY="rio-integra:cco:simulation:v1";
export function validReview(x:unknown):x is Review {
 if(!x||typeof x!=="object")return false;
 const r=x as Review;
 return /^[a-f0-9]{24}$/.test(r.candidateId)&&/^[a-f0-9]{64}$/.test(r.snapshot)&&["accepted","adjusted","rejected"].includes(r.decision)&&typeof r.note==="string"&&r.note.length<=500&&typeof r.notice==="string"&&r.notice.length<=140&&Number.isFinite(Date.parse(r.decidedAt))&&(!r.confirmedAt||Number.isFinite(Date.parse(r.confirmedAt))&&Date.parse(r.confirmedAt)>=Date.parse(r.decidedAt))&&(!r.closedAt||!!r.confirmedAt&&Number.isFinite(Date.parse(r.closedAt))&&Date.parse(r.closedAt)>=Date.parse(r.confirmedAt))&&(r.decision!=="rejected"||(!r.notice&&!r.confirmedAt&&!r.closedAt));
}
export function loadReviews(raw:string|null):Review[]{
 if(!raw)return [];const x:unknown=JSON.parse(raw);
 if(!Array.isArray(x)||x.length>500||!x.every(validReview)||new Set(x.map(r=>reviewKey(r.snapshot,r.candidateId))).size!==x.length)throw Error("invalid local review log");
 return x;
}
export function transition(r:Review,step:"confirm"|"close",at:string):Review{
 if(r.decision==="rejected"||r.closedAt||!Number.isFinite(Date.parse(at)))throw Error("invalid transition");
 if(step==="confirm"){if(r.confirmedAt||Date.parse(at)<Date.parse(r.decidedAt))throw Error("invalid confirmation");return {...r,confirmedAt:at};}
 if(!r.confirmedAt||Date.parse(at)<Date.parse(r.confirmedAt))throw Error("invalid closure");return {...r,closedAt:at};
}
export function csvCell(v:string){return '"'+(/^[\s]*[=+\-@\t\r]/.test(v)?"'"+v:v).replace(/"/g,'""')+'"';}
export function exportReviews(rows:Review[]){return ["snapshot,candidate_id,decision,note,notice,decided_at,confirmed_at,closed_at",...rows.map(r=>[r.snapshot,r.candidateId,r.decision,r.note,r.notice,r.decidedAt,r.confirmedAt??"",r.closedAt??""].map(csvCell).join(","))].join("\n");}
