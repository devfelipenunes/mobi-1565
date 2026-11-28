export type ReplayFrame={bucket:number;available_at:string;received_records:number;estimated_passages_available:number;cumulative_estimated_passages:number};
export type Replay={historical_only:true;day:string;frames:ReplayFrame[];source_run:string;snapshot_sha256:string};
export function parseReplay(x:unknown):Replay{
 if(!x||typeof x!=="object")throw Error("replay");const d=x as Record<string,unknown>;
 if(d.schema_version!==1||d.historical_only!==true||d.kind!=="receipt_causal_aggregate_replay"||d.day!=="2026-11-21"||d.source_run!=="https://github.com/devfelipenunes/mobi-1565/actions/runs/46167330584"||typeof d.snapshot_sha256!=="string"||!/^[a-f0-9]{64}$/.test(d.snapshot_sha256)||!Array.isArray(d.frames)||d.frames.length!==90)throw Error("envelope");
 let cumulative=0,last=0;const frames=d.frames.map((r,i)=>{if(!r||typeof r!=="object"||r.bucket!==i||typeof r.available_at!=="string"||!Number.isFinite(Date.parse(r.available_at))||(i>0&&Date.parse(r.available_at)-last!==60000)||["received_records","estimated_passages_available","cumulative_estimated_passages"].some(k=>!Number.isSafeInteger(r[k])||r[k]<0))throw Error("frame");last=Date.parse(r.available_at);cumulative+=r.estimated_passages_available;if(cumulative!==r.cumulative_estimated_passages)throw Error("total");return {bucket:i,available_at:r.available_at,received_records:r.received_records,estimated_passages_available:r.estimated_passages_available,cumulative_estimated_passages:cumulative};});
 return {historical_only:true,day:d.day,frames,source_run:d.source_run,snapshot_sha256:d.snapshot_sha256};
}
