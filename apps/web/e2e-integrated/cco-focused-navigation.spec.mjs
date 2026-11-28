import {test,expect} from "@playwright/test";
test("five primary areas, contextual tools, and historical investigation review",async({page,request})=>{
 await page.goto("/");
 await expect(page.getByText("Histórico · não ao vivo",{exact:true})).toBeVisible();
 await expect(page.getByRole("group",{name:"Tipo de evidência"}).getByRole("button",{name:"Episódios agrupados"})).toHaveAttribute("aria-pressed","true");
 const main=page.getByRole("navigation",{name:"Seções do CCO"});
 await expect(main.getByRole("button")).toHaveText(["Operação","Investigações","Linhas","Operadoras","Qualidade"]);
 const tools=page.getByRole("navigation",{name:"Ferramentas e evidências"});
 await expect(tools.getByRole("button")).toHaveText(["Visão geral","Rede","Replay"]);
 await main.getByRole("button",{name:"Investigações"}).click();
 await expect(tools.getByRole("button")).toHaveText(["Episódios","Ranking","Indicadores","Avisos"]);
 await page.getByLabel("Data",{exact:true}).selectOption("2026-11-21");
 await page.getByLabel("Linha",{exact:true}).fill("301");
 await page.getByLabel("Sentido GTFS",{exact:true}).selectOption("0");
 const ep=page.getByRole("button",{name:/50 observações/});await expect(ep).toBeVisible();await ep.click();
 await expect(page.getByRole("heading",{name:"Hipóteses e próximos passos"})).toBeVisible();
 await expect(page.getByText(/Responsável sugerido:/).first()).toBeVisible();
 await page.getByRole("button",{name:"Analisar episódio"}).click();
 await expect(page.getByText("Análise pelas regras",{exact:true})).toBeVisible();
 await page.getByLabel("Justificativa",{exact:true}).fill("Conferir programação vigente e cobertura.");
 await page.getByRole("button",{name:"Registrar revisão local"}).click();
 await expect(page.getByText(/Revisão registrada nesta tela/)).toBeVisible();
 const dl=page.waitForEvent("download");await page.getByRole("button",{name:"Exportar decisão JSON"}).click();const stream=await (await dl).createReadStream();const chunks=[];for await(const chunk of stream)chunks.push(chunk);const d=JSON.parse(Buffer.concat(chunks).toString());expect(d.episode_id).toBe("2ff8d9e21d68f93d0f3d9898");expect(d.evidence_page.observations).toHaveLength(25);expect(d.public_notice_allowed).toBe(false);
 await main.getByRole("button",{name:"Linhas"}).click();await expect(tools.getByRole("button")).toHaveText(["Planejamento","Histórico"]);
 let experimentalRequests=0;page.on("request",r=>{if(/\/api\/cco\/(contrato|financeiro)(\?|$)/.test(r.url()))experimentalRequests++;});await main.getByRole("button",{name:"Operadoras"}).click();await expect(page.getByText("Referências contratuais e financeiras experimentais")).toBeVisible();await expect(tools.getByRole("button")).toHaveCount(0);
 expect(experimentalRequests).toBe(0);
 await page.getByText("Referências contratuais e financeiras experimentais",{exact:true}).click();
 await expect.poll(()=>experimentalRequests).toBeGreaterThanOrEqual(2);
 await main.getByRole("button",{name:"Qualidade"}).click();await expect(tools.getByRole("button")).toHaveText(["Relatórios"]);
 const short=await (await request.get("/api/cco/drilldown?view=short-case&id=a9c49f72b59f43be17b4b0f9&offset=0")).json();expect(short.total).toBe(52);expect(short.related_long_total).toBe(0);
 const abstain=await (await request.get("/api/cco/catalog?view=members&episode=25ee17c0949a779d5fcdf600")).json();expect(abstain.total).toBe(58);expect(abstain.items.every(x=>x.support==="nominal_only_no_history")).toBe(true);
});

test("historical player labels real time, retains map and seeks validated frames",async({page})=>{
 await page.goto("/");await page.getByLabel("GPS histórico",{exact:true}).check();
 const player=page.getByRole("group",{name:"Reprodução GPS histórica"});await expect(player.getByText("21/11 · 10:01 BRT")).toBeVisible();
 await expect(player.getByRole("status")).toContainText("Quadro carregado.");await expect(page.getByTestId("mobility-map")).toHaveAttribute("data-map-state","ready");
 await player.getByRole("button",{name:"Próximo quadro"}).click();await expect(player.getByText("21/11 · 10:06 BRT")).toBeVisible();await expect(player.getByRole("status")).toContainText("posições exibidas às 10:06");
 await player.getByRole("button",{name:"Quadro anterior"}).click();await expect(player.getByRole("status")).toContainText("posições exibidas às 10:01");
 await player.getByRole("button",{name:"Reproduzir"}).click();await expect(player.getByText("21/11 · 10:06 BRT")).toBeVisible({timeout:10000});await player.getByRole("button",{name:"Pausar"}).click();
 await page.setViewportSize({width:390,height:844});expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});

