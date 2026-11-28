import {test,expect} from "@playwright/test";
test("foundation map boots in browser",async({page})=>{
  await page.goto("/");
  await expect(page.getByRole("heading",{name:/Mobilidade urbana/})).toBeVisible();
  await expect(page.locator(".maplibregl-canvas").first()).toBeVisible();
  await expect(page.locator(".maplibregl-ctrl-zoom-in").first()).toBeVisible();
  await page.locator(".maplibregl-ctrl-zoom-in").first().click();
  await expect(page.getByText("Mapa indisponível neste navegador.")).toHaveCount(0);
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
  await page.goto("/");
  await page.getByText("Amostra de mobilidade real (consulta à fonte)").click();
  await page.getByRole("button",{name:"Consultar amostra real"}).click();
  await expect(page.getByRole("status")).toContainText("1 posições");
  await page.getByRole("combobox").selectOption("brt");
  await page.route("**/api/vehicles?mode=brt",r=>r.fulfill({status:502,json:{state:"unavailable"}}));
  await page.getByRole("button",{name:"Consultar amostra real"}).click();
  await expect(page.getByRole("status")).toContainText("Nenhuma posição exibida");
});

test("bicycle sample is a station layer",async({page})=>{await page.route("**/api/vehicles?mode=bicycle",r=>r.fulfill({status:200,json:{state:"data",points:[{id:"bike",longitude:-43.2,latitude:-22.9,mode:"bicycle"}],received_at:null}}));await page.goto("/");await page.getByText("Amostra de mobilidade real (consulta à fonte)").click();await page.getByRole("combobox").selectOption("bicycle");await page.getByRole("button",{name:"Consultar amostra real"}).click();await expect(page.getByRole("status")).toContainText("1 posições");await expect(page.getByText(/pontos de bicicletas representam estações/)).toBeVisible();});
