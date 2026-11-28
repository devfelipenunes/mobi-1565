<div align="center">

# Rio Integra

**Inteligência operacional para a mobilidade urbana do Rio de Janeiro**

Transformamos dados públicos de transporte em evidências para decisões mais rápidas, transparentes e fundamentadas.

[**Acessar plataforma**](https://mobi-1565-six.vercel.app/) · [Desafio oficial](https://github.com/jucmaluco/builders-day-rio/tree/main/mobilidade) · [Documentação técnica](docs/architecture/v1-closure.md)

**Builders Day Rio 2026 · Trilha Prefeitura do Rio · Time Rio Integra**

![Next.js](https://img.shields.io/badge/Next.js-frontend-black) ![Python](https://img.shields.io/badge/Python-analytics-3776AB) ![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688) ![TypeScript](https://img.shields.io/badge/TypeScript-3178C6) ![MapLibre](https://img.shields.io/badge/MapLibre-cartografia-396CB2)

</div>

## O problema

Saber onde cada ônibus está não basta para saber se o transporte está funcionando como planejado.

No Rio de Janeiro, a gestão da mobilidade precisa interpretar grandes volumes de GPS, itinerários e frequências programadas, lidar com inconsistências e identificar quais situações merecem investigação.

O **Rio Integra** foi concebido para analistas de mobilidade e equipes de controle operacional, especialmente da Secretaria Municipal de Transportes (SMTR). A investigação exige cruzar fontes e interpretar evidências.

**Como resolve hoje e quanto custa.** Atrasos, viagens que não saíram e desvios só são apurados horas depois ou no dia seguinte ([desafio oficial](https://github.com/jucmaluco/builders-day-rio/tree/main/mobilidade)); até lá, o passageiro segue vendo o horário de tabela. Só nas três janelas de 90 minutos que analisamos surgem **4.274 intervalos candidatos** em **123.111** medidos: inviável de revisar à mão, então a maior parte não é olhada. O custo aparece em duas pontas: minutos de espera a mais para quem está no ponto e subsídio pago por quilômetro sem evidência organizada para conversar com o consórcio. Ainda não medimos o tempo gasto pelos analistas da SMTR; isso entra no piloto.

## A solução

O Rio Integra é um centro de inteligência operacional que conecta planejamento, observações e contexto histórico em uma única experiência de gestão.

**Identificar → Contextualizar → Priorizar → Investigar → Decidir**

| Capacidade | O que o gestor consegue fazer |
| --- | --- |
| Operação | Investigar episódios candidatos, consultar evidências e identificar intervalos anormais. |
| Linhas e ranking | Comparar regularidade por linha, sentido e período. |
| Inteligência geográfica | Explorar trajetos, paradas, posições e evidências históricas. |
| Operadoras | Consultar referências de desempenho por consórcio. |
| Planejamento | Explorar cenários operacionais ilustrativos. |
| Qualidade e revisão | Verificar cobertura, origem dos dados e registrar decisões humanas. |

O objetivo é reduzir o esforço de investigação, melhorar a priorização das equipes e apoiar decisões que contribuam para um transporte mais regular. Esses benefícios deverão ser mensurados em um piloto operacional.

## Experimente o Rio Integra

**[Abrir a demonstração](https://mobi-1565-six.vercel.app/)**

### Investigue a linha 301

Assuma o papel de um analista de mobilidade e investigue um episódio histórico do dia **21/11/2026**.

1. Abra **Operação** e selecione a data **21/11/2026**, linha **301** e sentido GTFS **0**.
2. Escolha o episódio com **50 observações** e razão máxima de aproximadamente **2,78×**.
3. Examine as evidências vinculadas, o mapa e as hipóteses de investigação.
4. Clique em **Analisar episódio** para consultar a análise disponível.
5. Registre uma decisão com justificativa e exporte as evidências da página.

| Evidência consultada | Resultado |
| --- | ---: |
| Observações agrupadas no episódio | 50 |
| Intervalo estimado de uma observação | 41 min 38 s |
| Intervalo nominal da mesma observação | 15 min |
| Mediana histórica anterior | 20 min 02 s |

**Resultado esperado:** compreender por que o episódio merece investigação e decidir o próximo passo com base em evidências, sem confundir um candidato com uma infração confirmada.

[Consultar evidências na API](https://mobi-1565-six.vercel.app/api/cco/catalog?view=members&episode=2ff8d9e21d68f93d0f3d9898&offset=0)

## Dados e resultados

O núcleo de investigação utiliza dados históricos de 7, 14 e 21 de novembro de 2026, das 10h às 11h30 (horário de Brasília).

| Indicador | Resultado |
| --- | ---: |
| Registros de GPS do acervo histórico | 3.581.120 |
| Chegadas de referência calculadas pela organização | 222.870 |
| Traçados indexados | 961 |
| Intervalos analisados | 123.111 |
| Intervalos com referência nominal | 102.387 |
| Observações candidatas à investigação | 4.274 |
| Episódios nominais agrupados | 891 |
| Episódios de dupla referência | 283 |

Os conjuntos de episódios se sobrepõem e não representam incidentes confirmados. As chegadas de referência são estimadas a partir de GPS.

[Experimento e cobertura](https://github.com/devfelipenunes/mobi-1565/actions/runs/46161993916) · [Catálogo de evidências](https://github.com/devfelipenunes/mobi-1565/actions/runs/46163264208)

## Arquitetura

```mermaid
flowchart LR
    A[GPS e GTFS] --> B[Motor analítico Python]
    B --> C[Catálogo de evidências]
    C --> D[FastAPI]
    D --> E[Next.js BFF]
    E --> F[Centro de operações]
    D --> G[Assistência à investigação]
    G --> F
    F --> H[Revisão humana]
```

O motor analítico estima passagens, calcula intervalos entre veículos distintos, cruza referências históricas e nominais e agrupa candidatos. A API disponibiliza consultas paginadas, contratos validados e proveniência dos snapshots.

### Inteligência artificial e decisão humana

A triagem por regras apresenta hipóteses verificáveis, ações sugeridas e limitações dos dados. A análise generativa opcional utiliza o contexto do episódio via Vercel AI Gateway, quando configurada e autorizada; na ausência de acesso, o sistema retorna a análise por regras.

O recurso generativo atual é um resumo assistido, não um agente autônomo comprovado. A decisão permanece humana: o operador pode registrar sua justificativa e exportar a revisão demonstrativa. Ferramentas de IA também auxiliaram o desenvolvimento, a pesquisa, os testes e a documentação.

### Stack

| Camada | Tecnologias |
| --- | --- |
| Frontend | Next.js, React, TypeScript, MapLibre GL |
| Backend | Python, FastAPI, Pydantic |
| Dados | GPS, GTFS, snapshots versionados |
| Infraestrutura | Vercel Services, BFF, GitHub Actions |

[Frontend](apps/web/) · [Backend](apps/api/) · [Pesquisa](research/) · [Documentação](docs/) · [Integração contínua](https://github.com/devfelipenunes/mobi-1565/actions)

## O que veio pronto

Tudo abaixo existia antes de 28/11 e foi usado como está. O código do Rio Integra (motor analítico, API, interface, preditor e protótipo) foi escrito no dia, a partir do primeiro commit às 10h59.

| Tipo | O que usamos |
| --- | --- |
| Frontend | Next.js 16, React 19, TypeScript 5, MapLibre GL 6 |
| Backend | Python, FastAPI, Pydantic, Starlette, gtfs-realtime-bindings, protobuf, OpenTelemetry API |
| Dados e pesquisa | DuckDB, SciPy, openpyxl, pytz (`requirements-research.txt`, `apps/api/requirements-storage.txt`) |
| Testes | Node test runner, Playwright, httpx |
| Infraestrutura | Vercel (Services e AI Gateway), GitHub Actions |
| Cartografia | OpenStreetMap (atribuição no mapa) |
| Dados públicos | GPS da SMTR via [API de geolocalização](https://its.mobilidade.rio/v1/geolocalizacao/veiculos) ([docs](https://its.mobilidade.rio/docs)); [GTFS planejado](https://dados.mobilidade.rio/gtfs/schedule); apuração oficial de partidas (Sistema RIO); SABREN/IPP 2022 |
| Material da organização | [Datasets, scripts de referência e documentação do desafio](https://github.com/jucmaluco/builders-day-rio/tree/main/mobilidade): acervos, exemplos, `baseline_previsao.py` e `avaliar_previsao.py` |
| Ferramentas de IA no desenvolvimento | Claude (Claude Code) e outros assistentes de código, em pesquisa, implementação, testes, revisão e documentação |

Nenhum template de projeto foi usado. Não houve scraping: só APIs públicas, dados abertos e o material da organização.

O histórico de desenvolvimento está disponível nos [commits](https://github.com/devfelipenunes/mobi-1565/commits/main/) e [pull requests](https://github.com/devfelipenunes/mobi-1565/pulls?q=is%3Apr). A elegibilidade é determinada pela organização conforme as [regras oficiais](https://github.com/jucmaluco/builders-day-rio/blob/main/README.md).

## Entregas do desafio

| Arquivo | Conteúdo |
| --- | --- |
| [`entregas/previsoes-caso-principal.csv`](entregas/) | 42.480 previsões de chegada, nenhuma em branco |
| [`entregas/previsoes-caso-adicional.csv`](entregas/) | 226 previsões, nenhuma em branco |
| [`entregas/previsao/`](entregas/previsao/) | Código do preditor e da calibração, em Python puro |

Nos 5 exemplos com saída conhecida, medidos com o `avaliar_previsao.py` oficial, o preditor acerta **68,6% dentro de 2 min**; a linha de base oficial faz entre 26% e 47% nesses exemplos. Os parâmetros foram calibrados nesses mesmos exemplos, então a nota oficial tende a ficar um pouco abaixo. Método em [`entregas/README.md`](entregas/README.md).

## Escopo da demonstração

O produto está em evolução. A investigação demonstrada é histórica; não constitui monitoramento contínuo, previsão de chegada validada ou fiscalização oficial. Cenários financeiros e de planejamento são ilustrativos, e decisões e avisos são simulados, sem publicação automática. A revisão é local e exportável.

## Time: Rio Integra

| Integrante | LinkedIn |
| --- | --- |
| Felipe Nunes | [Perfil](https://www.linkedin.com/in/devfelipenunes/) |
| André Wertheimer Pascual | [Perfil](https://www.linkedin.com/in/andre-wertheimer-pascual/) |
| Miguel Klein | [Perfil](https://www.linkedin.com/in/miguel-klein/) |

---

<div align="center">

**Rio Integra · Dados para entender a cidade. Inteligência para transformá-la.**

</div>
