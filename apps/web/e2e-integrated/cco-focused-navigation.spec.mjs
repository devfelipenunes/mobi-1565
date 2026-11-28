import {test,expect} from "@playwright/test";
test("five primary areas, contextual tools, and historical investigation review",async({page,request})=>{
 await page.goto("/");
 await expect(page.getByText("Histórico · não ao vivo",{exact:true})).toHaveCount(0);
 await expect(page.getByRole("radiogroup",{name:"Modo da fila"}).getByRole("radio",{name:"Episódios agrupados"})).toHaveAttribute("aria-checked","true");
 const main=page.getByRole("navigation",{name:"Seções do CCO"});
 await expect(main.getByRole("button")).toHaveText(["Operação","Investigações","Linhas","Operadoras","Qualidade"]);
 const tools=page.getByRole("navigation",{name:/^Seções de /});
 await expect(tools.getByRole("button")).toHaveText(["Investigação","Visão geral","Rede","Replay","Rede em números"]);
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
 const dl=page.waitForEvent("download");await page.getByRole("button",{name:"Exportar decisão JSON"}).click();const stream=await (await dl).createReadStream();const chunks=[];for await(const chunk of stream)chunks.push(chunk);const d=JSON.parse(Buffer.concat(chunks).toString());expect(d.episode_id).toBe("2ff8d9e21d68f93d0f3d9898");expect(d.evidence_page.observations).toHaveLength(25);expect(d.public_notice_allowed).toBe(false);expect(d.snapshot_sha256).toMatch(/^[a-f0-9]{64}$/);expect(d.evidence_page.observations.every(x=>/^[a-f0-9]{24}$/.test(x.id)&&/^[a-f0-9]{64}$/.test(x.source_sha256))).toBe(true);expect(d.rationale).toBe("Conferir programação vigente e cobertura.");expect(d.evidence_page.total).toBe(50);
 await main.getByRole("button",{name:"Linhas"}).click();await expect(tools.getByRole("button")).toHaveText(["Linhas","Planejamento","Histórico"]);
 let experimentalRequests=0;page.on("request",r=>{if(/\/api\/cco\/(contrato|financeiro)(\?|$)/.test(r.url()))experimentalRequests++;});await main.getByRole("button",{name:"Operadoras"}).click();await expect(page.getByText("Referências contratuais e financeiras experimentais")).toBeVisible();await expect(tools.getByRole("button")).toHaveCount(0);
 expect(experimentalRequests).toBe(0);
 await page.getByText("Referências contratuais e financeiras experimentais",{exact:true}).click();
 await expect.poll(()=>experimentalRequests).toBeGreaterThanOrEqual(2);
 await main.getByRole("button",{name:"Qualidade"}).click();await expect(tools.getByRole("button")).toHaveText(["Qualidade","Relatórios"]);
 const short=await (await request.get("/api/cco/drilldown?view=short-case&id=a9c49f72b59f43be17b4b0f9&offset=0")).json();expect(short.total).toBe(52);expect(short.related_long_total).toBe(0);
 const abstain=await (await request.get("/api/cco/catalog?view=members&episode=25ee17c0949a779d5fcdf600")).json();expect(abstain.total).toBe(58);expect(abstain.items.every(x=>x.support==="nominal_only_no_history")).toBe(true);
});

test("historical player labels real time, retains map and seeks validated frames",async({page})=>{
 await page.goto("/");await page.getByRole("button",{name:/^Camadas/}).click();await page.getByRole("switch",{name:"Ônibus",exact:true}).click();
 const player=page.getByRole("group",{name:"Reprodução GPS histórica"});await expect(player.getByText("21/11 · 10:01 BRT")).toBeVisible();
 await expect(player.getByRole("status")).toContainText("Quadro carregado.");await expect(page.getByTestId("mobility-map")).toHaveAttribute("data-map-state","ready");
 await player.getByRole("button",{name:"Próximo quadro"}).click();await expect(player.getByText("21/11 · 10:06 BRT")).toBeVisible();await expect(player.getByRole("status")).toContainText("posições exibidas às 10:06");
 await player.getByRole("button",{name:"Quadro anterior"}).click();await expect(player.getByRole("status")).toContainText("posições exibidas às 10:01");
 await player.getByRole("button",{name:"Reproduzir"}).click();await expect(player.getByText("21/11 · 10:06 BRT")).toBeVisible({timeout:10000});await player.getByRole("button",{name:"Pausar"}).click();
 await page.setViewportSize({width:390,height:844});expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});

