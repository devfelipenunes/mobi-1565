import {parsePositions,type Positions} from "./cco-display.ts";
export const FRAME_COUNT=18;
export function frameKey(line:string,frame:number){return JSON.stringify([line,frame]);}
export class FrameCache{
 private readonly entries=new Map<string,Positions>();
 private readonly limit:number;
 constructor(limit=12){if(!Number.isInteger(limit)||limit<1||limit>18)throw Error("cache limit");this.limit=limit;}
 get(line:string,frame:number){const k=frameKey(line,frame),v=this.entries.get(k);if(v){this.entries.delete(k);this.entries.set(k,v);}return v;}
 put(line:string,frame:number,value:Positions){if(value.frame!==frame)throw Error("frame mismatch");const k=frameKey(line,frame);this.entries.delete(k);this.entries.set(k,value);while(this.entries.size>this.limit)this.entries.delete(this.entries.keys().next().value!);}
}
export function frameTime(frame:number){if(!Number.isInteger(frame)||frame<0||frame>=FRAME_COUNT)throw Error("frame");const minutes=601+5*frame;return String(Math.floor(minutes/60)).padStart(2,"0")+":"+String(minutes%60).padStart(2,"0");}
export function matchesClock(value:Positions,clock?:string){return !clock||Date.parse(value.available_at)<=Date.parse(clock);}
export async function readFrame(cache:FrameCache,line:string,frame:number,signal:AbortSignal,fetcher:typeof fetch=fetch){
 signal.throwIfAborted();const hit=cache.get(line,frame);if(hit)return hit;
 const response=await fetcher("/api/cco/display?"+new URLSearchParams({view:"positions",line,frame:String(frame)}),{signal:AbortSignal.any([signal,AbortSignal.timeout(10000)])});
 if(!response.ok)throw Error("frame unavailable");const data=parsePositions(await response.json(),frame,line);signal.throwIfAborted();cache.put(line,frame,data);return data;
}
