import {test,expect} from "@playwright/test";
import {mkdir} from "node:fs/promises";
const out="cco-audit";
async function shot(page,name,info){
 await mkdir(out,{recursive:true});const jpeg=await page.screenshot({path:out+"/"+name+".jpg",type:"jpeg",quality:55,animations:"disabled"});
 const encoded=jpeg.toString("base64");console.log("CCO_VISUAL_META:"+JSON.stringify({name,bytes:jpeg.length,length:encoded.length,...info}));
 if(encoded.length<200000)for(let i=0;i<encoded.length;i+=1000)console.log("CCO_VISUAL_PACK:"+name+":"+encoded.slice(i,i+1000));
}
async function metrics(page){return page.evaluate(()=>({viewport:window.innerWidth,scrollWidth:document.documentElement.scrollWidth,domNodes:document.querySelectorAll("*").length,domContentLoaded:Math.round(performance.getEntriesByType("navigation")[0]?.domContentLoadedEventEnd??0),resources:performance.getEntriesByType("resource").length}));}
test("rendered CCO visual evidence and local navigation",async({page})=>{
 await page.setViewportSize({width:1440,height:900});await page.goto("/");await expect(page.getByText("Coordenadas GTFS verificadas.")).toBeVisible();const layout=await page.getByTestId("cco-operation-grid").evaluate(el=>{const [map,queue]=Array.from(el.children).map(c=>c.getBoundingClientRect());return {display:getComputedStyle(el).display,columns:getComputedStyle(el).gridTemplateColumns,sideBySide:queue.left>map.left&&Math.abs(queue.top-map.top)<2,header:getComputedStyle(document.querySelector("header")).backgroundColor};});expect(layout.display).toBe("grid");expect(layout.sideBySide).toBe(true);expect(layout.header).toBe("rgb(10, 46, 92)");await expect(page.getByTestId("mobility-map")).toHaveAttribute("data-map-state","ready",{timeout:15000});await expect(page.getByTestId("mobility-map")).toHaveAttribute("data-map-base","local");await shot(page,"integration-desktop",await metrics(page));
 await page.getByRole("button",{name:"Observações individuais",exact:true}).click();await page.getByTestId("cco-operation-grid").getByRole("button",{name:/Linha \S+/}).first().click();await page.getByRole("heading",{name:"Investigação e evidência"}).scrollIntoViewIfNeeded();await shot(page,"integration-investigation",await metrics(page));
 await page.setViewportSize({width:390,height:844});await page.goto("/gestao");await expect(page.getByRole("heading",{name:"Central de investigação"})).toBeVisible();await shot(page,"integration-mobile",await metrics(page));expect((await metrics(page)).scrollWidth).toBeLessThanOrEqual(390);
});
test("reference prototype rendered without external network",async({page})=>{
 test.skip(!process.env.CCO_REFERENCE_URL,"reference server not configured");
 test.setTimeout(90000);await page.emulateMedia({reducedMotion:"reduce"});
 await page.route("**/*",route=>new URL(route.request().url()).hostname==="127.0.0.1"?route.continue():route.abort());
 await page.addInitScript(()=>{localStorage.setItem("ri_onboarding_v1","1");});
 await page.setViewportSize({width:1440,height:900});await page.goto(process.env.CCO_REFERENCE_URL);
 await expect(page.locator("#queue .ev").first()).toBeVisible();await expect(page.locator("#onb-w")).toBeHidden();await shot(page,"reference-desktop",await metrics(page));
 for(const tab of ["linhas","operadoras","avisos"]){await page.locator('a[data-v="'+tab+'"]').click();await expect(page.locator("#v-"+tab)).toBeVisible();await shot(page,"reference-"+tab,await metrics(page));}
 await page.setViewportSize({width:390,height:844});await page.locator('a[data-v="operacao"]').click();await expect(page.locator("#v-operacao")).toBeVisible();await shot(page,"reference-mobile",await metrics(page));
});
