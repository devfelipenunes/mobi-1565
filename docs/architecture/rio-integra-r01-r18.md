# Rio Integra — integração independente do PR #62
Base main 4542a6c2acc8fc59e4d174a595b40ed780970c3e; referência visual PR #62, head 7ab4731f9e04a5c2b18fbf70ab19698b62181129. Não mesclar nem alterar produção. A rota /gestao é incremental e / permanece intacta.
## Evidências e limites
O snapshot do protótipo usa 03/01/2026 (229 eventos, 594 declarados), o catálogo validado usa três janelas de novembro (4274 observações, 891 componentes nominais e 283 de dupla referência, sobrepostos). Às 10h22, 39 eventos visíveis; 27 com atualização posterior. O caso inicial 721 cita passagem às 10h32. Não importar como replay causal.
O backend de investigação é retrospectivo e não oferece disponibilidade causal por observação. A BFF existente entrega candidatos em páginas fixas de 25. O novo frontend consome a BFF existente, sem novos polling, dados externos, pagamentos ou chamadas de IA.
## Gates R01–R18
| Rodada | Implementação e gate |
|---|---|
| R01 | Preservar dashboard e testes existentes; e2e adicional verifica rota original. Rodar CI antes de qualquer aprovação. |
| R02 | Identidade azul institucional e fila/detalhe inspirados no protótipo; comparação visual ainda necessária. |
| R03 | Contrato de candidato existente validado; separar eventos/observações/episódios e datas. |
| R04 | Rota e CSS isolados, módulo de revisão testável. |
| R05 | Reusar BFF de candidatos; detalhe de episódio/ranking, filtros adicionais e contratos ainda pendentes. |
| R06 | Fila histórica, filtros, dupla referência, paginação e evidências reais. |
| R07 | MapLibre original preservado; vincular parada/shape com geometria validada da mesma data ainda pendente. Não inventar coordenadas. |
| R08 | Modo histórico explícito em vez de replay falso. Replay causal requer disponibilidade por evento, teste de prefixo, isolamento de sessão e abstenção. |
| R09 | Intervalo/nominal, mediana, amostra, origem; agregados por operadora/EWT/financeiro não validados. |
| R10 | Máquina de estados simulada e localStorage validado, namespace snapshot/candidato. Não é banco de dados, multiusuário, trilha imutável nem auditoria oficial. |
| R11 | Triagem determinística marcada, sem LLM nem ferramentas reais. |
| R12 | Avisos apenas simulados, rejeitados não publicados, export local não formato oficial. Rotas passageiro/WhatsApp pendentes. |
| R13 | Entradas limitadas, React escapando texto, CSV contra fórmulas, nenhuma escrita externa. Auth/RBAC e durabilidade pendentes. |
| R14 | Página paginada e consulta cancelável; medir desempenho no browser real. |
| R15 | Labels, foco visível, layout responsivo, teste teclado; contraste e leitor de tela pendentes. |
| R16 | Testes unitários, E2E mock e integrado real adicionados; aprovação depende da execução. |
| R17 | Somente preview de branch, não promover. Verificar deploy e evidência antes de concluir. |
| R18 | PR draft independente. Não merge até regressões, visual, dados, autorização do proprietário e gates críticos. |
## Aceite
Não confundir simulação local com operação ou confirmação. Sem métricas de demanda, multas, risco financeiro ou segurança confirmados. Persistência durável requer serviço autorizado com transações, controle de concorrência, idempotência e RBAC. Agente deve operar com ferramentas read-only, evidência temporal, abstenção e sem disparo de avisos.
