import {parsePositions,type Positions} from "./cco-display.ts";
import {parseMinutePositions} from "./cco-minute-display.ts";
export type Resolution=1|5;
export const FRAME_COUNT=18;
export function frameCount(resolution:Resolution){if(resolution!==1&&resolution!==5)throw Error("resolution");return 90/resolution;}
export function convertFrame(frame:number,from:Resolution,to:Resolution){if(!Number.isInteger(frame)||frame<0||frame>=frameCount(from))throw Error("frame");return Math.floor(frame*from/to);}
export function frameKey(line:string,frame:number,resolution:Resolution=5){return JSON.stringify([resolution,line,frame]);}
export class FrameCache{
 private readonly entries=new Map<string,Positions>();
 private readonly limit:number;
 constructor(limit=12){if(!Number.isInteger(limit)||limit<1||limit>18)throw Error("cache limit");this.limit=limit;}
 get(line:string,frame:number,resolution:Resolution=5){const k=frameKey(line,frame,resolution),v=this.entries.get(k);if(v){this.entries.delete(k);this.entries.set(k,v);}return v;}
 put(line:string,frame:number,value:Positions,resolution:Resolution=5){if(value.frame!==frame||value.frame_count!==frameCount(resolution))throw Error("frame mismatch");const k=frameKey(line,frame,resolution);this.entries.delete(k);this.entries.set(k,value);while(this.entries.size>this.limit)this.entries.delete(this.entries.keys().next().value!);}
}
export function frameTime(frame:number,resolution:Resolution=5){if(!Number.isInteger(frame)||frame<0||frame>=frameCount(resolution))throw Error("frame");const minutes=601+resolution*frame;return String(Math.floor(minutes/60)).padStart(2,"0")+":"+String(minutes%60).padStart(2,"0");}
export function matchesClock(value:Positions,clock?:string){return !clock||Date.parse(value.available_at)<=Date.parse(clock);}
export async function readFrame(cache:FrameCache,line:string,frame:number,signal:AbortSignal,fetcher:typeof fetch=fetch,resolution:Resolution=5){
 signal.throwIfAborted();frameTime(frame,resolution);const hit=cache.get(line,frame,resolution);if(hit)return hit;
 const url=resolution===1?"/api/cco/minute-positions?"+new URLSearchParams({line,frame:String(frame)}):"/api/cco/display?"+new URLSearchParams({view:"positions",line,frame:String(frame)});
 const response=await fetcher(url,{signal:AbortSignal.any([signal,AbortSignal.timeout(10000)])});
 if(!response.ok)throw Error("frame unavailable");const raw=await response.json();const data=resolution===1?parseMinutePositions(raw,frame,line):parsePositions(raw,frame,line);signal.throwIfAborted();cache.put(line,frame,data,resolution);return data;
}
