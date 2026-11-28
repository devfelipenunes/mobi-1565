import {test,expect} from "@playwright/test";
test("foundation map boots in browser",async({page})=>{
  await page.goto("/");
  await expect(page.getByRole("heading",{name:/Mobilidade urbana/})).toBeVisible();
  await expect(page.locator(".maplibregl-canvas")).toBeVisible();
  await expect(page.locator(".maplibregl-ctrl-zoom-in")).toBeVisible();
  await page.locator(".maplibregl-ctrl-zoom-in").click();
  await expect(page.getByText("Mapa indisponível neste navegador.")).toHaveCount(0);
  await expect(page.getByText(/pontos sintéticos/)).toBeVisible();
});
test("web liveness and disconnected backend state",async({request})=>{
  const r=await request.get("/api/health");expect(r.status()).toBe(200);expect((await r.json()).service).toBe("mobility-web");
  const b=await request.get("/api/backend-health");expect(b.status()).toBe(503);expect((await b.json()).status).toBe("not_configured");
});