test("minute GPS resolution and backward-compatible fallback",async({page,request})=>{
 const res=await request.get("/api/cco/minute-positions?frame=89&line=301");expect(res.ok()).toBe(true);const data=await res.json();expect(data.frame_count).toBe(90);expect(data.frame).toBe(89);expect(data.available_at).toContain("14:30:00");expect((await request.get("/api/cco/minute-positions?frame=90")).status()).toBe(400);
 await page.goto("/");await page.getByRole("button",{name:/^Camadas/}).click();await page.getByRole("switch",{name:"Ônibus",exact:true}).click();const player=page.getByRole("group",{name:"Reprodução GPS histórica"});await expect(player.getByRole("status")).toContainText("Quadro carregado.");
 await player.getByLabel("Resolução GPS",{exact:true}).selectOption("1");await expect(player.getByText("1/90 · histórico")).toBeVisible();await expect(player.getByRole("status")).toContainText("Quadro carregado.");await player.getByRole("button",{name:"Próximo quadro"}).click();await expect(player.getByRole("status")).toContainText("posições exibidas às 10:02");
 await player.getByLabel("Quadro GPS da operação").fill("89");await expect(player.getByRole("status")).toContainText("posições exibidas às 11:30");await player.getByLabel("Resolução GPS",{exact:true}).selectOption("5");await expect(player.getByRole("status")).toContainText("posições exibidas às 11:26");
 await page.reload();await page.route("**/api/cco/minute-positions?*",route=>route.fulfill({status:503,contentType:"application/json",body:'{"state":"unavailable"}'}));await page.getByRole("button",{name:/^Camadas/}).click();await page.getByRole("switch",{name:"Ônibus",exact:true}).click();await expect(player.getByRole("status")).toContainText("Quadro carregado.");await player.getByLabel("Resolução GPS",{exact:true}).selectOption("1");await expect(player.getByRole("status")).toContainText("Quadro indisponível.");await player.getByRole("button",{name:"Usar 5 minutos"}).click();await expect(player.getByText("1/18 · histórico")).toBeVisible();await expect(player.getByRole("status")).toContainText("Quadro carregado.");
});

