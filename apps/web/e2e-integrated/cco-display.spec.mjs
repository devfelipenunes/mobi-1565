import {test,expect} from "@playwright/test";
test("complete offline network and receipt-position frame",async({request,page})=>{
 const n=await request.get("/api/cco/display?view=network");expect(n.ok()).toBe(true);expect((await n.json()).total).toBe(961);
 const p=await request.get("/api/cco/display?view=positions&frame=0");expect(p.ok()).toBe(true);expect((await p.json()).total).toBe(2768);
 await page.goto("/");await page.getByRole("button",{name:"Rede",exact:true}).click();await expect(page.getByLabel("Carregar trajetos GTFS",{exact:true})).not.toBeChecked();await page.getByLabel("Carregar trajetos GTFS",{exact:true}).check();await expect(page.getByText("Rede GTFS carregada.")).toBeVisible({timeout:15000});await expect(page.getByTestId("mobility-map")).toHaveAttribute("data-network-lines","961");await expect(page.getByTestId("mobility-map")).toHaveAttribute("data-map-state","ready",{timeout:15000});
 await page.getByLabel("Mostrar posições históricas").check();await expect(page.getByText("2.768",{exact:true})).toBeVisible();await expect.poll(async()=>Number(await page.getByTestId("mobility-map").getAttribute("data-rendered-points"))).toBeGreaterThan(0);
});

test("historical player labels real time, retains map and seeks validated frames",async({page})=>{
 await page.goto("/");await page.getByLabel("GPS histórico",{exact:true}).check();
 const player=page.getByRole("group",{name:"Reprodução GPS histórica"});await expect(player.getByText("21/11 · 10:01 BRT")).toBeVisible();
 await expect(player.getByRole("status")).toContainText("Quadro carregado.");await expect(page.getByTestId("mobility-map")).toHaveAttribute("data-map-state","ready");
 await player.getByRole("button",{name:"Próximo quadro"}).click();await expect(player.getByText("21/11 · 10:06 BRT")).toBeVisible();await expect(player.getByRole("status")).toContainText("posições exibidas às 10:06");
 await player.getByRole("button",{name:"Quadro anterior"}).click();await expect(player.getByRole("status")).toContainText("posições exibidas às 10:01");
 await player.getByRole("button",{name:"Reproduzir"}).click();await expect(player.getByText("21/11 · 10:06 BRT")).toBeVisible({timeout:10000});await player.getByRole("button",{name:"Pausar"}).click();
 await page.setViewportSize({width:390,height:844});expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});
