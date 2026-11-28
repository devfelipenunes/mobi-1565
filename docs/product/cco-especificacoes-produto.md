# CCO Rio Integra: especificações de produto (itens 2 a 5)

Pedido do time de produto para evoluir o app em `/`. Cada item diz o que o gestor ganha, onde entra, qual dado usa e como saber que está pronto. A referência visual e de regras é o protótipo em `prototipo/rio-integra/index.html` (PR #72); os números abaixo vêm dele.

O item 1, **valor em jogo por consórcio**, já está no PR #75.

## Regras que valem para todos os itens

- **Resultado financeiro entra, como estimativa.** Sempre em faixa, com o rótulo "estimativa" e o critério de qualidade do dado ao lado. Nunca como multa, glosa ou descumprimento.
- **Telemetria não é descumprimento.** Campo ausente é falta de dado, e aparece como "sem dado", nunca como 0%.
- **A máquina sugere, o gestor decide.** Toda recomendação tem o botão de decisão humana e fica registrada.
- **Sempre a fonte em uma linha** embaixo de cada número: de onde veio, qual dia, qual janela.
- **Sem travessão (—) nos textos de tela.** Usar vírgula, dois-pontos ou ponto médio.

## Ordem sugerida

| # | Item | Aba | Esforço | Por que nesta ordem |
|---|---|---|---|---|
| 2 | Causa provável e o que fazer | Episódios, Operação | médio | Transforma o alerta em decisão. Usa só dado que o app já tem. |
| 3 | Replanejamento com ganho | nova aba Planejamento | médio | É a passagem do caso para a rede. Depende da causa (item 2). |
| 4 | Análise da IA no episódio | Episódios | baixo | Uma rota de API e um botão. Usa a saída dos itens 2 e 3 como contexto. |
| 5 | Indicadores do contrato | Qualidade, Operadoras | médio | Os scripts já existem no protótipo; falta virar rota da API. |
| 1b | Valor em jogo vindo da API | Operadoras | baixo | Troca a base fixa do PR #75 por `/api/cco/financeiro`, para qualquer dia. |
| 6 | Onboarding no primeiro acesso | todas | baixo | Quem chega pela primeira vez entende o produto em menos de um minuto. |

---

## 2. Causa provável e o que fazer

**História.** Como gestor do CCO, ao abrir um episódio de intervalo longo, quero ver a causa mais provável com a evidência e as ações recomendadas, para decidir em segundos em vez de investigar do zero.

**Onde.** Detalhe do episódio (Episódios) e pop-up do ponto no mapa (Operação). Um bloco "Causa provável" acima da fila de decisão.

**Dado.** O que o app já tem por episódio: linha, sentido, ponto, início e fim, `observations`, `max_ratio`, `kind` (`nominal_long` ou `dual_long`), mais o ranking por dia e o histórico dos 3 sábados.

**Regras (portar de `causa()` no protótipo, adaptadas ao dado do app).** Cada hipótese sai com um nível: provável, possível ou descartada, e uma frase de evidência.

| Hipótese | Quando é provável | Evidência mostrada |
|---|---|---|
| Problema na via, não na linha | 2 ou mais **outras** linhas com episódio a até 1,5 km e 20 min | "N outras linhas (lista) com intervalo longo no mesmo trecho e horário" |
| Problema recorrente da linha | Linha com episódio nos 3 sábados | "Intervalos longos em 3 de 3 sábados: não é um dia ruim" |
| Menos carros em rua do que o quadro pede | Sem sinal de via, `ratio` alto sustentado por toda a faixa, nos dois sentidos | "Intervalo mediano X min contra Y nominal nos dois sentidos" |
| Ônibus andando juntos (comboio) | Com posições (PR #73): 2 veículos a menos de 60 s em 3 pontos seguidos | "Dois carros juntos deixam um buraco atrás" |
| Tempo de viagem maior que o do quadro | Com posições: velocidade média no trecho abaixo do típico | "Trecho X% mais lento que o típico" |

**Ações por causa (texto de tela).**
- Via: "Confirmar com o COR. Se for recorrente, estudar faixa exclusiva ou prioridade semafórica."
- Frota: "Ligar para a operadora e confirmar quantos carros estão em rua nesta faixa."
- Comboio: "Combinar retenção curta (1 a 2 min) no próximo ponto de controle."
- Recorrente: "Levar para a reunião mensal com o consórcio, com os 3 sábados como prova."

**Pronto quando.**
- [ ] Todo episódio mostra ao menos uma hipótese com nível e evidência.
- [ ] "Problema na via" só aparece como provável com 2 ou mais linhas vizinhas.
- [ ] Teste unitário com um caso de cada hipótese.
- [ ] Nenhuma hipótese usa as palavras "infração", "multa" ou "descumprimento".

---

## 3. Replanejamento com ganho (nova aba Planejamento)

**História.** Como planejador da SMTR, quero ver onde está o maior ganho de espera na rede e o que mudar em cada linha, com o resultado esperado em minutos, para levar propostas concretas aos consórcios.

**Onde.** Aba nova **Planejamento**, com três partes, como no protótipo:
1. **Ranking "Onde há mais ganho"**: linhas ordenadas por minutos de espera a menos por viagem.
2. **Mapa da sugestão**: a linha que recebe, a linha que cede (tracejada), os ônibus e os pontos com episódio. Clique no ponto abre o mesmo detalhe da Operação.
3. **Como fazer e resultado**: passos numerados e o antes e depois.

**Regras (portar de `sugestoesPlan()` e `plComo()`).**
- Candidatas: linhas com espera a mais acima de 3 min, fora do MOBI-Rio.
- Tipo pela causa (item 2): comboio vira regularização; via vira estudo de via, **sem** remanejar; frota ou ciclo vira remanejamento.
- **Remanejamento:** doadora da **mesma operadora**, com espera a mais até 0,5 min e pelo menos 8 carros livres. Move `k = max(1, min(ceil(25% dos carros da receptora), floor(15% dos da doadora)))`. Espera nova da receptora = espera atual × v ÷ (v + k). Mostrar também o custo na doadora.
- **Regularização:** metade do excesso sobre o planejado.
- **Resultado em tela:** espera de X para Y min, minutos por viagem, horas por ano para quem usa a linha todo dia (ganho × 2 viagens × 250 dias ÷ 60), **zero ônibus novos**.
- **Valor:** quando houver remanejamento, mostrar também o km a mais comprovado na receptora × R$ 3,06, em faixa.

**Selo de recorrência.** Cada linha do ranking mostra "N/3 sáb." vindo do histórico da API. Vermelho quando 3/3.

**Pronto quando.**
- [ ] Ranking, mapa e passos aparecem para a primeira sugestão sem clique.
- [ ] Nenhuma sugestão tira carro de linha com espera a mais acima de 0,5 min.
- [ ] Doadora e receptora são sempre da mesma operadora.
- [ ] Clique em ponto ou ônibus no mapa abre o detalhe; clique fora ou Esc fecha.

---

## 4. Análise da IA no episódio

**História.** Como gestor, quero pedir à IA uma leitura do caso com motivo, alternativas e recomendação, para ter uma segunda opinião rápida antes de decidir.

**Onde.** Ícone pequeno de IA no canto inferior direito do detalhe do episódio e do pop-up do mapa. Só o ícone, sem texto no hover; o resultado aparece no próprio cartão.

**Como.**
- Rota nova `POST /api/cco/analise` (Next) que monta o contexto e chama o modelo (Claude via AI Gateway da Vercel). Chave só no servidor.
- **Contexto enviado:** o episódio, a saída do item 2 (hipóteses e evidências), o histórico dos 3 sábados da linha e, se houver, a sugestão do item 3. Nada de dado pessoal.
- **Formato pedido:** "Motivo mais provável" (1 frase com evidência), "Outras possibilidades" (até 2), "Recomendação agora" (2 ou 3 ações), "O que confirmar" (1 item).
- **Sem IA disponível:** mostrar a análise montada pelas regras do item 2, com o aviso "IA indisponível: análise pelas regras do Rio Integra".
- Rodapé fixo: "Gerado por IA a partir dos dados do episódio. Quem decide é o gestor."

**Pronto quando.**
- [ ] Resposta em streaming, em até 10 s no p95.
- [ ] Sem chave configurada, a tela continua funcionando com o fallback por regras.
- [ ] Teste que garante que o contexto não leva campos fora da lista permitida.

---

## 5. Indicadores do contrato por consórcio

**História.** Como fiscal do contrato, quero ver por consórcio os indicadores que dá para medir hoje com GPS e GTFS, e quais ainda não dá, para saber onde cobrar e onde primeiro melhorar o dado.

**Onde.** Aba **Operadoras** (cartão por consórcio) e aba **Qualidade** (cobertura do dado).

**Indicadores (scripts prontos em `prototipo/rio-integra/scripts/`, PR #72).**

| Indicador | Como medir hoje | Script |
|---|---|---|
| Km cumprido (IA, IFPA) | km no traçado ÷ km programado | `metricas_contrato.py` |
| Frota em rua (T2) | carros distintos ÷ frota mínima do GTFS; mostrar só abaixo de 80%, como "indício a confirmar" | `metricas_contrato.py` |
| Desvio de itinerário (T4) | % de posições a mais de 60 m do traçado, mediana e P90. **60 m é hipótese, não regra oficial** | `its_metricas.py` |
| Qualidade do dado (gate) | cobertura de minutos por ônibus: apto ≥ 90%, atenção ≥ 80% | `metricas_contrato.py` |
| Cobertura por fornecedor | % de registros com linha, traçado, sentido e posição, por fornecedor do ITS | `its_metricas.py` |
| Frota ativa | carros distintos por minuto, por consórcio | `its_metricas.py` |

**Fora por enquanto (dizer na tela):** IOV, IVC, IST, IIT, IRR, IPQ, IVE e IQF. Precisam de dado que ainda não temos (validação, bilhetagem, pesquisa ou vistoria).

**Pronto quando.**
- [ ] Rota `/api/cco/contrato?dia=` devolve os indicadores por consórcio, com a fonte.
- [ ] Todo indicador tem "prévia, não é apuração oficial" e a fonte em uma linha.
- [ ] Campo que o fornecedor não envia aparece como "sem dado do fornecedor", nunca como 0%.

---

## 1b. Valor em jogo vindo da API

O PR #75 traz a base do sábado A fixa no código. O próximo passo:
- Rota `/api/cco/financeiro?dia=&janela=` calculada pelo pipeline: km programado (GTFS do dia), km no traçado (GPS), cobertura e `R$ 3,06/km`.
- O painel passa a ler a rota e mostra o dia e a janela na fonte.
- Mesmos testes do PR #75, agora contra a resposta da rota.

## 6. Onboarding no primeiro acesso

**História.** Como gestor que abre o CCO pela primeira vez, quero entender em menos de um minuto o que a tela faz e por onde começar, sem precisar de treinamento.

**Referência.** Protótipo no PR #72: botão `?` no topo e funções `onbWelcome`, `onbShow` e `ONB` em `prototipo/rio-integra/index.html`.

**Como funciona.**
1. **Boas-vindas** (modal): o fluxo em três passos, Detectar, Investigar e Decidir, com "Fazer o tour" e "Agora não".
2. **Tour guiado** de 8 passos, com destaque na área e um balão ao lado. O tour troca de aba sozinho:

| # | Aba | Destaque | Mensagem |
|---|---|---|---|
| 1 | Operação | Mapa | Ônibus azuis, casos coloridos, vermelho é crítico, clique para ver o detalhe |
| 2 | Operação | Filtros do mapa | Linha, operadora, gravidade e camada de favelas |
| 3 | Operação | Fila | Casos do mais grave ao menos grave, comece pelo topo |
| 4 | Operação | Detalhe do caso (abre o 1º da fila) | Evidência, causa provável, decidir, ícone de IA |
| 5 | Operadoras | Números do topo | Valor em jogo em faixa, dado bom para cobrar, estimativa e não multa |
| 6 | Operadoras | Cartões por consórcio | Km, regularidade, frota, recorrência, gerar dossiê |
| 7 | Planejamento | Ranking e mapa da sugestão | Minutos a menos por viagem com zero ônibus novos |
| 8 | Qualquer | Assistente | Exemplo de pergunta; o `?` no topo reabre o tour |

3. Ao terminar, volta para a Operação.

**Regras.**
- Aparece só no **primeiro acesso**. Hoje o protótipo guarda em `localStorage`; no app, guardar no perfil do usuário quando houver login, para valer em qualquer computador.
- Sempre dá para pular (botão, × ou Esc) e rever pelo `?`.
- Teclado: setas avançam e voltam, Enter avança, Esc fecha.
- Respeitar `prefers-reduced-motion`. No celular, o balão fica fixo embaixo.
- Um passo cujo alvo não existe na tela é pulado, sem quebrar o tour.

**Pronto quando.**
- [ ] Primeiro acesso mostra as boas-vindas; o segundo não.
- [ ] Os 8 passos funcionam em 1366×768 e em 390 px de largura.
- [ ] O destaque nunca fica escondido atrás do cabeçalho fixo.
- [ ] Teste E2E: abrir, avançar até o fim, recarregar e confirmar que não aparece de novo.

## Fora de escopo

BRT, VLT e bicicleta. Avisos reais a passageiros. Persistência autenticada das decisões.
