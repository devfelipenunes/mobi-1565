import {test,expect} from "@playwright/test";
test("actual GTFS geometry is joined to candidate IDs and rendered",async({request,page})=>{
 const p=await request.get("/api/operations/investigations?dual_only=true&offset=0");expect(p.ok()).toBe(true);const d=await p.json();
 const ids=d.items.map(x=>x.id);const u="/api/cco/geometry?"+new URLSearchParams({ids:ids.join(","),snapshot:d.snapshot_sha256});
 const r=await request.get(u);expect(r.ok()).toBe(true);const g=await r.json();expect(g.historical_only).toBe(true);expect(g.points.map(x=>x.stop_id)).toEqual(d.items.map(x=>x.stop_id));expect(g.points.map(x=>x.id)).toEqual(ids);
 expect((await request.get("/api/cco/geometry?ids="+ids[0]+"&snapshot="+"a".repeat(64))).status()).toBe(409);
 await page.goto("/gestao");await expect(page.getByText("Coordenadas GTFS verificadas.")).toBeVisible();await expect(page.getByTestId("mobility-map")).toBeVisible();await expect(page.getByTestId("mobility-map")).toHaveAttribute("data-map-state","ready",{timeout:15000});await expect(page.getByTestId("mobility-map")).not.toHaveAttribute("data-rendered-points","0");
 await page.locator("button[aria-pressed]").first().click();await expect(page.getByTestId("mobility-map")).toHaveAttribute("data-map-state","ready",{timeout:15000});
});
