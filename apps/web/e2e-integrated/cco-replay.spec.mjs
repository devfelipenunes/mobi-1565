import {test,expect} from "@playwright/test";
test("causal replay and search inside single management interface",async({page,request})=>{
 const r=await request.get("/api/cco/replay");expect(r.ok()).toBe(true);const d=await r.json();expect(d.frames).toHaveLength(90);expect(d.frames[89].cumulative_estimated_passages).toBe(75067);
 await page.goto("/");await page.getByRole("button",{name:"Replay",exact:true}).click();await expect(page.getByRole("heading",{name:"Replay de telemetria"})).toBeVisible();await expect(page.getByText("10:01",{exact:true})).toBeVisible();await page.getByLabel("Minuto do replay").fill("89");await expect(page.getByText("75.067",{exact:true})).toBeVisible();
 await page.getByRole("navigation",{name:"Seções do CCO"}).getByRole("button",{name:"Linhas",exact:true}).click();await page.getByLabel("Buscar linha ou itinerário").fill("483");await page.getByRole("button",{name:"Consultar linhas GTFS"}).click();await expect(page.getByText(/linhas encontradas no cadastro estático/)).toBeVisible();
});
