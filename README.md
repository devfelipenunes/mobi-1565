# Mobi 1565 — Mobility discovery lab

Builders Day Rio, 28/11/2026. Repositório de investigação técnica para avaliar oportunidades de mobilidade. Nenhum produto, nome comercial ou trilha foi escolhido.

## Objetivos

- Testar APIs públicas de mobilidade com requisições pequenas e autorizadas.
- Registrar disponibilidade, formato, qualidade, cobertura, limites e restrições de uso.
- Comparar hipóteses de produto pela rubrica oficial, sem confundir viabilidade com validação comercial.

## Processo

A `main` é a base estável. Cada frente utiliza branch e pull request. Não publicar credenciais, dados pessoais ou payloads desnecessários. Não consultar APIs para identificar ou obter respostas dos casos ocultos de avaliação. Resultados externos são amostras, não SLA.

## Referências

- [Regras oficiais](https://github.com/jucmaluco/builders-day-rio/blob/main/README.md)
- [Desafio de mobilidade](https://github.com/jucmaluco/builders-day-rio/blob/main/mobilidade/README.md)

## Transparência

Pesquisa de contexto e documentação orientam o trabalho; código experimental será produzido durante o evento. Este README não é uma entrega final. Integrantes, trilha, produto e deploy serão registrados após decisão explícita. IA utilizada para auxiliar pesquisa, código, testes e revisão.

## Mobility foundation

- Backend: `apps/api` (Python 3.12, FastAPI).
- Frontend: `apps/web` (Node 22+, Next.js).
- Architecture and operational gates: [release checklist](docs/architecture/release-checklist.md).
- Production: https://mobi-1565.vercel.app and https://mobi-1565-api.vercel.app. Check deployed commit before declaring release readiness.
- Research remains separate in `research/`.

## Proposed Vercel Services deployment

The root `vercel.json` defines the web and private API services with a runtime service binding. Import the repository root as a single Vercel project. See [configuration and migration notes](docs/architecture/vercel-services.md).

## v1.0 — historical operational intelligence (release candidate)
Read-only demonstration of the public November historical replay and the separate August official RIO departures. Five existing screens. Investigations include ranking by line/day/direction, candidate components and members, page-level CSV/JSON evidence, source quality and territorial aggregate recurrence. The official extraction is not temporally compatible with the GPS replay. No automatic public alerts, official compliance, passenger counts, causal attribution or financial estimates. See [closure scope and API](docs/architecture/v1-closure.md). This lab does not claim fulfillment of the full hackathon submission.
