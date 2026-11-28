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

O **Rio Integra** foi desenvolvido para analistas de mobilidade e equipes de controle operacional, especialmente da Secretaria Municipal de Transportes (SMTR). Esses profissionais precisam cruzar registros de GPS, trajetos, frequências programadas e referências históricas para identificar quais situações merecem investigação.

Segundo o [desafio oficial](https://github.com/jucmaluco/builders-day-rio/tree/main/mobilidade), atrasos, viagens não realizadas e desvios são apurados horas depois ou no dia seguinte. Nos três recortes históricos processados pelo projeto, encontramos **4.274 observações candidatas entre 123.111 intervalos analisados**. O volume ilustra a escala do trabalho de triagem; não representa infrações confirmadas.

A oportunidade é reduzir o tempo entre a identificação de um problema e uma decisão fundamentada. O tempo economizado pelos analistas, o custo financeiro e os efeitos sobre a espera dos passageiros ainda não foram medidos; são métricas propostas para um piloto.

## A solução

O Rio Integra é uma central de inteligência operacional que conecta o transporte planejado ao observado e transforma anomalias em casos investigáveis, com evidências e revisão humana.

**Detectar → Contextualizar → Priorizar → Investigar → Decidir**

| Capacidade | O que o gestor consegue fazer |
| --- | --- |
| Operação | Investigar episódios candidatos e intervalos anormais. |
| Linhas e ranking | Comparar regularidade por linha, sentido e período. |
| Inteligência geográfica | Explorar trajetos, paradas, posições e evidências históricas. |
| Operadoras | Consultar referências de desempenho por consórcio. |
| Planejamento | Explorar cenários operacionais ilustrativos. |
| Assistência e revisão | Consultar evidências, avaliar hipóteses e registrar uma decisão local. |

O foco do protótipo é a **detecção de eventos candidatos e o apoio à triagem operacional**, relacionados aos níveis 2 e 3 do desafio. Não reivindicamos o cumprimento das metas de latência ou concordância com operadores da Prefeitura.

## Experimente o Rio Integra — guia para o júri

**[Abrir a plataforma](https://mobi-1565-six.vercel.app/)** · [Disponibilidade do backend](https://mobi-1565-six.vercel.app/api/backend-ready)

Assuma o papel de um analista de mobilidade: descubra quais situações precisam de atenção, investigue um caso e decida como encaminhá-lo.

1. Na **Central de investigação**, explore o mapa e a fila de episódios. Use os filtros de data, linha e sentido para delimitar a investigação.
2. Abra um episódio candidato e consulte os intervalos observados, as referências programadas e históricas, as hipóteses e as evidências associadas.
3. Use o assistente para consultar o contexto. Por exemplo: **“Quais linhas têm mais intervalos longos?”**. Confira as consultas e fontes exibidas e o modo de execução indicado pela interface.
4. Avalie se o caso merece investigação adicional, registre uma decisão com justificativa e exporte a revisão local. O sistema não publica avisos reais nem toma decisões oficiais automaticamente.

### Caso de referência reproduzível

Se preferir começar por um caso conhecido, selecione **21/11/2026 · linha 301 · sentido 0** na fila de episódios. O caso reúne 50 observações e apresenta razão máxima de aproximadamente 2,78 vezes o intervalo nominal.

| Evidência de uma observação | Resultado |
| --- | ---: |
| Intervalo estimado entre veículos | 41 min 38 s |
| Intervalo nominal | 15 min |
| Mediana histórica anterior | 20 min 02 s |

Confira o resultado na tela de evidências ou diretamente no [catálogo da API](https://mobi-1565-six.vercel.app/api/cco/catalog?view=members&episode=2ff8d9e21d68f93d0f3d9898&offset=0). O objetivo é decidir o próximo passo com base nos dados, sem confundir indícios com ocorrências confirmadas.

**Acesso:** a investigação e o assistente em modo local podem ser usados sem login. A análise generativa depende de configuração do modelo e, no fluxo de análise de episódio, de credencial autorizada fornecida por canal privado quando disponível. A interface distingue explicitamente os modos.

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
| Observações de intervalos curtos | 10.954 |
| Agrupamentos de intervalos curtos | 2.105 |
| Registros por linha, sentido e dia | 1.917 |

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

### Agentes de IA e decisão humana

O projeto separa a detecção analítica da investigação assistida:

| Etapa | Responsabilidade |
| --- | --- |
| Motor analítico | Detectar candidatos por regras e cruzar referências de GPS e GTFS. |
| Assistente de investigação | Consultar ferramentas de leitura, reunir evidências e contextualizar hipóteses. |
| Operador humano | Conferir evidências, escolher o encaminhamento e justificar a decisão. |

O chat possui 23 funções de consulta/navegação e uma integração configurável com DeepSeek. No modo generativo, o modelo pode selecionar ferramentas, consultar endpoints em múltiplas etapas e verificar números contra as evidências retornadas. O fluxo de análise de episódio possui uma integração opcional com Vercel AI Gateway, com ferramentas de consulta ao perfil da linha, métricas e cobertura. A interface registra as consultas e fontes; nenhuma ferramenta autoriza ações operacionais reais.

**Estado verificado na demonstração pública:** o assistente respondeu no modo local determinístico, consultando seis páginas da API de rankings com sucesso. A navegação até as evidências da linha 301 também funcionou. A execução generativa no deploy não foi comprovada nessa verificação; por isso, não apresentamos o fallback por regras como um agente generativo em funcionamento.

A revisão humana é demonstrativa, local e exportável. Não há publicação automática de alertas. [Contrato e limites do chat](docs/chat/CONTRATO.md).

Ferramentas de IA, incluindo Claude Code e ChatGPT, também auxiliaram na pesquisa, implementação, testes, revisão e documentação durante o desenvolvimento.

### Stack

| Camada | Tecnologias |
| --- | --- |
| Frontend | Next.js, React, TypeScript, MapLibre GL |
| Backend | Python, FastAPI, Pydantic |
| Dados | GPS, GTFS, snapshots versionados |
| Infraestrutura | Vercel Services, BFF, GitHub Actions |

[Frontend](apps/web/) · [Backend](apps/api/) · [Pesquisa](research/) · [Documentação](docs/) · [Guia de avaliação técnica do backend](docs/architecture/backend-review-guide.md) · [Integração contínua](https://github.com/devfelipenunes/mobi-1565/actions)

## O que veio pronto: fontes e recursos preexistentes

Dados públicos da **SMTR, Prefeitura do Rio de Janeiro** e acervos disponibilizados pela organização do Builders Day.

- [API de geolocalização](https://its.mobilidade.rio/v1/geolocalizacao/veiculos) e [documentação](https://its.mobilidade.rio/docs).
- [GTFS planejado](https://dados.mobilidade.rio/gtfs/schedule).
- [Datasets, scripts de referência e documentação do desafio](https://github.com/jucmaluco/builders-day-rio/tree/main/mobilidade).
- Bibliotecas e frameworks preexistentes: Python, FastAPI, Pydantic, Starlette, Next.js, React, TypeScript e MapLibre; cartografia OpenStreetMap com atribuição; infraestrutura Vercel e GitHub Actions; ferramentas de testes Playwright e Node test runner.
- Ferramentas de IA usadas no desenvolvimento: assistentes de código, incluindo Claude Code e ChatGPT, para pesquisa, implementação, testes, revisão e documentação.
- Os arquivos e scripts de referência da organização não são entregas autorais do time.

## Desenvolvimento durante o evento

O repositório público registra criação em **28/11/2026 às 10h49min27s** e o [primeiro commit da main](https://github.com/devfelipenunes/mobi-1565/commit/33ae503c90a3c4d012371626d5fe0ee84e729ef9) às **10h59min18s**, no horário de Brasília, após o início autorizado às 10h.

O histórico está disponível nos [commits](https://github.com/devfelipenunes/mobi-1565/commits/main/) e [pull requests](https://github.com/devfelipenunes/mobi-1565/pulls?q=is%3Apr). A decisão de elegibilidade cabe à organização conforme as [regras oficiais](https://github.com/jucmaluco/builders-day-rio/blob/main/README.md).

## Entregas complementares de previsão (opcionais)

O foco do produto é a investigação operacional, não a previsão ao passageiro. Os arquivos abaixo são entregas complementares previstas nas regras oficiais, sem dependência do deploy.

| Arquivo | Conteúdo |
| --- | --- |
| [Caso principal](entregas/previsoes-caso-principal.csv) | 42.480 previsões |
| [Caso adicional](entregas/previsoes-caso-adicional.csv) | 226 previsões |
| [Método e código](entregas/README.md) | Preditor e calibração em Python |

O PR #83 relata 68,6% dentro de dois minutos nos cinco exemplos de calibração com resposta conhecida. Esse resultado é de ajuste nos mesmos exemplos, não avaliação independente; a precisão nos casos oficiais permanece desconhecida. O teste de entrega verifica formato e correspondência de chaves, não acurácia.

## Escopo da demonstração

A investigação demonstrada utiliza snapshots de dados históricos identificados por data, origem e hash; não representa monitoramento contínuo ao vivo, previsão de chegada validada ou fiscalização oficial. Cenários financeiros e de planejamento são ilustrativos. As decisões e os avisos são simulados, sem publicação automática. A revisão é local e exportável. Os dados ao vivo são opcionais no desafio e não são necessários para reproduzir o caso histórico.

## Time — Rio Integra

| Integrante | LinkedIn |
| --- | --- |
| Felipe Nunes | [Perfil](https://www.linkedin.com/in/devfelipenunes/) |
| André Wertheimer Pascual | [Perfil](https://www.linkedin.com/in/andre-wertheimer-pascual/) |
| Miguel Klein | [Perfil](https://www.linkedin.com/in/miguel-klein/) |

---

<div align="center">

**Rio Integra — Dados para entender a cidade. Inteligência para transformá-la.**

</div>
