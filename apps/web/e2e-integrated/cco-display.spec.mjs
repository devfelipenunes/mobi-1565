import {test,expect} from "@playwright/test";
test("complete offline network and receipt-position frame",async({request,page})=>{
 const n=await request.get("/api/cco/display?view=network");expect(n.ok()).toBe(true);expect((await n.json()).total).toBe(961);
 const p=await request.get("/api/cco/display?view=positions&frame=0");expect(p.ok()).toBe(true);expect((await p.json()).total).toBe(2768);
 await page.goto("/");await page.getByRole("button",{name:"Rede",exact:true}).click();await expect(page.getByLabel("Carregar trajetos GTFS",{exact:true})).not.toBeChecked();await page.getByLabel("Carregar trajetos GTFS",{exact:true}).check();await expect(page.getByText("Rede GTFS carregada.")).toBeVisible({timeout:15000});await expect(page.getByTestId("mobility-map")).toHaveAttribute("data-network-lines","961");await expect(page.getByTestId("mobility-map")).toHaveAttribute("data-map-state","ready",{timeout:15000});
 await page.getByLabel("Mostrar posições históricas").check();await expect(page.getByText("2.768",{exact:true})).toBeVisible();await expect.poll(async()=>Number(await page.getByTestId("mobility-map").getAttribute("data-rendered-points")),{timeout:15000}).toBeGreaterThan(0);
});

