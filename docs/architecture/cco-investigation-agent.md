# Investigação assistida por ferramentas

A rota POST /api/cco/analise mantém autorização e configuração existentes (CCO_ANALYSIS_TOKEN, AI_GATEWAY_API_KEY, CCO_ANALYSIS_MODEL). Sem configuração ou autorização, retorna regras verificáveis. Não inclui credenciais nem seleciona um novo modelo.

Quando habilitada, o modelo escolhe de uma a três ferramentas de leitura:
- line_profile: recorrência e perfil da linha no sentido selecionado.
- line_metrics: métricas por linha/data/sentido, inclusive intervalos curtos, oferta comparável e EWT.
- reference_coverage: cobertura de correspondência nominal por linha/data, ambos os sentidos.

O servidor fixa os parâmetros a partir do episódio retornado pelo FastAPI; não aceita URLs ou filtros propostos pelo modelo. Verifica o envelope, escopo e proveniência antes de encaminhar os resultados. Uma segunda chamada produz uma síntese sujeita a revisão humana. Falha de ferramenta, seleção inválida, falta de credencial ou erro do gateway resulta em fallback, não em sucesso generativo. A resposta e a interface exibem a trilha de ferramentas com fonte e SHA do snapshot.

Sem ações externas, publicações, decisão autônoma ou inferência de causa comprovada. A nova rota exige a base de dados integrada pelo PR #79. Testes com mocks verificam o protocolo; não substituem verificação com modelo configurado, deploy e avaliação independente. Não declarar validação em produção com base no código.
