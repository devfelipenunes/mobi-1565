import {test,expect} from "@playwright/test";
test("Next bridge to actual FastAPI over TLS",async({request,page})=>{
  const h=await request.get("/api/backend-health");
  expect(h.status()).toBe(200);
  expect((await h.json()).service).toBe("mobility-api");
  const evidence=await request.get("/api/operations/evidence");
  expect(evidence.status()).toBe(200);
  expect((await evidence.json()).totals.intervals).toBe(123111);
  const lines=await request.get("/api/operations/lines");
  expect(lines.status()).toBe(200);
  expect((await lines.json()).total).toBe(494);
  for(const mode of ["bus","brt","tram","bicycle"]){
    const r=await request.get("/api/vehicles?mode="+mode);
    expect(r.status()).toBe(200);
    const body=await r.json();
    expect(body.state).toBe("data");
    expect(body.points).toHaveLength(1);
    expect(body.points[0]).toMatchObject({longitude:-43.2,latitude:-22.9,mode});
    expect(JSON.stringify(body)).not.toContain("fixture-1");
  }
  await page.goto("/historico");
  await page.getByText("Amostra de mobilidade real (consulta à fonte)").click();
  await page.getByLabel("Modal").selectOption("bicycle");
  await page.getByRole("button",{name:"Consultar amostra real"}).click();
  await expect(page.locator(".live-panel").getByRole("status")).toContainText("1 posições");
  await expect(page.getByTestId("mobility-map").last()).toHaveAttribute("data-map-state","ready",{timeout:15000});
  await expect(page.getByTestId("mobility-map").last()).not.toHaveAttribute("data-rendered-points","0");
  await expect(page.locator(".maplibregl-canvas").last()).toBeVisible();
});

test("verified historical sources and investigations reach the dashboard",async({request,page})=>{
 const s=await request.get("/api/operations/source-evidence");expect(s.status()).toBe(200);expect((await s.json()).official.rows).toBe(2442);
 const r=await request.get("/api/operations/investigations?dual_only=true");expect(r.status()).toBe(200);expect((await r.json()).total).toBe(1560);
 expect((await request.get("/api/operations/investigations?day=2026-08-24")).status()).toBe(400);
 await page.goto("/historico");await page.getByRole("navigation",{name:"Seções do CCO"}).getByRole("button",{name:"Qualidade",exact:true}).click();await expect(page.getByText("Telemetria · amostra histórica")).toBeVisible();await expect(page.getByText("Reconciliação indisponível.",{exact:false})).toBeVisible();
 await page.getByRole("navigation",{name:"Seções do CCO"}).getByRole("button",{name:"Linhas",exact:true}).click();await page.getByRole("button",{name:"Histórico",exact:true}).click();await expect(page.getByText("1.560 observações encontradas")).toBeVisible();await page.getByRole("button",{name:"Ver evidência"}).first().click();await expect(page.getByText("Evidência para revisão humana",{exact:false})).toBeVisible();
});

test("closure: rankings, episodes, members, official and territory",async({request,page})=>{const root="/api/operations/review?mode=";const ranks=await request.get(root+"rankings");expect(ranks.status()).toBe(200);expect((await ranks.json()).total).toBe(528);const eps=await request.get(root+"episodes");expect(eps.status()).toBe(200);const ep=await eps.json();expect(ep.total).toBe(283);const members=await request.get(root+"members&id="+ep.items[0].id);expect(members.status()).toBe(200);expect((await members.json()).total).toBe(ep.items[0].observations);const off=await request.get(root+"official");expect(off.status()).toBe(200);expect((await off.json()).totals.records).toBe(2442);expect((await request.get(root+"territory")).status()).toBe(200);expect((await request.get(root+"members&id=../secret")).status()).toBe(400);await page.goto("/historico");await page.getByRole("navigation",{name:"Seções do CCO"}).getByRole("button",{name:"Linhas",exact:true}).click();await expect(page.getByText("528 registros neste filtro")).toBeVisible();await page.getByRole("button",{name:"Episódios históricos"}).click();await expect(page.getByText("283 registros neste filtro")).toBeVisible();await page.getByRole("button",{name:"Ver observações"}).first().click();await expect(page.getByRole("button",{name:"JSON desta página"})).toBeVisible();const dl=page.waitForEvent("download");await page.getByRole("button",{name:"JSON desta página"}).click();expect((await dl).suggestedFilename()).toBe("evidencias-pagina.json");await page.getByRole("navigation",{name:"Seções do CCO"}).getByRole("button",{name:"Linhas",exact:true}).click();await page.getByRole("button",{name:"Histórico",exact:true}).click();await expect(page.getByText("Recorrência territorial")).toBeVisible();await page.getByRole("navigation",{name:"Seções do CCO"}).getByRole("button",{name:"Qualidade",exact:true}).click();await expect(page.getByText("Partidas oficialmente apuradas")).toBeVisible();});

