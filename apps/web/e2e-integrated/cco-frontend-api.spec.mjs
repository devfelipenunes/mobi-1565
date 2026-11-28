import {test,expect} from "@playwright/test";
test("operation uses independently validated layers without misrepresenting GPS scope",async({page})=>{
 await page.goto("/");
 await expect(page.getByRole("navigation",{name:"Seções do CCO"}).getByRole("button")).toHaveCount(5);
 await expect(page.getByText("Coordenadas GTFS verificadas.")).toBeVisible();
 await expect(page.getByTestId("mobility-map")).toHaveAttribute("data-network-lines","961");
 await page.getByLabel("GPS histórico",{exact:true}).check();
 await expect(page.getByText(/2.768 posições/)).toBeVisible();
 await expect(page.getByText(/períodos distintos/)).toBeVisible();
 await page.getByLabel("Data",{exact:true}).selectOption("2026-11-07");
 await expect(page.getByLabel("GPS histórico",{exact:true})).toBeDisabled();
 await expect(page.getByText(/GPS disponível apenas em 21\/11/)).toBeVisible();
 await page.getByRole("button",{name:"Planejamento",exact:true}).click();
 await expect(page.getByRole("heading",{name:"Onde investigar primeiro"})).toBeVisible();
 await expect(page.getByText("528 registros")).toBeVisible();
});

test("stop drilldown matches full filtered stop counts beyond page",async({page,request})=>{const q=await (await request.get("/api/operations/investigations")).json();const geo=await (await request.get("/api/cco/geometry-summary?"+new URLSearchParams({snapshot:q.snapshot_sha256}))).json();const initial=new Set(q.items.map(c=>c.stop_id));const stop=geo.points.find(p=>!initial.has(p.id));expect(stop).toBeTruthy();const res=await request.get("/api/operations/investigations?"+new URLSearchParams({stop_id:stop.id}));expect(res.ok()).toBeTruthy();const d=await res.json();expect(d.total).toBe(stop.observation_count);expect(d.snapshot_sha256).toBe(q.snapshot_sha256);expect(d.items.every(c=>c.stop_id===stop.id)).toBeTruthy();await page.goto("/");await page.getByLabel("Localizar parada",{exact:true}).selectOption(stop.id);await expect(page.getByText("Observações vinculadas à parada.")).toBeVisible();await expect(page.getByRole("heading",{name:"Observações da parada "+stop.id})).toBeVisible();});
