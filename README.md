# Rio Integra — inteligência operacional histórica

Release candidate V1 do laboratório mobi-1565. Produto para analistas de mobilidade e equipes de investigação operacional. A V1 utiliza exclusivamente três janelas históricas públicas de 7, 14 e 21/11/2026, das 10h às 11h30 (Brasília). Não é monitoramento contínuo.

**Demo:** https://mobi-1565-six.vercel.app/

## Como testar
1. Abra Visão geral e confira o período e os denominadores de regularidade contextualizada.
2. Clique em Investigar ranking contextualizado. Escolha uma linha/sentido/data ou abra Episódios históricos.
3. Abra Ver observações e confira as referências e a origem.
4. Registre uma decisão com justificativa na revisão humana local. Exporte o JSON antes de sair. CSV e JSON de evidências são da página atual.
5. Em Qualidade dos dados, veja cobertura e limitações; as partidas oficiais de agosto não são comparáveis ao replay de novembro.

## Arquitetura
Next.js + FastAPI privado por Vercel Services. Snapshots derivados de arquivos públicos com verificação SHA-256, consultas paginadas e validação de schema. Motor de pesquisa Python em research/; processamento incremental e persistência SQLite foram testados localmente, não operam como ingestão contínua no deploy. Revisão local é registro de demonstração, sem autenticação ou persistência no servidor.

## Evidências e limites
123.111 intervalos analisados, 102.387 com referência nominal, 4.274 candidatos, 891 componentes nominais e 283 componentes duais sobrepostos. Não são ocorrências confirmadas. Nenhuma estimativa de multas, pagamentos, lotação ou segurança. Sem alertas públicos automáticos.

## Transparência
IA auxiliou pesquisa, implementação, testes e revisão. O motor analítico é determinístico; esta versão não comprova agente de IA em execução. Bibliotecas e dados públicos preexistentes incluem Next.js, React, MapLibre, FastAPI, Python, GTFS e arquivos do desafio. Histórico de commits e escopo do laboratório permanecem disponíveis. Não declarar elegibilidade para o hackathon ou substituir o README da equipe sem verificar as regras e o histórico.

[Desafio](https://github.com/jucmaluco/builders-day-rio/blob/main/mobilidade/README.md) · [Regras](https://github.com/jucmaluco/builders-day-rio/blob/main/README.md) · [Fechamento V1](docs/architecture/v1-closure.md)

## Revisão de encerramento
O ranking nominal abre componentes nominais e preserva data, linha e sentido. Categorias de suporte R19 organizam a revisão, sem estimar probabilidades; cobertura refere-se aos intervalos elegíveis dos dias selecionados, não à frota. As exportações de página incluem contexto e proveniência. A revisão humana local permanece sem autenticação e sem persistência no servidor. Apuração oficial agrupada não preserva faixas horárias; resumo territorial não localiza células individuais. A versão hospedada deve ser conferida pelo commit e pelo fluxo funcional, não apenas pelo status Ready.

### Interface única de gestão
A entrada `/` concentra a operação. `/gestao`, `/historico`, `/passageiro` e `/whatsapp` são aliases que redirecionam para a gestão. As prévias de avisos são internas e simuladas.
