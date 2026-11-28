import {test,expect} from "@playwright/test";
test("real episodes, members and rankings through bounded CCO BFF",async({request,page})=>{
 const ep=await request.get("/api/cco/catalog?view=episodes&kind=dual_long&limit=1");expect(ep.ok()).toBe(true);const e=await ep.json();expect(e.total).toBe(283);expect(e.items).toHaveLength(1);expect(e.items[0].kind).toBe("dual_long");expect(e.items[0].support).toBeTruthy();expect(e.reference_coverage.nominal_reference).toBe(102387);
 const mem=await request.get("/api/cco/catalog?view=members&episode="+e.items[0].id);expect(mem.ok()).toBe(true);const m=await mem.json();expect(m.total).toBe(e.items[0].observations);expect(m.snapshot_sha256).toBe(e.snapshot_sha256);expect(m.episode_id).toBe(e.items[0].id);expect(m.items.every(x=>x.support==="dual_supported")).toBe(true);expect(m.items.every(x=>x.line===e.items[0].line&&x.dual_reference)).toBe(true);
 const rank=await request.get("/api/cco/catalog?view=rankings&limit=2");expect(rank.ok()).toBe(true);const r=await rank.json();expect(r.total).toBe(528);expect(r.items).toHaveLength(2);
 expect((await request.get("/api/cco/catalog?view=episodes&limit=51")).status()).toBe(400);
 await page.goto("/gestao");await page.getByRole("button",{name:"Episódios",exact:true}).click();await expect(page.getByText("891 registros")).toBeVisible();await page.locator("button[aria-pressed]").first().click();await expect(page.getByText("Evidências vinculadas.")).toBeVisible();
 await page.getByRole("button",{name:"Ranking",exact:true}).click();await expect(page.getByText("528 registros")).toBeVisible();
});