test("V1 contextual overview and human review export",async({page,request})=>{
 const r=await request.get("/api/operations/context");expect(r.status()).toBe(200);const c=await r.json();expect(c.days.reduce((s,d)=>s+d.nominal,0)).toBe(102387);expect(c.days.reduce((s,d)=>s+d.nominalLong,0)).toBe(4274);
 await page.goto("/historico");await expect(page.getByRole("heading",{name:"Visão geral histórica"})).toBeVisible();await expect(page.getByText("83,2%",{exact:true})).toBeVisible();
 await page.getByRole("button",{name:"Investigar ranking contextualizado →"}).click();await expect(page.getByText("528 registros neste filtro")).toBeVisible();
 await page.getByRole("button",{name:"Episódios históricos"}).click();await page.getByRole("button",{name:"Ver observações"}).first().click();
 await expect(page.getByRole("button",{name:"Registrar revisão local"})).toBeDisabled();await page.getByLabel("Justificativa").fill("Revisar evidências de regularidade.");await page.getByRole("button",{name:"Registrar revisão local"}).click();await expect(page.getByText("Revisão registrada nesta tela.",{exact:false})).toBeVisible();
 const d=page.waitForEvent("download");await page.getByRole("button",{name:"Exportar decisão JSON"}).click();expect((await d).suggestedFilename()).toMatch(/^rio-integra-revisao-/);
});

test("audit: nominal ranking preserves context and export contents",async({page,request})=>{
 const base="/api/operations/review?mode=";
 const r=await request.get(base+"rankings&day=2026-11-07");expect(r.status()).toBe(200);const rankings=await r.json();expect(rankings.reference_coverage.nominal_reference).toBe(33337);expect(rankings.reference_coverage.intervals).toBe(39969);
 const row=rankings.items.find(x=>x.nominal_long>0);expect(row).toBeTruthy();
 await page.goto("/historico");await page.getByRole("navigation",{name:"Seções do CCO"}).getByRole("button",{name:"Linhas",exact:true}).click();await page.getByLabel("Data da consulta").selectOption("2026-11-07");await expect(page.getByText("Referência nominal disponível em 33.337 de 39.969 intervalos elegíveis",{exact:false})).toBeVisible();await page.locator("button:not([disabled])").filter({hasText:"Investigar linha"}).first().click();
 await expect(page.getByLabel("Referência")).toHaveValue("nominal_long");await expect(page.getByRole("button",{name:"Ver observações"}).first()).toBeVisible();
 await page.getByRole("button",{name:"Ver observações"}).first().click();await expect(page.getByText("Sem histórico suficiente",{exact:true}).first()).toBeVisible();
 const pending=page.waitForEvent("download");await page.getByRole("button",{name:"JSON desta página"}).click();const file=await pending;const stream=await file.createReadStream();const chunks=[];for await(const chunk of stream)chunks.push(chunk);const data=JSON.parse(Buffer.concat(chunks).toString());expect(data.historical_only).toBe(true);expect(data.query.mode).toBe("members");expect(data.episode_id).toBe(data.query.id);expect(data.reference_coverage.days).toEqual(["2026-11-07"]);expect(data.snapshot_sha256).toMatch(/^[a-f0-9]{64}$/);expect(data.items.length).toBeLessThanOrEqual(25);expect(data.items.every(x=>x.date==="2026-11-07"&&x.support==="nominal_only_no_history")).toBe(true);
});
