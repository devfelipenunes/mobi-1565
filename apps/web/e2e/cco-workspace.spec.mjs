import {test,expect} from "@playwright/test";
const c={id:"a".repeat(24),date:"2026-11-21",line:"483",direction_id:"1",stop_id:"stop",start_utc:"2026-11-21T13:00:00Z",end_utc:"2026-11-21T13:20:00Z",interval_s:1200,nominal_s:300,ratio:4,prior_median_s:400,prior_intervals:4,dual_reference:true,source_sha256:"c".repeat(64),state:"retrospective_candidate"};
const response={schema_version:2,kind:"historical_investigation_catalog",historical_only:true,collection:"items",total:1,offset:0,limit:25,has_more:false,items:[c],snapshot_sha256:"b".repeat(64),source_run:"https://github.com/devfelipenunes/mobi-1565/actions/runs/46163264208"};
test("historical workspace, review reload, simulated lifecycle and export",async({page})=>{
 await page.route("**/api/operations/investigations?*",route=>route.fulfill({json:response}));
 await page.goto("/gestao");await page.getByRole("radio",{name:"Observações individuais",exact:true}).click();await expect(page.getByRole("heading",{name:"Central de investigação"})).toBeVisible();
 await page.getByRole("button",{name:/Linha 483/}).click();await expect(page.getByText(/Triagem determinística/)).toBeVisible();
 await page.getByLabel("Justificativa da revisão").fill("Revisar evidência");await page.getByLabel("Texto opcional do aviso simulado").fill("Aviso de teste");
 await page.getByRole("button",{name:"Aprovar revisão"}).click();await expect(page.getByText("Decidido · simulação local")).toBeVisible();
 await page.reload();await page.getByRole("radio",{name:"Observações individuais",exact:true}).click();await page.getByRole("button",{name:/Linha 483/}).click();await expect(page.getByText("Decidido · simulação local")).toBeVisible();
 await page.getByRole("button",{name:"Simular confirmação"}).click();await page.getByRole("button",{name:"Encerrar simulação"}).click();
 await page.getByRole("button",{name:"Investigações",exact:true}).click();await page.getByRole("button",{name:"Avisos",exact:true}).click();await expect(page.getByText("Aviso de teste")).toBeVisible();await expect(page.getByText(/Encerrado ·/)).toBeVisible();
 const dl=page.waitForEvent("download");await page.getByRole("button",{name:/Exportar decisões/}).click();expect((await dl).suggestedFilename()).toBe("decisoes-simuladas.csv");
});
test("reject produces no simulated notice and API failure is explicit",async({page})=>{
 await page.route("**/api/operations/investigations?*",route=>route.fulfill({json:response}));
 await page.goto("/gestao");await page.getByRole("radio",{name:"Observações individuais",exact:true}).click();await page.getByRole("button",{name:/Linha 483/}).click();await page.getByLabel("Justificativa da revisão").fill("Insuficiente");await page.getByLabel("Texto opcional do aviso simulado").fill("Não publicar");await page.getByRole("button",{name:"Rejeitar",exact:true}).click();
 await page.getByRole("button",{name:"Investigações",exact:true}).click();await page.getByRole("button",{name:"Avisos",exact:true}).click();await expect(page.getByText("Não publicar",{exact:true})).toHaveCount(0);
 await expect(page).toHaveURL(/\?tab=notices$/);await page.reload();await expect(page.getByRole("button",{name:"Avisos",exact:true})).toHaveAttribute("aria-current","page");await expect(page.getByText("Não publicar",{exact:true})).toHaveCount(0);
 await page.unroute("**/api/operations/investigations?*");await page.route("**/api/operations/investigations?*",r=>r.fulfill({status:503,json:{state:"unavailable"}}));await page.getByRole("navigation",{name:"Seções do CCO"}).getByRole("button",{name:"Operação",exact:true}).click();await expect(page).toHaveURL(/\?tab=operation$/);await page.reload();await expect(page.getByTestId("cco-operation-grid").getByText("Capacidade indisponível ou não configurada. Nenhum resultado presumido.",{exact:true})).toBeVisible();
});
test("small viewport and keyboard navigation",async({page})=>{
 await page.setViewportSize({width:390,height:844});await page.route("**/api/operations/investigations?*",route=>route.fulfill({json:response}));await page.goto("/gestao");await page.getByRole("radio",{name:"Observações individuais",exact:true}).click();await page.getByRole("button",{name:/Linha 483/}).focus();await page.keyboard.press("Enter");await expect(page.getByRole("heading",{name:"Linha 483 · sentido 1"})).toBeVisible();
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBe(true);
});

test("one management shell for legacy routes",async({page})=>{
 for(const [path,tab] of [["/","Operação"],["/gestao","Operação"],["/historico","Visão geral"],["/passageiro","Avisos"],["/whatsapp","Avisos"]]){
  await page.goto(path);await expect(page.getByTestId("cco-shell")).toHaveCount(1);await expect(page.getByRole("navigation",{name:"Seções do CCO"})).toBeVisible();await expect(page.getByRole("button",{name:tab,exact:true})).toHaveAttribute("aria-current","page");await expect(page.getByRole("navigation",{name:"Seções do CCO"}).getByRole("button",{name:tab==="Visão geral"?"Operação":tab==="Avisos"?"Investigações":tab,exact:true})).toHaveAttribute("aria-current","page");await expect(page.locator(".app-shell")).toHaveCount(0);
 }
});

test("quality readiness displays degraded historical capabilities without live claims",async({page})=>{
 const checks=Object.fromEntries(["investigation","geometry","replay","network_display","positions","operational_detail","drilldown"].map(k=>[k,k==="replay"?"unavailable":"ready"]));
 await page.route("**/api/backend-ready",route=>route.fulfill({status:503,json:{status:"degraded",scope:"historical_demo",checks,upstream_checked:false,pilot_verified:false,pilot_configured:false,live_sample_enabled:false}}));
 await page.goto("/");
 await page.getByRole("navigation",{name:"Seções do CCO"}).getByRole("button",{name:"Qualidade",exact:true}).click();
 await expect(page.getByRole("heading",{name:"Disponibilidade do backend · histórico"})).toBeVisible();
 await expect(page.getByText("Capacidades históricas parcialmente indisponíveis.")).toBeVisible();
 await expect(page.getByText("Piloto: não configurado.",{exact:false})).toBeVisible();
});

test("URL tab survives reload and browser history",async({page})=>{
 await page.goto("/?tab=planning");
 await expect(page.getByRole("button",{name:"Planejamento",exact:true})).toHaveAttribute("aria-current","page");
 await page.getByRole("navigation",{name:"Seções do CCO"}).getByRole("button",{name:"Operação",exact:true}).click();
 await page.getByRole("button",{name:"Replay",exact:true}).click();
 await expect(page).toHaveURL(/\?tab=replay$/);
 await page.reload();
 await expect(page.getByRole("button",{name:"Replay",exact:true})).toHaveAttribute("aria-current","page");
 await page.goBack();
 await expect(page).toHaveURL(/\?tab=operation$/);
 await expect(page.getByRole("navigation",{name:"Seções de Operação"}).getByRole("button",{name:"Investigação",exact:true})).toHaveAttribute("aria-current","page");
 await page.goForward();
 await expect(page.getByRole("button",{name:"Replay",exact:true})).toHaveAttribute("aria-current","page");
});
