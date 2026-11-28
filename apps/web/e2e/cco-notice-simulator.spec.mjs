import {test,expect} from "@playwright/test";
test("passenger and WhatsApp simulators show approved active notices only",async({page})=>{
 await page.goto("/gestao");await page.evaluate(()=>{const b={snapshot:"a".repeat(64),decision:"accepted",note:"test",notice:"Ativo aprovado",decidedAt:"2026-11-28T14:00:00Z"};localStorage.setItem("rio-integra:cco:simulation:v1",JSON.stringify([{...b,candidateId:"b".repeat(24)},{...b,candidateId:"c".repeat(24),decision:"rejected",notice:""},{...b,candidateId:"d".repeat(24),notice:"Encerrado",confirmedAt:"2026-11-28T14:01:00Z",closedAt:"2026-11-28T14:02:00Z"}]));});
 for(const path of ["/passageiro","/whatsapp"]){await page.goto(path);await expect(page.getByText("Ativo aprovado",{exact:true})).toBeVisible();await expect(page.getByText("Encerrado",{exact:true})).toHaveCount(0);await expect(page.getByText(/não é canal oficial/)).toBeVisible();await expect(page.getByTestId("cco-shell")).toBeVisible();await expect(page).toHaveURL(/tab=notices/);}
});
