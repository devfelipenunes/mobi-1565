import {test,expect} from "@playwright/test";
test("operation uses independently validated layers without misrepresenting GPS scope",async({page})=>{
 await page.goto("/");
 await expect(page.getByRole("navigation",{name:"Seções do CCO"}).getByRole("button")).toHaveCount(5);
 await expect(page.getByText("Coordenadas GTFS verificadas.")).toBeVisible();
 await page.getByRole("button",{name:/^Camadas/}).click();await expect(page.getByRole("switch",{name:"Linhas",exact:true})).toHaveAttribute("aria-checked","false");
 await expect(page.getByTestId("mobility-map")).toHaveAttribute("data-network-lines","0");
 await page.getByRole("switch",{name:"Linhas",exact:true}).click();
 await expect(page.getByTestId("mobility-map")).toHaveAttribute("data-network-lines","961",{timeout:15000});
 await page.getByRole("switch",{name:"Ônibus",exact:true}).click();
 await expect(page.getByText(/2.768 posições/)).toBeVisible();
 await expect(page.getByText(/períodos distintos/)).toBeVisible();
 await page.getByLabel("Data",{exact:true}).selectOption("2026-11-07");
 await expect(page.getByText(/GPS disponível apenas em 21\/11/)).toBeVisible();await page.getByRole("button",{name:/^Camadas/}).click();await expect(page.getByRole("switch",{name:"Ônibus",exact:true})).toBeDisabled();
 await expect(page.getByText(/GPS disponível apenas em 21\/11/)).toBeVisible();
 await page.getByRole("navigation",{name:"Seções do CCO"}).getByRole("button",{name:"Linhas",exact:true}).click();await page.getByRole("button",{name:"Planejamento",exact:true}).click();
 await expect(page.getByRole("heading",{name:"Onde investigar primeiro"})).toBeVisible();
 await expect(page.getByText("528 registros")).toBeVisible();
});

test("stop drilldown matches full filtered stop counts beyond page",async({page,request})=>{const q=await (await request.get("/api/operations/investigations")).json();const geo=await (await request.get("/api/cco/geometry-summary?"+new URLSearchParams({snapshot:q.snapshot_sha256}))).json();const initial=new Set(q.items.map(c=>c.stop_id));const stop=geo.points.find(p=>!initial.has(p.id));expect(stop).toBeTruthy();const res=await request.get("/api/operations/investigations?"+new URLSearchParams({stop_id:stop.id}));expect(res.ok()).toBeTruthy();const d=await res.json();expect(d.total).toBe(stop.observation_count);expect(d.snapshot_sha256).toBe(q.snapshot_sha256);expect(d.items.every(c=>c.stop_id===stop.id)).toBeTruthy();await page.goto("/");await page.getByLabel("Localizar parada",{exact:true}).selectOption(stop.id);await expect(page.getByText("Observações vinculadas à parada.")).toBeVisible();await expect(page.getByRole("heading",{name:"Observações da parada "+stop.id})).toBeVisible();});

test("reference API periods, financial scenarios and territorial pagination remain explicit",async({request})=>{const c=await request.get("/api/cco/contrato?dia=2026-01-03");expect(c.ok()).toBeTruthy();const d=await c.json();expect(d.verification).toBe("not_independently_reproduced");expect(d.items).toHaveLength(4);expect((await request.get("/api/cco/contrato?dia=2026-11-21")).status()).toBe(404);const f=await (await request.get("/api/cco/financeiro")).json();expect(f.tariff_verified).toBe(false);expect(f.items.every(o=>o.scenario_adjusted<=o.scenario_unadjusted)).toBe(true);const a=await (await request.get("/api/cco/acessibilidade")).json();expect(a.total).toBe(1072);expect(a.items).toHaveLength(25);expect((await request.get("/api/cco/acessibilidade?offset=1073")).status()).toBe(400);});
test("episode insight and planning are grounded in matching catalog",async({request})=>{const e=(await (await request.get("/api/cco/catalog?view=episodes&kind=nominal_long")).json()).items[0];const g=await request.get("/api/cco/intelligence?view=episode&id="+e.id);expect(g.ok()).toBeTruthy();const d=await g.json();expect(d.points.reduce((n,p)=>n+p.observation_count,0)).toBe(e.observations);expect(d.analysis_mode).toBe("deterministic");const a=await request.post("/api/cco/analise",{data:{id:e.id}});expect(a.ok()).toBeTruthy();expect((await a.json()).mode).toBe("rules");expect((await request.post("/api/cco/analise",{data:{id:e.id,prompt:"extra"}})).status()).toBe(400);const r=(await (await request.get("/api/cco/catalog?view=rankings")).json()).items[0];const p=await request.get("/api/cco/planejamento?"+new URLSearchParams({line:r.line,day:r.date,direction:r.direction_id}));expect(p.ok()).toBeTruthy();const x=await p.json();expect(x.nominal_long).toBe(r.nominal_long);expect(x.intervention_verified).toBe(false);});
