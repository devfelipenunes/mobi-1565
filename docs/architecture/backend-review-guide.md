# Rio Integra — guia de avaliação técnica do backend

Escopo: CCO histórico auditável para analistas de mobilidade. O replay de dados fornecidos é permitido pela [regra oficial](https://github.com/jucmaluco/builders-day-rio/blob/main/mobilidade/README.md); não representa GPS ao vivo. O produto não confirma infrações, prevê demanda ou publica avisos reais.

## Reproduzir sem credenciais

Python 3.12, a partir da raiz do repositório:
```sh
cd apps/api
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt -r requirements-test.txt
python -m unittest discover -s tests -v
PYTHONPATH=. python scripts/benchmark_v1_http.py
```
Para servir localmente, instalar separadamente um servidor ASGI (por exemplo, uvicorn) no ambiente e executar `python -m uvicorn main:app --host 127.0.0.1 --port 8000`. Swagger local: /docs; especificação /openapi.json. O frontend usa o binding MOBILITY_API_URL no servidor, não o navegador. Não é necessário token para o acervo histórico. Live samples e piloto são condicionais, sem necessidade de ativá-los para os testes.

## Caminho de leitura para a banca

| Etapa | Código | Prova |
|---|---|---|
| Entrada / roteamento | apps/api/main.py | /health, /ready e OpenAPI |
| Integração de fontes | apps/api/mobility/adapters | testes de payload, limites e timeouts |
| Formação de candidatos | research/investigation_catalog.py | delta > 2 × nominal; dupla referência > 20 min e > 2 × mediana anterior, mínimo 3 |
| Agrupamento | research/traceable_catalog.py | episódios e membros, conjuntos nominal/dual sobrepostos |
| Integridade e paginação | apps/api/mobility/investigation.py, snapshot_files.py | SHA-256, limites, IDs, partição dos membros |
| Geometria e indicadores | cco_geometry.py, cco_operational_detail.py, cco_drilldown.py | reconciliação entre ativos e denominadores |
| Análise contextual | cco_intelligence.py | hipóteses, evidências contrárias/ausentes, recomendações e revisão humana |
| Agente opcional | apps/web/app/api/cco/analise/route.ts, apps/web/app/lib/cco-investigation-agent.ts | seleção de ferramentas, escopo fixo e trilha de fontes; fallback explícito |
| Piloto | operational_ingest.py, operational_metrics.py, pilot_read_app.py | SQLite privado, recuperação, agregados; operação contínua não validada |

## Teste independente: linha 301

A partir do deploy web (ver README), abra Operação, 21/11/2026, linha 301, sentido 0. Episódio `2ff8d9e21d68f93d0f3d9898`, 50 observações. No FastAPI local:
```sh
curl -fsS http://127.0.0.1:8000/ready
curl -fsS 'http://127.0.0.1:8000/v1/operations/investigations/episodes/2ff8d9e21d68f93d0f3d9898'
curl -fsS 'http://127.0.0.1:8000/v1/operations/investigations/episodes/2ff8d9e21d68f93d0f3d9898/observations?limit=100'
curl -fsS 'http://127.0.0.1:8000/v1/operations/episode-guidance?id=2ff8d9e21d68f93d0f3d9898'
```
Esperado: membro e episódio compartilham hash do catálogo; total 50; hipótese de comboio sem evidência curta associada; conclusão human_review_required. Datas fora dos três recortes retornam erro de escopo nas consultas de investigação, não uma falsa ausência de ocorrências. Uma linha sem dados dentro do recorte retorna página vazia e cobertura do dia, não comprova regularidade.

## Evidência e limites

- 4.274 observações nominais, 1.560 também com dupla referência; 891 e 283 componentes sobrepostos.
- 123.111 intervalos observados; 102.387 com referência nominal. Ranking apenas para grupos com pelo menos 20 intervalos elegíveis.
- 90 quadros históricos de um minuto, sem identidade individual persistente, interpolação ou contagem de frota.
- [Benchmark offline](https://github.com/devfelipenunes/mobi-1565/actions/runs/46182580942): 112 testes no commit inicial do PR #103, mediana aquecida de 2,44–47,75 ms nas rotas medidas, RSS 136484 KiB. Não é latência da Vercel, nem ensaio de carga concorrente.
- Dados oficiais de agosto não conciliados com GPS de novembro. EWT não é espera observada do passageiro.
- A triagem por regras é reproduzível; execução com LLM depende de configuração e autorização, e exige validação real. Não usar mock de modelo como prova.
- Piloto contínuo, validação de campo, impacto, SLA, durabilidade em nuvem e deploy do SHA final são gates separados.

## Caminho para produção

Ativar somente em host persistente autorizado após revisar política de fontes; validar piloto de 24 horas e qualidade por fornecedor; separar retenção e leitura; medir carga e latência externa; evoluir armazenamento e autenticação operacional quando houver requisitos reais. Não são pré-requisitos para o replay de hackathon. Consulte operational-pilot-runbook.md.
