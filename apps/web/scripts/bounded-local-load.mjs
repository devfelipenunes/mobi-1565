// Controlled load on local application only, no public mobility upstreams.
import {performance} from "node:perf_hooks";
const origin="http://127.0.0.1:3000";
const path="/api/health";
const results=[];
for(const concurrency of [1,5,10]){
 const start=performance.now(),times=[],statuses={};let cursor=0;
 await Promise.all(Array.from({length:concurrency},async()=>{while(cursor++<50){const t=performance.now();try{const r=await fetch(origin+path,{signal:AbortSignal.timeout(5000)});await r.arrayBuffer();statuses[r.status]=(statuses[r.status]??0)+1;}catch{statuses.error=(statuses.error??0)+1;}times.push(performance.now()-t);}}));
 times.sort((a,b)=>a-b);results.push({concurrency,requests:times.length,statuses,median_ms:Math.round(times[Math.ceil(times.length*.5)-1]),p95_ms:Math.round(times[Math.ceil(times.length*.95)-1]),elapsed_ms:Math.round(performance.now()-start)});
}
console.log("LOCAL_LOAD:"+JSON.stringify(results));
if(results.some(r=>r.statuses[200]!==50))process.exitCode=1;
