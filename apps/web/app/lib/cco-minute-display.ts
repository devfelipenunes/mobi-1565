import type {Positions} from "./cco-display.ts";
const SOURCE="https://github.com/devfelipenunes/mobi-1565/actions/runs/46181143855";
const HASHES=["e12c2a38a943834f92c302697de5635a763b2f54611cbe7a49641dc35b1d5100","17812e29715e271c80441997d69ad6ae666c125ad385082b902a104ed82623a9","f81201b09f35760ef02c3c1c546a385fa4ed59399d17d1fe12b45d62f6752ad2","fdd1789d2023293558599881a8f9f307604b9a642fbe39266e6f882603109816","d44b60e4924935918b61a2454f6cbd7d00a55d57fbba586891dabdfcd84c4c78"] as const;
const object=(x:unknown):x is Record<string,unknown>=>!!x&&typeof x==="object"&&!Array.isArray(x);
const coord=(v:unknown,max:number):v is number=>typeof v==="number"&&Number.isFinite(v)&&Math.abs(v)<=max;
export function parseMinutePositions(x:unknown,frame:number,line:string):Positions{
 if(!Number.isInteger(frame)||frame<0||frame>=90||line.length>32||!object(x)||x.kind!=="historical_receipt_positions"||x.historical_only!==true||x.source_run!==SOURCE||x.snapshot_sha256!==HASHES[Math.floor(frame/18)]||x.frame!==frame||x.frame_count!==90||x.resolution_minutes!==1||x.day!=="2026-11-21"||x.line!==line||typeof x.available_at!=="string"||Date.parse(x.available_at)!==Date.UTC(2026,10,21,13,1+frame)||!Array.isArray(x.points)||x.points.length>2790||x.total!==x.points.length)throw Error("minute envelope");
 const seen=new Set<string>();const points=x.points.map(p=>{if(!object(p)||typeof p.id!=="string"||!/^frame-\d+$/.test(p.id)||seen.has(p.id)||!coord(p.longitude,180)||!coord(p.latitude,90)||p.mode!==undefined&&!["bus","brt","tram"].includes(String(p.mode)))throw Error("point");seen.add(p.id);return {id:p.id,longitude:p.longitude,latitude:p.latitude,...(p.mode?{mode:p.mode as "bus"|"brt"|"tram"}:{})};});
 return {points,total:points.length,available_at:x.available_at,source_run:SOURCE,frame,frame_count:90};
}
