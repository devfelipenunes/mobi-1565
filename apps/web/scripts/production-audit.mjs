import {chromium} from "@playwright/test";
import {mkdir,writeFile} from "node:fs/promises";
import {performance} from "node:perf_hooks";
const origin="https://mobi-1565-six.vercel.app",out="audit-results";
await mkdir(out,{recursive:true});
const paths=["/","/api/health","/api/backend-health","/api/operations/evidence","/api/operations/lines","/api/vehicles?mode=bus","/api/vehicles?mode=invalid","/docs"];
const api=[];
for(const path of paths){const samples=[];for(let i=0;i<3;i++){const t=performance.now();try{const r=await fetch(origin+path,{redirect:"error",signal:AbortSignal.timeout(10000)});const h=performance.now();const b=await r.arrayBuffer();samples.push({status:r.status,ttfb_ms:Math.round(h-t),total_ms:Math.round(performance.now()-t),bytes:b.byteLength,cache:r.headers.get("x-vercel-cache")});}catch(e){samples.push({error:String(e).slice(0,120)});}await new Promise(r=>setTimeout(r,250));}const times=samples.map(s=>s.total_ms).filter(Number.isFinite).sort((a,b)=>a-b);api.push({path,samples,median_ms:times.length?times[Math.floor(times.length/2)]:null});}
const browser=await chromium.launch({args:["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
const views=[];
for(const viewport of [{width:1440,height:900},{width:390,height:844}]){
 const context=await browser.newContext({viewport,deviceScaleFactor:1});const page=await context.newPage();const errors=[],failed=[],bad=[];
 page.on("pageerror",e=>errors.push(String(e).slice(0,160)));page.on("requestfailed",r=>failed.push({host:new URL(r.url()).hostname,error:r.failure()?.errorText}));
 page.on("response",r=>{if(r.status()>=400)bad.push({host:new URL(r.url()).hostname,path:new URL(r.url()).pathname.slice(0,100),status:r.status()});});
 await page.addInitScript(()=>{window.audit={lcp:0,cls:0,longTasks:0};for(const [type,fn] of [["largest-contentful-paint",e=>window.audit.lcp=e.startTime],["layout-shift",e=>{if(!e.hadRecentInput)window.audit.cls+=e.value;}],["longtask",()=>window.audit.longTasks++]]){try{new PerformanceObserver(l=>l.getEntries().forEach(fn)).observe({type,buffered:true});}catch{}}});
 const started=performance.now();const resp=await page.goto(origin,{waitUntil:"domcontentloaded",timeout:30000});const heading=await page.getByRole("heading",{name:"Operação agora"}).isVisible().catch(()=>false);
 let mapMs=null;try{await page.locator("[data-map-state=ready]").first().waitFor({state:"visible",timeout:15000});mapMs=Math.round(performance.now()-started);}catch{}
 await page.waitForTimeout(2500);await page.screenshot({path:out+"/agora-"+viewport.width+".png",fullPage:true});
 const perf=await page.evaluate(()=>{const n=performance.getEntriesByType("navigation")[0];const resources=performance.getEntriesByType("resource").reduce((o,r)=>{const h=new URL(r.name).hostname;const x=o[h]??={count:0,transferBytes:0};x.count++;x.transferBytes+=r.transferSize||0;return o;},{});return {ttfb_ms:Math.round(n.responseStart),dom_content_ms:Math.round(n.domContentLoadedEventEnd),load_ms:Math.round(n.loadEventEnd),lcp_ms:Math.round(window.audit.lcp),cls:window.audit.cls,long_tasks:window.audit.longTasks,resources,documentWidth:document.documentElement.scrollWidth,viewportWidth:innerWidth,canvasCount:document.querySelectorAll("canvas.maplibregl-canvas").length,mapState:document.querySelector("[data-map-state]")?.getAttribute("data-map-state"),renderedPoints:Number(document.querySelector("[data-rendered-points]")?.getAttribute("data-rendered-points")??0)};});
 const flows=[];if(heading){for(const name of ["Histórico","Qualidade dos dados","Linhas e sentidos","Relatórios"]){const t=performance.now();await page.getByRole("button",{name,exact:true}).click();const ok=await page.getByRole("heading",{name,exact:true}).first().isVisible();if(name==="Linhas e sentidos"){await page.getByRole("button",{name:"Consultar linhas GTFS"}).click();await page.getByRole("status").filter({hasText:/configurado|indisponível|carregado/}).waitFor({timeout:7000}).catch(()=>{});}flows.push({name,ok,elapsed_ms:Math.round(performance.now()-t)});await page.screenshot({path:out+"/"+name.replaceAll(" ","-")+"-"+viewport.width+".png",fullPage:true});}}
 views.push({viewport,status:resp?.status(),heading,mapCanvasVisibleMs:mapMs,perf,flows,errors,failed:failed.slice(0,20),bad:bad.slice(0,20)});await context.close();
}
await browser.close();
const result={origin,date:new Date().toISOString(),method:"3 sequential requests per path; two fresh Chromium contexts; lab network and software WebGL. Not field CWV or load test; cross-origin transfer sizes may be hidden; ready and rendered point count verify observation rendering, not visual basemap completeness.",api,views};
await writeFile(out+"/report.json",JSON.stringify(result,null,2));console.log("AUDIT_RESULT:"+JSON.stringify(result));
