import {test,expect} from "@playwright/test";
test("foundation map boots in browser",async({page})=>{
  await page.goto("/historico");
  await expect(page.getByRole("heading",{name:/Visão geral histórica/})).toBeVisible();
  await expect(page.getByTestId("mobility-map")).toHaveAttribute("data-map-state","ready",{timeout:15000});
  await expect(page.getByTestId("mobility-map")).not.toHaveAttribute("data-rendered-points","0");
  await expect(page.locator(".maplibregl-canvas")).toHaveCount(1);
  await expect(page.locator(".maplibregl-canvas").first()).toBeVisible();
  await expect(page.locator(".maplibregl-ctrl-zoom-in").first()).toBeVisible();
  await page.locator(".maplibregl-ctrl-zoom-in").first().click();
  await expect(page.getByTestId("mobility-map")).toHaveAttribute("data-map-state","ready");
  await expect(page.getByText("AMOSTRA REAL · NÃO AO VIVO")).toBeVisible();
  await expect(page.getByTestId("snapshot-count")).toHaveText("30 registros exibidos");
  await page.getByRole("button",{name:/Ônibus/}).click();
  await expect(page.getByTestId("snapshot-count")).toHaveText("25 registros exibidos");
});
test("web liveness and disconnected backend state",async({request})=>{
  const r=await request.get("/api/health");expect(r.status()).toBe(200);expect((await r.json()).service).toBe("mobility-web");
  const b=await request.get("/api/backend-health");expect(b.status()).toBe(503);expect((await b.json()).status).toBe("not_configured");
});

test("opt-in sample shows real-data state and failure distinctly",async({page})=>{
  await page.route("**/api/vehicles?mode=bus",r=>r.fulfill({status:200,json:{state:"data",points:[{id:"a",longitude:-43.2,latitude:-22.9}],received_at:"2026-11-28T14:00:00Z"}}));
  await page.goto("/historico");
  await page.getByText("Amostra de mobilidade real (consulta à fonte)").click();
  await page.getByRole("button",{name:"Consultar amostra real"}).click();
  await expect(page.locator(".live-panel").getByRole("status")).toContainText("1 posições");
  await page.getByLabel("Modal").selectOption("brt");
  await page.route("**/api/vehicles?mode=brt",r=>r.fulfill({status:502,json:{state:"unavailable"}}));
  await page.getByRole("button",{name:"Consultar amostra real"}).click();
  await expect(page.locator(".live-panel").getByRole("status")).toContainText("Nenhuma posição exibida");
});

test("bicycle sample is a station layer",async({page})=>{await page.route("**/api/vehicles?mode=bicycle",r=>r.fulfill({status:200,json:{state:"data",points:[{id:"bike",longitude:-43.2,latitude:-22.9,mode:"bicycle"}],received_at:null}}));await page.goto("/historico");await page.getByText("Amostra de mobilidade real (consulta à fonte)").click();await page.getByLabel("Modal").selectOption("bicycle");await page.getByRole("button",{name:"Consultar amostra real"}).click();await expect(page.locator(".live-panel").getByRole("status")).toContainText("1 posições");await expect(page.getByTestId("mobility-map").last()).toHaveAttribute("data-map-state","ready",{timeout:15000});
await expect(page.getByText(/pontos de bicicletas representam estações/)).toBeVisible();});

test("historical evidence, navigation, filters and CSV",async({page})=>{await page.goto("/historico");await expect(page.getByText("123.111",{exact:true})).toBeVisible();await page.getByRole("button",{name:"Linhas",exact:true}).click();await page.getByRole("button",{name:"Histórico",exact:true}).click();await page.getByLabel("Período histórico").selectOption("2026-11-14");await expect(page.locator(".kpi strong").filter({hasText:"43.050"})).toBeVisible();await page.getByRole("button",{name:"Qualidade",exact:true}).click();await expect(page.getByText("8.884",{exact:true})).toBeVisible();await page.getByRole("button",{name:"Relatórios",exact:true}).click();const d=page.waitForEvent("download");await page.getByRole("button",{name:"Baixar CSV"}).click();expect((await d).suggestedFilename()).toBe("mobi-1565-evidencia-historica.csv");});

test("worker asset is JavaScript, not HTML",async({request})=>{const r=await request.get("/maplibre/maplibre-gl-worker.mjs");expect(r.status()).toBe(200);expect(r.headers()["content-type"]).toMatch(/javascript/);expect((await r.text()).slice(0,100)).not.toMatch(/<!doctype|<html/i);});

test("mobile content remains within viewport",async({page})=>{await page.setViewportSize({width:390,height:844});await page.goto("/historico");for(const [area,tab] of [["Operação","Visão geral"],["Linhas","Histórico"],["Qualidade","Qualidade"],["Linhas","Linhas"],["Qualidade","Relatórios"]]){await page.getByRole("navigation",{name:"Seções do CCO"}).getByRole("button",{name:area,exact:true}).click();if(tab!==area)await page.getByRole("button",{name:tab,exact:true}).click();await expect.poll(()=>page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);}});
