import {test,expect} from "@playwright/test";
test("line profile, operator evidence and deterministic guidance",async({page,request})=>{
 const p=await request.get("/api/operations/investigations?order=review");expect(p.ok()).toBe(true);const c=await p.json();expect(c.items.every(x=>x.support==="dual_supported")).toBe(true);
 const r=await request.get("/api/cco/intelligence?view=operators");expect(r.ok()).toBe(true);expect((await r.json()).items.reduce((a,x)=>a+x.records,0)).toBe(2442);
 await page.goto("/");await page.getByRole("radio",{name:"Observações individuais",exact:true}).click();await page.getByLabel("Ordenação da fila").selectOption("review");await page.getByTestId("cco-operation-grid").getByRole("button",{name:/Linha \S+/}).first().click();await expect(page.getByRole("heading",{name:/Assistente de investigação/})).toBeVisible();await expect(page.getByText("Conclusão: exige revisão humana.",{exact:false})).toBeVisible();
 await page.getByRole("navigation",{name:"Seções do CCO"}).getByRole("button",{name:"Linhas",exact:true}).click();await page.getByLabel("Buscar linha ou itinerário").fill("483");await page.getByRole("button",{name:"Consultar linhas GTFS"}).click();await page.getByRole("button",{name:"Ver perfil",exact:true}).first().click();await expect(page.getByRole("heading",{name:/Perfil histórico da linha 483/})).toBeVisible();
});