test("minute GPS resolution and backward-compatible fallback",async({page,request})=>{
 const res=await request.get("/api/cco/minute-positions?frame=89&line=301");expect(res.ok()).toBe(true);const data=await res.json();expect(data.frame_count).toBe(90);expect(data.frame).toBe(89);expect(data.available_at).toContain("14:30:00");expect((await request.get("/api/cco/minute-positions?frame=90")).status()).toBe(400);
 await page.goto("/");await page.getByLabel("GPS histórico",{exact:true}).check();const player=page.getByRole("group",{name:"Reprodução GPS histórica"});await expect(player.getByRole("status")).toContainText("Quadro carregado.");
 await player.getByLabel("Resolução GPS",{exact:true}).selectOption("1");await expect(player.getByText("1/90 · histórico")).toBeVisible();await expect(player.getByRole("status")).toContainText("Quadro carregado.");await player.getByRole("button",{name:"Próximo quadro"}).click();await expect(player.getByRole("status")).toContainText("posições exibidas às 10:02");
 await player.getByLabel("Quadro GPS da operação").fill("89");await expect(player.getByRole("status")).toContainText("posições exibidas às 11:30");await player.getByLabel("Resolução GPS",{exact:true}).selectOption("5");await expect(player.getByRole("status")).toContainText("posições exibidas às 11:26");
 await page.reload();await page.route("**/api/cco/minute-positions?*",route=>route.fulfill({status:503,contentType:"application/json",body:'{"state":"unavailable"}'}));await page.getByLabel("GPS histórico",{exact:true}).check();await expect(player.getByRole("status")).toContainText("Quadro carregado.");await player.getByLabel("Resolução GPS",{exact:true}).selectOption("1");await expect(player.getByRole("status")).toContainText("Quadro indisponível.");await player.getByRole("button",{name:"Usar 5 minutos"}).click();await expect(player.getByText("1/18 · histórico")).toBeVisible();await expect(player.getByRole("status")).toContainText("Quadro carregado.");
});


test("recent pilot is isolated from historical GPS, unavailable safely, and opt-in",async({page,request})=>{
 expect((await request.get("/api/operations/recent-positions?direction=2")).status()).toBe(400);
 let reads=0;
 await page.route("**/api/operations/recent-positions?*",async route=>{
  reads++;
  const now=new Date().toISOString();
  await route.fulfill({json:{kind:"gtfs_recent_positions",source:"gtfs.bus",coverage_verified:false,identity_crosswalk_verified:false,line:"",direction:"",checked_at:now,received_at:now,max_age_seconds:180,state:"recent",total:1,recent_total:1,matched_total:1,points:[{id:"recent-0",latitude:-22.9,longitude:-43.2,observed_at:now,line:"301",direction:"0"}]}});
 });
 await page.goto("/");await expect(page.getByRole("heading",{name:"Mapa de evidências históricas"})).toBeVisible();expect(reads).toBe(0);
 await page.getByRole("button",{name:"Posições recentes (piloto)",exact:true}).click();
 await expect(page.getByRole("heading",{name:"Posições recentes · piloto GTFS"})).toBeVisible();
 await expect(page.getByText(/1 posições exibidas/)).toBeVisible();
 await expect(page.getByLabel("GPS histórico",{exact:true})).toHaveCount(0);
 await expect(page.getByText(/Cobertura da frota não verificada/)).toBeVisible();
 await page.getByRole("button",{name:"Voltar ao mapa histórico"}).click();
 await expect(page.getByRole("heading",{name:"Mapa de evidências históricas"})).toBeVisible();
 await page.unroute("**/api/operations/recent-positions?*");
 await page.route("**/api/operations/recent-positions?*",route=>route.fulfill({status:503,json:{state:"unavailable"}}));
 await page.getByRole("button",{name:"Posições recentes (piloto)",exact:true}).click();
 await expect(page.getByText("Piloto indisponível ou não configurado.",{exact:true})).toBeVisible();
 await expect(page.getByLabel("GPS histórico",{exact:true})).toHaveCount(0);
 await page.getByRole("button",{name:"Voltar ao mapa histórico"}).click();
 await expect(page.getByLabel("GPS histórico",{exact:true})).toBeVisible();
});
