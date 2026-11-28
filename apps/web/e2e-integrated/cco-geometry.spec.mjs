import {test,expect} from "@playwright/test";
test("actual GTFS geometry is joined to candidate IDs and rendered",async({request,page})=>{
 const p=await request.get("/api/operations/investigations?dual_only=true&offset=0");expect(p.ok()).toBe(true);const d=await p.json();
 const ids=d.items.map(x=>x.id);const u="/api/cco/geometry?"+new URLSearchParams({ids:ids.join(","),snapshot:d.snapshot_sha256});
 const r=await request.get(u);expect(r.ok()).toBe(true);const g=await r.json();expect(g.historical_only).toBe(true);expect(g.points.map(x=>x.stop_id)).toEqual(d.items.map(x=>x.stop_id));expect(g.points.map(x=>x.id)).toEqual(ids);
 expect((await request.get("/api/cco/geometry?ids="+ids[0]+"&snapshot="+"a".repeat(64))).status()).toBe(409);
 await page.goto("/gestao");await expect(page.getByText("Coordenadas GTFS verificadas.")).toBeVisible();await expect(page.getByTestId("mobility-map")).toBeVisible();await expect(page.getByTestId("mobility-map")).toHaveAttribute("data-map-state","ready",{timeout:15000});await expect(page.getByTestId("mobility-map")).not.toHaveAttribute("data-rendered-points","0");
 await page.getByRole("radio",{name:"Observações individuais",exact:true}).click();await page.getByTestId("cco-operation-grid").getByRole("button",{name:/Linha \S+/}).first().click();await expect(page.getByTestId("mobility-map")).toHaveAttribute("data-map-state","ready",{timeout:15000});
});

test("all filtered stops represented independently of candidate pagination",async({request,page})=>{
 const p=await request.get("/api/operations/investigations?dual_only=false");const d=await p.json();expect(d.total).toBe(4274);
 const g=await request.get("/api/cco/geometry-summary?"+new URLSearchParams({snapshot:d.snapshot_sha256,dual_only:"false"}));expect(g.ok()).toBe(true);const s=await g.json();expect(s.points).toHaveLength(1728);expect(s.points.reduce((a,x)=>a+x.observation_count,0)).toBe(4274);
 await page.goto("/");await expect(page.getByText("1.728 paradas · 4.274 observações")).toBeVisible();await expect(page.getByTestId("mobility-map")).toHaveAttribute("data-map-state","ready",{timeout:15000});
 await page.getByRole("navigation",{name:"Seções do CCO"}).getByRole("button",{name:"Linhas",exact:true}).click();await page.getByRole("button",{name:"Consultar linhas GTFS"}).click();await expect(page.getByText(/494 linhas no cadastro estático/)).toBeVisible();
});
