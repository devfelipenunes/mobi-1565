# Rio Integra: protótipo do CCO

Protótipo navegável da ferramenta do CCO para a gestão do contrato de ônibus (Desafio 10, SMTR). É um protótipo e não um sistema oficial da Prefeitura.

- Versão ao vivo (com o chat de IA): https://claude.ai/artifact/RQj3mQaCiEzvFwdKXPSkVc
- PRD: [docs/PRD-RioIntegra-v11.md](../../docs/PRD-RioIntegra-v11.md)

## Como rodar

É um HTML estático que carrega quatro arquivos JSON da mesma pasta. Ele precisa de um servidor HTTP, porque abrir o arquivo direto com `file://` bloqueia o `fetch`.

```bash
cd prototipo/rio-integra
python -m http.server 8000
# abra http://localhost:8000
```

Também roda em qualquer hospedagem estática, como uma pasta pública do Next.js ou a Vercel.

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `index.html` | Página completa: HTML, CSS e JS sem build. Inclui o mapa em canvas, a fila, o caso, as abas Linhas, Operadoras e Avisos, e o chat |
| `dados.json` | Eventos detectados, métricas por linha (EWT, IR, espera por sentido, pontos medidos), operadoras e posições dos ônibus no replay do sábado A, das 10h às 11h10 |
| `mapa.json` | Traçados GTFS por serviço (`lines`, `rserv`, `rdest`) |
| `base.json` | Fundo do mapa a partir do OpenStreetMap: terra, áreas verdes, água e vias |
| `brasil.json` | Malhas do IBGE: estados do Brasil e municípios do estado do Rio |
| `contrato.json` | Indicadores do contrato por operadora no sábado A (10h às 11h10): km cumprido (IA), linhas abaixo de 60% (IFPA), frota em rua contra a mínima planejada (T2), registros fora do traçado (T4) e qualidade do dado (gate). Gerado por `scripts/metricas_contrato.py`, que usa o pipeline `pulso/pipeline` (geo.py, eventos.py) |
| `historico.json` | Recorrência real por linha e operadora, agregada dos 4.274 intervalos longos da API do produto (`/api/operations/investigations` e `/evidence` do deploy da `main`), sábados 07, 14 e 21/11 |
| `its.json` | Telemetria e frota ativa: cobertura do dado por fornecedor, desvio de itinerário por operadora (60 m como hipótese) e frota ativa por operadora. Gerado por `scripts/its_poll.py` (coleta da API ITS ao vivo) e `scripts/its_metricas.py`. Na coleta de 28/11 a API do ITS não entregou posições; o arquivo atual usa 5 minutos do GPS do sábado A, sem fornecedor |
| `favelas.json` | 1.072 favelas (SABREN/IPP, limites 2022, população do Censo 2022) com paradas a até 300 m, ônibus/h no pico de dia útil (GTFS, 7h às 8h) e uma ligação proposta até um ponto forte. Gerado por `scripts/favelas_acesso.py` |

## O que está simulado

- A triagem do agente, ou seja, os passos de "O que o agente encontrou", é simulada a partir dos dados do evento.
- Os avisos ao passageiro e o WhatsApp do gestor são simulações. Nenhuma mensagem é enviada.
- O número de pessoas avisadas é uma estimativa simulada.
- Os indicadores (IR e EWT) são uma prévia aproximada, não a apuração oficial do IQT.

## Aba Planejamento e causa provável

- **Sugestões de replanejamento:** para cada linha com espera a mais acima de 3 min, a página mostra a causa provável, a ação sugerida e o impacto estimado. A ação pode ser remanejar carros de uma linha com folga da mesma operadora, revisar o quadro de horários, ajustar a regularidade ou mexer na infraestrutura. Se houver favela com acesso fraco perto da linha, ela aparece como contexto. A conta é de primeira ordem: espera proporcional ao intervalo, sem demanda e sem valor financeiro.
- **Por que aconteceu:** cada caso lista hipóteses de causa (provável, possível ou descartada) inferidas dos eventos. Exemplos: várias linhas com problema no mesmo trecho, parada prolongada, comboio ou cobertura de GPS. A lista vem com o que fazer. A linguagem segue o catálogo de capacidades v1: não afirma acidente, pane, infração de velocidade nem frota faltante.

## Indicadores do contrato (aba Operadoras)

O card mostra só o que dá para medir com GPS e GTFS abertos. IPP e ICV são os próximos, com o método descrito na tabela. IOV, IVC, IST, IIT, IRR, IPQ, IVE e IQF ficam como "sem dado". A frota planejada é a mínima (duração da viagem dividida pelo intervalo, sem tempo de terminal), por isso a frota em rua costuma passar de 100% e só as linhas abaixo de 80% importam. Abaixo de 90% de cobertura, a medida serve para conversa e não para impugnação.

## Dados reais da API do produto

O selo "3/3 sáb." nas linhas vem da API do deploy da `main`: a linha teve intervalos longos nos três sábados de novembro. A API não expõe posição de ônibus (`/api/vehicles` = not_configured), então o replay do mapa segue no sábado A do desafio.

## Análise da IA e mapa

- Ícone de IA no pop-up do evento, no caso e no detalhe da linha: pede os motivos e a recomendação. Sem IA, a resposta é montada pelas regras.
- Botão ⤢ do mapa: tela cheia (Esc sai). ⌂ enquadra a cidade.

## Chat de IA

O chat usa a capacidade `sample` do Artifact do claude.ai e só responde com IA dentro do link do Artifact. Fora dele, por exemplo em localhost, o chat responde só com os números da página e avisa isso.

Para levar a IA ao app de produção, as funções `contexto()`, `REGRAS` e `TOOLS` (`dados_linha`, `listar_eventos`, `dados_operadora` e `abrir_no_mapa`) servem de especificação. Basta trocar `claude.use("sample")` por uma rota da API que chame o modelo com o mesmo prompt e as mesmas ferramentas.

## Fontes e créditos

- GPS e GTFS: dados abertos da mobilidade do Rio, sábado A.
- Mapa: © colaboradores do OpenStreetMap (ODbL). Malhas do IBGE.
- O visual é inspirado no gov.br Design System. A Raleway substitui a Rawline.