// Real historical routes only; no model calls, external polling, or network interception.
test("readiness, exact cases and chat fallback on the real application",async({page,request})=>{
 const ready=await request.get("/api/backend-ready");expect(ready.status()).toBe(200);const r=await ready.json();
 expect(r.status).toBe("ready");expect(r.checks.minute_positions).toBe("ready");expect(r.upstream_checked).toBe(false);expect(r.pilot_verified).toBe(false);
 const ids=["2ff8d9e21d68f93d0f3d9898","25ee17c0949a779d5fcdf600"];
 for(const id of ids){
  const pages=[];for(let offset=0;offset<100;offset+=25){const res=await request.get("/api/cco/catalog?"+new URLSearchParams({view:"members",episode:id,offset:String(offset)}));expect(res.ok()).toBe(true);const d=await res.json();expect(d.episode_id).toBe(id);pages.push(d);if(!d.has_more)break;}
  const first=pages[0];const members=pages.flatMap(x=>x.items);expect(members.length).toBe(id===ids[0]?50:58);expect(new Set(members.map(x=>x.id)).size).toBe(first.total);expect(pages.every(x=>x.snapshot_sha256===first.snapshot_sha256)).toBe(true);if(id===ids[1])expect(members.every(x=>x.support==="nominal_only_no_history")).toBe(true);
 }
 const positive=await request.get("/api/cco/intelligence?view=episode&id=f4764f3d27eef1f7c4410908");expect(positive.ok()).toBe(true);const association=await positive.json();expect(association.line).toBe("639");expect(association.conclusion).toBe("human_review_required");
 await page.setViewportSize({width:390,height:844});await page.goto("/");
 const nav=page.getByRole("navigation",{name:"Seções do CCO"});await nav.getByRole("button",{name:"Qualidade",exact:true}).click();
 await expect(page.getByText("Capacidades históricas validadas.",{exact:true})).toBeVisible({timeout:15000});await expect(page.getByRole("heading",{name:"Posições históricas · 1 minuto"})).toBeVisible();
 await page.getByRole("button",{name:"Abrir o assistente de IA"}).click();const dialog=page.getByRole("dialog",{name:"Assistente Rio Integra"});
 await dialog.getByLabel("Pergunta").fill("Quais linhas têm mais intervalos longos?");const response=page.waitForResponse(x=>x.url().endsWith("/api/cco/chat")&&x.request().method()==="POST");await dialog.getByRole("button",{name:"Enviar",exact:true}).click();
 const res=await response;expect(res.ok()).toBe(true);const chat=await res.json();expect(chat.mode).toBe("local");expect(chat.tools_used.some(x=>x.name==="list_rankings")).toBe(true);expect(chat.api_calls.some(x=>x.status===200)).toBe(true);await expect(dialog.getByText("Regras locais · histórico",{exact:true})).toBeVisible();await expect(dialog.getByText(/Consultas e evidências/)).toBeVisible();
 await dialog.getByRole("button",{name:"Fechar",exact:true}).click();expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});

test("on-demand recent GPS is opt-in, isolated, and fails without historical substitution",async({page,request})=>{
 expect((await request.get("/api/operations/recent-positions?line=301")).status()).toBe(400);
 let reads=0;
 await page.route("**/api/operations/recent-positions",async route=>{reads++;const now=new Date().toISOString();await route.fulfill({json:{kind:"gtfs_recent_display",source:"gtfs.bus",coverage_verified:false,line_filter_supported:false,checked_at:now,received_at:now,max_age_seconds:180,state:"recent",total:1,points:[{id:"recent-0",latitude:-22.9,longitude:-43.2,observed_at:now}]}});});
 await page.goto("/");const open=page.getByRole("button",{name:"Posições recentes",exact:true});await expect(open).toBeVisible();expect(reads).toBe(0);await open.click();
 await expect(page.getByRole("heading",{name:"Posições recentes · ônibus"})).toBeVisible();await expect(page.getByText(/1 posição exibida/)).toBeVisible();await expect(page.getByText(/Sem filtro de linha, sentido ou data/)).toBeVisible();
 const back=page.getByRole("button",{name:"Voltar ao mapa histórico"});await back.click();await expect(open).toBeVisible();
 await page.unroute("**/api/operations/recent-positions");await page.route("**/api/operations/recent-positions",route=>route.fulfill({status:503,json:{state:"unavailable"}}));await open.click();await expect(page.getByText("Fonte recente indisponível.",{exact:true})).toBeVisible();await expect(page.getByText(/posição exibida/)).toHaveCount(0);await back.click();await expect(open).toBeVisible();
});


test("network evidence tab is bounded and responsive",async({page,request})=>{const res=await request.get("/api/cco/rede");expect(res.ok()).toBe(true);const d=await res.json();expect(d.kind).toBe("network_in_numbers");expect(d.days).toHaveLength(3);expect(d.capabilities).toHaveLength(8);expect(d.days.reduce((s,x)=>s+x.intervals,0)).toBe(123111);await page.setViewportSize({width:390,height:844});await page.goto("/?tab=numbers");await expect(page.getByRole("heading",{name:"Rede em números",exact:true})).toBeVisible();await expect(page.getByTestId("rede-panel").getByText("123.111",{exact:true})).toBeVisible();expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);});
