import {test,expect} from "@playwright/test";
test("operation uses independently validated layers without misrepresenting GPS scope",async({page})=>{
 await page.goto("/");
 await expect(page.getByRole("navigation",{name:"Seções do CCO"}).getByRole("button")).toHaveCount(5);
 await expect(page.getByText("Coordenadas GTFS verificadas.")).toBeVisible();
 await expect(page.getByTestId("mobility-map")).toHaveAttribute("data-network-lines","961");
 await page.getByLabel("GPS histórico",{exact:true}).check();
 await expect(page.getByText(/2.768 posições/)).toBeVisible();
 await expect(page.getByText(/períodos distintos/)).toBeVisible();
 await page.getByLabel("Data",{exact:true}).selectOption("2026-11-07");
 await expect(page.getByLabel("GPS histórico",{exact:true})).toBeDisabled();
 await expect(page.getByText(/GPS disponível apenas em 21\/11/)).toBeVisible();
 await page.getByRole("button",{name:"Planejamento",exact:true}).click();
 await expect(page.getByRole("heading",{name:"Onde investigar primeiro"})).toBeVisible();
 await expect(page.getByText("528 registros")).toBeVisible();
});
