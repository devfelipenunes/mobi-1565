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
  await page.goto("/");
  await page.getByText("Amostra de mobilidade real (consulta à fonte)").click();
  await page.getByLabel("Modal").selectOption("bicycle");
  await page.getByRole("button",{name:"Consultar amostra real"}).click();
  await expect(page.getByRole("status")).toContainText("1 posições");
  await expect(page.getByTestId("mobility-map").last()).toHaveAttribute("data-map-state","ready",{timeout:15000});
  await expect(page.getByTestId("mobility-map").last()).not.toHaveAttribute("data-rendered-points","0");
  await expect(page.locator(".maplibregl-canvas").last()).toBeVisible();
});

test("historical candidate and local human review",async({page,request})=>{const r=await request.get("/api/operations/events");expect(r.status()).toBe(200);const x=await r.json();expect(x.total).toBe(120);expect(x.items).toHaveLength(20);const detail=await request.get("/api/operations/events?id="+x.items[0].id);expect((await detail.json()).investigation.public_notice_allowed).toBe(false);await page.goto("/");await page.getByRole("button",{name:"Central de eventos",exact:true}).click();await page.getByRole("button",{name:"Investigar",exact:true}).first().click();await page.getByLabel("Justificativa da revisão").fill("Revisão de evidência histórica");await page.getByRole("button",{name:"Marcar como revisado"}).click();await expect(page.getByRole("cell",{name:"Revisão de evidência histórica",exact:true})).toBeVisible();await page.getByRole("button",{name:"Agora",exact:true}).click();await page.getByRole("button",{name:"Central de eventos",exact:true}).click();await expect(page.getByRole("cell",{name:"Revisão de evidência histórica",exact:true})).toBeVisible();});
