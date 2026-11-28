# PRD: Rio Integra · v11.1 (para codar)
### Inteligência operacional que transforma ocorrências do transporte em decisões e avisos úteis

**Builders Day Rio** (1565 + Taicor) · Trilha Prefeitura do Rio (Desafio 10, SMTR) · 28/11/2026 · **v11.1 (tarde)**
**Entregas:** parcial nº 1 **13h45** · parcial nº 2 **16h15** · **final 17h30** (repo público + deploy). Pitch: 18h30, 6 min.

> **v11.1:** a aba Operadoras ganha os **indicadores do contrato que já dá para medir com dados abertos** (km cumprido, faixas abaixo de 60%, frota em rua, desvio de traçado e qualidade do dado) e o **valor em jogo**: o subsídio por km que o GPS não comprova fica **entre R$ 20 mil e R$ 40 mil em 1h10 de sábado** nos quatro consórcios (seção 9C). Na operação, o pop-up do evento ganha o **ícone de análise da IA** e o mapa abre em **tela cheia**. Código do protótipo: **PR #72** (sobre a `main` atual).
>
> **v11:** entram **causa provável e o que fazer** em cada caso (seção 6C) e **sugestões de replanejamento** com impacto estimado nos indicadores (seção 6D, aba Planejamento). O acesso ao ônibus nas favelas entra como **contexto e possível causa**, não como foco. Números grandes: **espera a mais nas linhas críticas cai de 4,0 para 2,0 min (−50%), cerca de 2 min a menos por viagem (≈ 16 h por ano para quem usa a linha todo dia), sem nenhum ônibus novo** (seção 6D). O texto se alinha ao **catálogo de capacidades v1** do dev (seção 18): nada de afirmar acidente, pane, infração de velocidade, frota faltante ou população afetada. O passageiro **não configura nada**: o app aprende a rotina. Protótipo: [Rio Integra CCO](https://claude.ai/artifact/RQj3mQaCiEzvFwdKXPSkVc) (abas Operação, Linhas, Operadoras, Planejamento e Avisos; pop-up no mapa; assistente de IA). Código do protótipo: PR #62 em `devfelipenunes/mobi-1565`, pasta `prototipo/rio-integra/`.
>
> **v10:** incorpora as críticas das rodadas 5 e 6 (seção 17). Muda o tom de três afirmações: o COM Rio não é tratado como "só visualiza alarmes"; a prévia do contrato é **aproximação**, nunca "mesma fórmula"; e nenhuma nota 0 a 20 é exibida. Entram no P0: **detector de intervalo em aberto**, **cobertura do dado** ao lado de cada número, **ciclo de vida do caso** (decidido → operadora confirmou → encerrado) e **fila de qualidade do dado** separada. Protótipo navegável: [Rio Integra CCO](https://claude.ai/artifact/RQj3mQaCiEzvFwdKXPSkVc) (abas Operação, Linhas, Operadoras e Avisos; clicar numa linha do mapa abre o detalhe dela).
>
> **v9:** papel do gestor no contrato (seção 1B), indicadores oficiais do contrato IDT/IQT (seção 9B), agente de alertas em tempo real com histórico (seção 6B), captura automática de dados (seção 7B) e business case (seção 15). "Evento" passa a se chamar **Evento** (o disparo bruto de cada regra é um **alerta**).
>
> **v8:** nova seção 9 (métricas), com Excess Wait Time como métrica principal e as correções de cálculo da autocrítica.
>
> **O que mudou da v6 para a v7:** incorporamos a revisão crítica (C01 a C16). O escopo encolhe para **um fluxo completo, muito bem feito**: replay → detector → agente investiga → gestor decide → passageiro recebe o aviso → tudo exportado. O resto vira P1, P2 ou P3. Velocidade passa a ser **anomalia**, não infração. Quebra passa a ser **suspeita**. Substituto passa a ser **candidato a verificar**. O posicionamento agora é de **camada complementar ao COM Rio**, não de "a Prefeitura não sabe".

---

## 0. Resumo para o dev (leia primeiro)

**Um único app Next.js responsivo** com três rotas: `/gestao` (principal), `/passageiro` e `/whatsapp` (simulador). O motorista só aparece em P1, simulado.

**Já pronto e verificado (Python, `pipeline/`):**

| Item | Estado | Evidência |
| --- | --- | --- |
| `entregas/previsoes-caso-principal.csv` | ✅ | 42.480 de 42.480 pedidos · 0 faltando · 0 extras · 0 duplicados · 0 vazios · 0 previsões antes de `feita_em` · cabeçalho exato |
| `entregas/previsoes-caso-adicional.csv` | ✅ | 226 de 226 · mesmas checagens |
| Motor de previsão `eta.py` | ✅ | Treino só com 07 e 14/11, teste nos exemplos de 21/11 (seção 4) |
| Detectores `eventos.py` | ✅ v1 | 1.480 candidatos no sábado A (precisa agrupar em eventos, tarefa B1) |
| Métricas `metricas.py` | ✅ | Cumprimento e km por linha e operadora |
| Dados para o app | ✅ | `data/eventos-sabA.json`, `data/eventos-371.json`, `data/metricas-sabA.json`, `data/perfis.json` |

**Princípio:** o código calcula, o agente investiga e recomenda, o humano decide. Nenhum caso incerto vira quebra, multa ou ordem real automaticamente.

---

## 1. Problema e posicionamento

**Dores do secretário Gabriel Medina** (relato da conversa do time no evento, ainda **não quantificado** como prioridade de contratação):
1. Falta e atraso de ônibus.
2. Saber quando um ônibus quebrou, para substituir.
3. Motorista que desrespeita as regras de trânsito.

**As três dores não têm o mesmo dado.** Falta e atraso se medem bem com GPS. Quebra precisa de confirmação da operadora (o GPS só mostra suspeita). Infração precisa de autuação (o GPS só mostra velocidade anômala, com unidade do campo não confirmada). Por isso o P0 foca na primeira dor e trata as outras duas como **pistas**.

**O que já existe:** a Prefeitura anunciou o **COM Rio** (Centro de Operações de Mobilidade) em 01/10/2026, com monitoramento de intervalos, comboios e irregularidades em tempo real ([anúncio](https://prefeitura.rio/transportes/prefeitura-inaugura-o-centro-de-operacoes-de-mobilidade-rio/)). **Não dizemos que a Prefeitura não monitora, nem que o COM Rio só vê alarmes.** Não auditamos o que ele já faz. A tabela abaixo é a nossa hipótese de complemento, a validar com o CCO.

**Onde entramos (camada complementar):**

| O COM Rio / CCO faz | O Rio Integra acrescenta |
| --- | --- |
| Monitora e recebe alarmes | **Investiga** o caso: separa falha do GPS de falha operacional |
| Tem o dado | **Recomenda** a ação com a evidência e a cláusula do contrato |
| Decide | **Registra** a decisão humana de forma auditável |
| Informa nos canais oficiais | **Avisa só quem é afetado** (linha e ponto inscritos), no WhatsApp |

**Base contratual** (Termo de Referência do Sistema RIO, em `docs/contratos/`): o CCO RIO deve fazer *"monitoramento em tempo real"*, *"fiscalização do cumprimento dos parâmetros contratuais"* e divulgar *"interrupções, desvios"* de forma *"tempestiva"*. O subsídio é de **R$ 3,06/km** em 2026 (Nota Técnica SMTR 01/2025).

**Frase do produto:** *"Rio Integra: inteligência operacional que transforma ocorrências no transporte em decisões e informações úteis para quem se desloca pelo Rio."*

---

## 1B. O papel do gestor no contrato (e o que o produto faz por ele)

O Termo de Referência do Sistema RIO define as atribuições do **CCO RIO**, que é o gestor do contrato do lado da Prefeitura. Cada atribuição vira uma parte do produto:

| Atribuição do CCO RIO (texto do contrato) | O que o gestor precisa fazer | O que o Rio Integra entrega | Dado usado |
| --- | --- | --- | --- |
| "Monitoramento em tempo real da operação da frota de ônibus" | Saber agora onde falta ônibus, onde há comboio, quem parou | **Aba Operação** (mapa + fila) + **agente de alertas** no painel e no WhatsApp (seção 6B) | GPS ITS (ao vivo) ou replay; GTFS |
| "Interface direta e contínua com os operadores do sistema" | Acionar a concessionária com evidência | Ação recomendada ("solicitar verificação", "segurar veículo") com a evidência anexada, registrada e com prazo | Eventos + decisão do gestor |
| "Fiscalização das condições operacionais e cumprimento dos parâmetros contratuais" | Saber quem está descumprindo antes do fechamento do trimestre | **Aba Operadoras**: prévia diária e aproximada dos indicadores por operadora e linha + dossiê com cláusula | GPS + GTFS + cláusulas do contrato |
| "Análise e gestão de indicadores de desempenho" | Acompanhar a tendência e separar o crônico do pontual | **Aba Linhas**: indicador por linha e sentido, com cobertura; ao longo dos dias; o agente responde perguntas ("a 721 piorou?") | Histórico acumulado (seção 7B) |
| "Interface com os usuários" (divulgar interrupções e desvios de forma tempestiva) | Avisar quem é afetado, com texto claro | Aviso aprovado pelo gestor, só para quem segue a linha ou o ponto, com validade e encerramento | Inscrições + eventos |

**Mensagem central:** o contrato já exige do gestor monitorar, fiscalizar, gerir indicadores e avisar. O IDT fecha **por trimestre** (o regime prevê apurações intermediárias para alguns indicadores, então não dizemos que o gestor só sabe depois de três meses). O Rio Integra dá ao gestor uma **prévia diária e em tempo real** desses mesmos indicadores, com um agente que traz os alertas e explica o porquê.

---

## 2. Escopo por prioridade

| Prioridade | Entrega | Critério de aceite |
| --- | --- | --- |
| **P0** | CSVs obrigatórios validados | ✅ já feito (seção 0) |
| **P0** | Deploy público com replay e relógio visível | Abrir o link sem ajuda e ver o relógio simulado andando |
| **P0** | Fila de **eventos** gerada pelas regras sobre os dados do evento | Eventos só aparecem com `detectado_em ≤ relógio` |
| **P0** | Agente de triagem com ferramentas, evidência e **abstenção** | Rastro das ferramentas visível; JSON validado; pode responder "faltam dados" |
| **P0** | Decisão humana persistida + `eventos.csv` + `decisoes.csv` no formato oficial | Aceitar/ajustar/rejeitar grava e aparece no export |
| **P0** | Aviso aprovado aparece no passageiro e no simulador de WhatsApp | Nada rejeitado vira aviso |
| **P0** | README oficial + roteiro do jurado + testes de ponta a ponta | Outra pessoa segue o roteiro sozinha |
| P1 | **Causa provável e o que fazer** no caso e no pop-up do mapa (seção 6C) | Cada hipótese com nível (provável, possível, descartada) e a evidência que a sustenta |
| P1 | **Aba Planejamento: sugestões de replanejamento** (seção 6D) | Cada sugestão mostra causa, ação, espera antes e depois, efeito na linha doadora e a conta usada |
| P1 | Assistente de IA no painel (chat) com ferramentas sobre os dados da tela | Responde só com números do contexto ou das ferramentas; diz quando o dado não existe |
| P1 | Aba Hoje (cumprimento por operadora e linha, km estimado) | Filtrar operadora e ver as linhas |
| P1 | `/passageiro` com previsão do motor validado e frescor do dado | Mostra "atualizado há X s" ou "indisponível" |
| P1 | WhatsApp gestão simulado (1/2/3 vinculado a um caso) | Resposta grava a decisão do caso certo |
| P1 | Motorista **simulado**: instrução aprovada, com expiração | Rótulo "simulação" visível |
| P2 | Contexto de acesso: favelas com acesso fraco ao ônibus perto da linha (seção 6D) | Fonte e ano na tela; proxy de acesso, nunca "pessoas afetadas" |
| P2 | WhatsApp real (sandbox Twilio, opt-in), ao vivo (API ITS), GTFS-RT | Só depois do P0 estável |
| P3 | Otimização de rede com demanda (Jaé), alimentadoras de micro-ônibus, substituição real, câmeras | Roadmap no pitch |

**Gate:** se o fluxo P0 não estiver no ar até as 15h, **congela tudo que é P1/P2**.

---

## 3. A demo (um acontecimento, ponta a ponta)

1. O jurado abre `/gestao`. O replay do sábado A já está rodando sozinho a partir das 10h22 (sem botões de play, para não distrair).
2. Aparece um **evento**: "Linha 483 · intervalo anormal de 18 min no sentido X · 3 pontos afetados".
3. Ao abrir, o **agente investiga em tempo real**: consulta o planejado (GTFS), a trajetória dos veículos, a qualidade do GPS (duplicados, sem traçado) e o histórico dos 3 sábados.
4. **Diagnóstico:** "intervalo de 18 min contra 8 planejados; veículos seguem transmitindo; hipótese mais provável é falha operacional". **Recomendação:** "avisar passageiros do sentido afetado + solicitar verificação à operadora". Segurar veículo só como opção a avaliar (pode piorar a espera de quem está embarcado ou deslocar o buraco). **Texto do aviso** já pronto.
5. O gestor **aceita, ajusta ou rejeita**. O caminho alternativo também precisa funcionar: um caso de GPS duplicado em que o agente recomenda `nao_avisar`.
6. O aviso aprovado aparece em `/passageiro` (linha 483) e no `/whatsapp` para quem inscreveu esse ponto.
7. (P1) O motorista simulado recebe "segure 3 min", com rótulo de simulação e expiração.
8. O caso segue o ciclo **Detectado → Triado → Decidido → Operadora confirmou → Encerrado**. Aprovar não é executar: a confirmação da operadora e o encerramento são passos separados e registrados.
9. Botão **Exportar**: `eventos.csv` e `decisoes.csv` com o que aconteceu na sessão.

---

## 4. Motor de previsão (Nível 1)

**Protocolo:** perfis treinados **só com 07 e 14/11** (`data/perfis-0714.json`), avaliados nos exemplos de **21/11** com o `avaliar_previsao.py` oficial. Para cada `feita_em`, só se usa GPS com `datetime` e `minuto_utc` anteriores.

| Linha (exemplo de 21/11) | Linha de base oficial | Rio Integra |
| --- | --- | --- |
| 629 | 45,2% | 75,1% |
| 557 | 38,3% | 74,0% |
| 483 | 26,1% | 64,1% |
| 867 | 46,9% | 87,7% |
| 863 | 42,6% | 68,5% |

**Como apresentar:** "nos 5 exemplos públicos, de 64% a 88% dentro de 2 min, contra 26% a 47% da linha de base". **Não dizer "73,9% no desafio"**, porque essa é a média simples dos exemplos e não o resultado do caso oculto.

**Para o CSV final** usamos `perfis.json` (3 sábados), porque todos são anteriores ao caso principal.

**Tarefa A1 (Claude, 20 min):** gerar `docs/benchmark.md` com comandos, pedidos avaliáveis, cobertura e acerto por horizonte (0–5, 5–10, 10–20 min) e por linha.

**No app:** a previsão vem do JSON gerado pelo Python (replay). **Não portar o motor para TS hoje** (evita dois motores divergentes, C06). Se o ao vivo entrar (P2), chama-se uma rota Python ou o porte é feito com teste de paridade.

---

## 5. Detectores (Nível 2): candidatos, nunca conclusões

Todo evento sai com `detectado_em` (quando a regra disparou), o instante da observação, a evidência e a confiança. Os limiares são hipóteses calibráveis.

| Tipo | Regra atual (v1) | Correção v7 | Nome na tela |
| --- | --- | --- | --- |
| `buraco` | Intervalo > máx(2 × planejado, 10 min) entre veículos diferentes, por ponto | **Agrupar em evento** por linha + sentido + janela de 15 min (B1). Comparar com o planejado da faixa horária | Intervalo anormal |
| `comboio` | < 60 s em ≥ 3 pontos seguidos, mesmo traçado | Exigir também intervalo grande atrás. Se ≥ 10 pontos a < 20 s → `duplicado` | Comboio |
| `frota_abaixo` | Ativos < 50% do esperado | Renomear para **"baixa oferta observada"**: não prova viagem cancelada | Baixa oferta observada |
| `atraso` | Real ÷ típico > 1,6 e > 5 min | Registrar o número de observações; excluir projeções incertas | Atraso |
| `parado` | < 60 m em 8 min, fora dos terminais | Estado **suspeita**; o agente investiga a idade do GPS e o contexto. "Quebra" só com confirmação humana | Parado: suspeita |
| `sem_sinal` | Sem registro há > 10 min no meio do trajeto | Separado de `parado`. Pode ser falha do equipamento | Sem sinal |
| `velocidade` | > 70 km/h confirmada pelo GPS | **Anomalia para revisão**, nunca "infração". Limite da via não conhecido | Velocidade anômala |
| `duplicado` | Dois IDs juntos em ≥ 10 pontos | Qualidade do dado, não operação | Rastreador duplicado |
| `desvio` | (P1) > 60 m do traçado em ≥ 3 registros | Pode ser desvio autorizado | Fora do itinerário |

**Substituto (C09):** os veículos parados no terminal da mesma linha são exibidos como **"candidatos a verificar"**. A ação recomendada é "solicitar verificação ao operador", nunca "substituir por X". Não temos escala, condição mecânica nem disponibilidade.

**Tarefa B1 (Claude, até 12h45):** eventos em `eventos.py` + rótulos novos + regenerar os JSON. **Feito:** 1.480 alertas viraram 594 eventos no sábado A (83 críticos, 113 altos) e 1.494 viraram 618 no sábado B. `entregas/eventos.csv` tem 1.212 eventos no formato oficial. Arquivos: `data/eventos-*.json` (agrupados, vão para a tela) e `data/alertas-*.json` (disparos brutos).

---

## 6. Agente de triagem (Nível 3)

Claude (`claude-sonnet-5-5`, **diferente do detector**, que é de regras). Um agente com **4 etapas estruturadas** no mesmo prompt: investigação → diagnóstico → plano → comunicação.

**Ferramentas** (todas leem só dados com tempo ≤ relógio da sessão):

| Ferramenta | Devolve |
| --- | --- |
| `frequencia_planejada(servico, sentido, hora)` | Intervalo do GTFS |
| `headways(servico, stop_id)` | Passagens recentes e intervalos reais |
| `trajetoria(id_veiculo, minutos)` | Posições, velocidade, afastamento do traçado |
| `qualidade_gps(id_veiculo)` | Sem traçado, relógio, reenvio, duplicado, idade do último registro |
| `historico_linha(servico)` | Mesmo horário nos 3 sábados: recorrente ou não |
| `episodios_da_linha(servico, minutos)` | Outros casos da linha |
| `candidatos_verificacao(servico, lat, lon)` | Veículos parados no terminal (rotulado: não confirma disponibilidade) |
| `inscritos(servico, stop_id)` | Quantos passageiros inscritos seriam avisados (sem telefone) |
| `clausula_contrato(tema)` | Trecho do Termo de Referência |
| `eventos_proximos(lat, lon, km, minutos)` | Eventos de **outras linhas** no mesmo trecho e horário (sinal de problema na via) |
| `causa_provavel(id_evento)` | Hipóteses ranqueadas com evidência e ações (regras da seção 6C) |
| `sugerir_replanejamento(servico?)` | Sugestões da seção 6D com impacto estimado |

**Saída (JSON validado com zod):**
```json
{ "diagnostico": "...", "causas_plausiveis": ["..."], "faltam_dados": ["..."],
  "confianca_triagem": 0.0,
  "recomendacao": "avisar | nao_avisar",
  "acao_operacional": "solicitar_verificacao | segurar_veiculo | fiscalizar | nenhuma | escalar",
  "texto_sugerido": "≤ 140 caracteres", "justificativa": "cita IDs de evidência",
  "evidencias": ["ferramenta:resultado_id"] }
```
- `recomendacao` segue o modelo oficial (`avisar`/`nao_avisar`). A ação operacional fica em campo separado (C13).
- **Abstenção:** se faltar evidência, `recomendacao = nao_avisar`, `acao = escalar`, e `faltam_dados` preenchido.
- **Falhas:** timeout de 30 s, JSON inválido (1 nova tentativa) e erro de ferramenta aparecem na tela como **"triagem indisponível"**, sem fingir resultado de IA.

**Concordância IA × operador:** exibida como "decisões desta sessão: X aceitas, Y ajustadas, Z rejeitadas". **Não chamar de "85% atingido"**: decisões do jurado na demo não são uma avaliação independente.

---

## 6B. Agente de alertas do gestor (tempo real + histórico)

É o mesmo motor de agente da seção 6, com dois modos de uso.

**Modo alerta (proativo):**
1. A cada minuto, os novos alertas das regras são agrupados em eventos.
2. Para cada evento novo ou que piorou, o agente decide **se vale interromper o gestor**. Critérios: gravidade, confiança do dado, impacto em indicador do contrato e **se é recorrente no histórico**.
3. Se vale, manda uma mensagem curta no painel e no WhatsApp do gestor, já com o contexto histórico. Exemplo:
   > "🔴 Linha 721 sentido Vila Cruzeiro: intervalo de 15 min (planejado: 5). Aconteceu também em 3 dos 4 sábados medidos. Impacto no contrato: regularidade (IR) e pontualidade (IPP). Sugestão: solicitar verificação à Internorte. Responda 1 para aprovar, 2 para ver a evidência."
4. Quando o intervalo normaliza, o agente propõe **encerrar o aviso** e fecha o ciclo.

**Modo pergunta (sob demanda):** o gestor pergunta em linguagem natural, no painel ou no WhatsApp, e o agente responde com números e links para a evidência. Exemplos:
- "Como está a Internorte hoje comparada com a semana passada?"
- "Quais linhas pioraram a regularidade nos últimos 4 sábados?"
- "Quais quebras suspeitas a concessionária não reportou?"

**Ferramentas extras (além das da seção 6):**

| Ferramenta | Devolve |
| --- | --- |
| `indicadores_linha(servico, periodo)` | IR, EWT, P95 do intervalo e prévias de ICV/IPP no período |
| `ranking_operadoras(indicador, periodo)` | Operadoras ordenadas pelo indicador, com a nota 0 a 20 do contrato |
| `tendencia(servico, indicador, dias)` | Série histórica para dizer se está piorando ou se é crônico |
| `eventos_similares(servico, tipo, dias)` | Quantas vezes o mesmo evento aconteceu antes |
| `clausula_contrato(indicador)` | Trecho do Anexo I.7 ou da Nota Técnica com a fórmula e os limites |

**Regras:** o agente nunca inventa número (todo número vem de ferramenta), cita a fonte, diz quando o dado é prévia e não apuração, e não envia nada à concessionária sem aprovação do gestor.

---

## 6C. Causa provável e o que fazer

Para cada caso, o produto responde **por que aconteceu** e **o que fazer agora**. São regras sobre os eventos já detectados, explicadas na tela; o agente da seção 6 pode reescrever o texto, mas não inventa hipótese que as regras não sustentam.

**Hipóteses e evidência (nível: provável, possível ou descartada):**

| Hipótese | Regra | Leitura na tela |
| --- | --- | --- |
| Problema na via, não na linha | 2 ou mais **outras linhas** com evento a até 1,5 km, em até 20 min | "Confirmar com o COR (acidente, obra ou congestionamento)" |
| Parada prolongada fora de terminal | Evento `parado` na mesma linha em até 40 min | Pane, retenção ou parada do motorista ficam como **possíveis**: só a operadora confirma |
| Ônibus andando juntos (comboio) | Evento `comboio` | O intervalo abre atrás deles |
| Operação da linha: menos carros em rua ou saída atrasada | Intervalo acima do nominal **sem** sinal de via nem de parada | "Ausência de GPS não prova ausência de ônibus" |
| Tempo de viagem acima do quadro | Evento `atraso` sem sinal de via | Revisar o tempo de ciclo |
| Falha de GPS | Sentido com menos de 10 pontos medidos | Leitura incerta |
| Velocidade acima do padrão urbano | Velocidade confirmada pelo deslocamento | Sempre **possível**: unidade do GPS não certificada e limite do trecho não integrado. Referência: CTB art. 61 (80/60/40/30 km/h) |

**O que fazer** depende da hipótese principal:
- Via: não atribuir à operadora; conferir COR e Waze; avisar as linhas afetadas; acima de 30 min, avaliar desvio.
- Parada: ligar para a garagem e registrar o motivo; se o ônibus não voltar, pedir o carro reserva (candidato a verificar).
- Comboio: pedir retenção curta do ônibus de trás, se não estiver lotado.
- Operação da linha: pedir verificação de carros em rua e saídas; se repetir, ir para a sugestão de replanejamento.
- Velocidade: pedir verificação à operadora; **não tratar como infração** até certificar unidade e limite.

**Na tela:** card "Por que aconteceu" no caso; uma linha "Causa provável / Fazer" no pop-up do mapa; aba Planejamento › Conduta e velocidade lista velocidades e paradas.

---

## 6D. Replanejamento de rotas (sugestões da IA)

**Pergunta do usuário:** o que mudar na rede para o passageiro esperar menos, sem pedir frota nova?

**Entrada:** EWT e espera real × planejada por linha e sentido (seção 9), veículos observados na janela, eventos e causa provável (6C), traçados GTFS e, como contexto, o acesso territorial.

**Regra por linha** (linhas com espera a mais acima de 3 min):

| Causa principal da linha | Tipo de sugestão | Ação |
| --- | --- | --- |
| Comboio | Regularidade | Ajustar saídas do terminal e combinar retenção curta nos pontos de controle |
| Problema na via recorrente | Infraestrutura | Estudar faixa exclusiva, prioridade semafórica ou desvio do trecho |
| Atraso recorrente | Quadro de horários | Revisar o tempo de ciclo da faixa |
| Intervalos acima do nominal | Reforço de frota | **Remanejar carros de uma linha com folga da mesma operadora** (espera a mais ≤ 0,5 min e 8 ou mais veículos na janela) |

**Impacto estimado (conta de primeira ordem, sempre na tela):**
- Remanejar k ônibus de A para B: espera real de B × v_B ÷ (v_B + k); espera real de A × v_A ÷ (v_A − k). k = no máximo 25% da frota de B e 15% da de A.
- Regularidade: meta de reduzir pela metade a espera a mais ("se regularizar 50%").
- Mostrar **os dois lados**: espera a mais antes e depois na linha que recebe e na que cede; frota nova = 0.

**Indicadores que a sugestão mexe:** espera a mais (EWT) e espera média; regularidade (IR, prévia do IQT/IDT); eficiência da frota (mesmos carros, menos espera total). **Não** estima passageiros, receita, subsídio ou multa.

**Contexto de acesso (P2):** limites oficiais das favelas (SABREN/IPP 2022, população do Censo 2022) cruzados com as paradas e a oferta do GTFS (dia útil, 7h às 8h, paradas a até 300 m). Resultado: 1,35 milhão de moradores em 1.072 favelas (cerca de 21,8% do município); 107 mil em 216 favelas **sem ponto a até 300 m** e 70 mil com oferta fraca. Na sugestão, aparece só quando a linha passa a até ~450 m de favela com acesso fraco: "parte da demanda pode estar indo para mototáxi e van; avaliar ponto novo ou alimentadora junto com a mudança". É **proxy de acesso**, não demanda nem pessoas afetadas. Fonte de contexto: segundo o IBGE, quase 20% dos moradores de favelas do Brasil vivem em ruas sem acesso para ônibus.


**Grandes números do replanejamento (sábado A, 10h às 11h10, conta da seção 6D):**

| Número | Valor | Como chegamos |
| --- | --- | --- |
| Espera a mais nas linhas críticas | **4,0 → 2,0 min (−50%)** | Média das 19 linhas com espera a mais acima de 3 min e conta possível |
| Espera a menos por viagem | **−2 min em média; até −3,5 min** (linha 908) | Espera real antes menos espera real estimada depois |
| Para quem usa a linha todo dia | **≈ 16 h por ano a menos no ponto** | 2 min × 2 viagens por dia × 250 dias (conta ilustrativa por pessoa) |
| Frota nova | **0 ônibus** | 1 ônibus remanejado (324 → 721) e 18 linhas resolvidas só com regularidade |
| Rede | **18 linhas** com espera a mais acima de 5 min | Seção 9 |
| Acesso (contexto) | **107 mil moradores** em 216 favelas sem ponto a até 300 m | SABREN/IPP 2022 + GTFS |

Leitura correta: é o ganho **se** a regularidade e o remanejamento funcionarem como na conta, numa janela de um sábado. O piloto mede o ganho real em espera (EWT) antes e depois.

**Guardas:**
- Base de um sábado (10h às 11h10): a sugestão só vira decisão se repetir em outros dias e faixas.
- Toda sugestão leva o selo "sugestão da IA · para estudo"; quem decide é a equipe de planejamento.
- Sem dado de demanda (Jaé), a sugestão não otimiza lotação; com o Jaé, a mesma tela passa a ponderar por embarques (P3).

**Ferramenta do agente e do chat:** `sugerir_replanejamento(servico?)` devolve linha, causa, ação, espera antes e depois, efeito na doadora e favelas próximas.

---

## 7. Contratos de dados e banco

**Arquivos (gerados pelo pipeline, commitados em `data/`):**
- `eventos-sabA.json`: lista de `{id_evento, detectado_em, tipo, servico, id_veiculo, stop_id, descricao, evidencia, confianca, modelo_detector, extra{shape_id, lat, lon, candidatos[], ...}}`, mais `id_evento` depois da B1.
- `metricas-sabA.json`: `resumo_onibus`, `operadoras{}`, `linhas[]` (seção 9).
- `replay-sabA.json` (tarefa B2): posições dos veículos a cada 30 s para o mapa e as ferramentas.

**Postgres (Neon), com isolamento por sessão (C14):**
```sql
sessions(id uuid pk, criado_em, dia text)                 -- cada jurado tem a sua
triage(id pk, session_id, id_evento, modelo, versao_prompt, saida jsonb, ferramentas jsonb, criado_em,
       unique(session_id, id_evento))
decisions(id pk, session_id, id_evento, triage_id, decisao text check (decisao in ('aceitou','ajustou','rejeitou')),
       operador text, texto_final text, decidido_em, unique(session_id, id_evento))
subscriptions(id pk, session_id, servico, stop_id, apelido)   -- sem telefone no simulador
messages(id pk, session_id, canal, destinatario, id_evento, texto, enviado_em)
```
Estados do caso: **candidato → triado → decidido → aviso publicado**. A ação operacional aprovada fica registrada como "aprovada", **nunca "executada"**.

**Exportação** (`/api/export?tipo=eventos|decisoes`): cabeçalhos **exatos** de `modelo-eventos.csv` e `modelo-decisoes.csv`, em UTC. `operador` = nome digitado pelo jurado + "(demo)".

---

## 7B. Captura automática de dados (puxar sem ninguém baixar arquivo)

| Fonte | Como puxamos | Frequência | Uso |
| --- | --- | --- | --- |
| **API ITS** (`its.mobilidade.rio/v1/geolocalizacao/veiculos`): ônibus, BRT, VLT | Coletor pagina o minuto (até 5.000 por página, cerca de 15 s por minuto completo) e grava no Postgres | 1 min | Tempo real; vira histórico |
| **GTFS** (planejado: linhas, traçados, intervalos) | Download do feed oficial e recálculo dos perfis | Diário | Planejado de todas as métricas |
| **Arquivos do evento** (3 sábados + caso principal) | Carga inicial | Uma vez | Histórico e replay da demo |
| **Open-Meteo** (chuva) | API sem chave | 15 min | Contexto do agente (chuva explica atraso) |
| **Relatos do passageiro** | App e WhatsApp | Contínuo | Indicador de reclamações (IRR) e ar-condicionado |

**Onde roda o coletor:** a Vercel Hobby não faz cron por minuto. Opções: (1) **GitHub Actions** agendado (a cada 5 min, gratuito), (2) loop no backend FastAPI do repo `mobi-1565`, (3) cron por minuto no plano Pro. **Na demo, o caminho garantido é o replay**; o coletor ao vivo é P2.

**Histórico:** cada dia coletado vira uma linha por linha, sentido e faixa horária, com os indicadores (IR, EWT, P95, prévias de ICV/IPP, eventos). Isso alimenta o modo pergunta e a aba Contrato.

---

## 8. Telas

**Referência visual:** [protótipo navegável](https://claude.ai/artifact/RQj3mQaCiEzvFwdKXPSkVc) (código no PR #72, `prototipo/rio-integra/`). Abas: **Operação · Linhas · Operadoras · Planejamento · Avisos**. Visual inspirado no gov.br Design System (azul #071D41 e #1351B4, botões em pílula, foco tracejado), sem logo oficial. Visual claro, mapa com cores de mapa (água, áreas verdes, vias) e a rede GTFS por cima.

**`/gestao` (aba Operação, P0)**
- Cabeçalho: abas, contador de críticos abertos na aba Operação, perfil do gestor. O replay roda sozinho, sem relógio sobre o mapa.
- Mapa (MapLibre): veículos do replay, eventos por gravidade (crítico pulsa) e camadas liga/desliga (Linhas, Ônibus, Eventos, Favelas). Legenda por **gravidade** (crítica, alta, média, baixa).
- **Filtros no canto superior esquerdo do mapa:** camadas (Linhas, Ônibus, Eventos, Favelas), linha (com autocompletar), operadora e gravidade, com o contador "N ônibus · M eventos" e "Limpar filtros". Filtrar uma linha enquadra o traçado e mostra só os ônibus e eventos dela.
- Botão **⤢ abre o mapa em tela cheia** (Esc sai); **⌂ enquadra a cidade**.
- **Clicar num evento** (no mapa ou na fila) abre um **pop-up no próprio mapa**: linha, gravidade, o que aconteceu, horário, alertas, espera a mais, causa provável e primeira ação, com os botões Decidir e Ver linha e, no canto inferior direito, o **ícone de IA** (só o ícone): ao clicar, a análise aparece no próprio pop-up com motivo mais provável, outras possibilidades, recomendação e o que confirmar antes. Sem IA, a resposta é montada pelas regras da seção 6C. O mesmo ícone fica no caso e no detalhe da linha.
- **Clicar numa linha do mapa** abre um painel com: EWT, IR, ônibus agora, espera real × planejada por sentido, P95 do intervalo, **pontos medidos (cobertura)** e os eventos da linha.
- Fila de eventos com busca por linha, filtro por operadora e filtros Operação / Crítica / Alta / **Qualidade do dado** (duplicados e sem traçado ficam fora da fila operacional).
- Detalhe do caso:
    - Evidência e **idade da última evidência** ("há 3 min")
    - **Rastro do agente** (cada ferramenta e o que voltou)
    - Linha do tempo do caso: Detectado → Triado → Decidido → Operadora → Encerrado
    - Diagnóstico, causas e o que falta
    - Card **Por que aconteceu** com hipóteses ranqueadas e **O que fazer** (seção 6C)
    - Recomendação e ação separadas
    - Texto editável
    - Botões **Aprovar / Ajustar / Rejeitar**; depois, **Registrar confirmação da operadora** e **Encerrar**

**`/gestao/linhas` (P0):** tabela de todas as linhas ordenada por EWT, com busca, filtro por operadora e marca de **cobertura baixa**; o painel ao lado é o mesmo do clique no mapa.

**`/gestao/operadoras` (P1):** IR e EWT medianos por operadora, linhas com maior espera e botão "Gerar dossiê". Abaixo, dois cards da seção 9C: **Valor em jogo** (faixa em R$ por operadora) e **Indicadores do contrato que já dá para medir** (km cumprido, faixas abaixo de 60%, frota, desvio e qualidade do dado com o gate). Mostra o **regime** de cada número (IQT do SPPO hoje; IDT do Sistema RIO no contrato novo). **Sem nota 0 a 20**: faltam componentes essenciais (climatização, ocupação, sinistros, infrações). Tudo marcado como **"prévia, não é apuração oficial"**.

**`/gestao/planejamento` (P1):** três visões.
- **Sugestões de replanejamento** (padrão): um card por linha com causa provável, sugestão, impacto estimado (espera antes e depois, efeito na linha doadora, frota nova) e contexto de acesso quando houver.
- **Acesso (contexto):** tabela de favelas por moradores, ponto mais próximo e ônibus/h; detalhe com mini-mapa (contorno, pontos a até 300 m, ligação proposta até um ponto forte) e a conta da alimentadora de micro-ônibus.
- **Conduta e velocidade:** velocidades altas e paradas prolongadas com a leitura pelas regras e a ação.

**Assistente de IA (P1):** ícone fixo no canto. Vê o replay, os eventos, as linhas, as operadoras, o caso aberto e as sugestões; ferramentas `dados_linha`, `listar_eventos`, `dados_operadora`, `sugerir_replanejamento` e `abrir_no_mapa`. Linhas citadas viram atalho para o mapa. Não aprova nem envia nada.

**`/gestao/avisos` (P0):** lista de avisos com linha, **sentido**, validade e estado (ativo / encerrado), e a prévia no celular do passageiro.

**`/passageiro` (P0 mínimo):**
- **Nada para configurar:** o app aprende a rotina (linha, sentido e horário) pelas viagens da pessoa e mostra "Sua rotina"; QR code para baixar.
- Avisos aprovados da linha **e do sentido** chegam sozinhos a quem usa aquela linha naquele horário; aviso encerrado some do app.
- (P1) "chega em X min" do motor validado, com frescor.

**`/whatsapp` (P0 simulador):**
- Coluna "Passageiro": inscrever linha + ponto e receber os avisos aprovados.
- Coluna "Supervisor" (P1): caso crítico com 1/2/3, cada resposta vinculada ao `id_evento`.
- Rótulo fixo "simulação".

**Segurança da demo:**
- Ambiente isolado, sem nenhuma ligação com a operação real.
- Chaves só no servidor.
- Rate limit simples em `/api/triage`.
- Nenhum telefone real armazenado no P0.

---

## 9. Métricas (o que acompanhar e como calcular)

### 9.1 Métrica principal: Excess Wait Time (EWT)
É a métrica que operadores de linhas por frequência usam (Londres e Nova York) para medir **a espera que o passageiro sente**. Cobre falta, buraco e comboio numa conta só.

- **Espera real média** num ponto = Σ h² ÷ (2 × Σ h), onde h são os intervalos reais entre passagens (as passagens já são calculadas por interpolação no traçado).
- **Espera planejada** = intervalo planejado ÷ 2 (GTFS `frequencies`).
- **EWT = espera real − espera planejada**, em minutos, por linha e sentido, agregado pela média dos pontos.
- Calcular nos **3 sábados do histórico + caso principal** para separar o crônico do pontual.
- **Cuidados (crítica C05):** (a) com frequência variável na janela, a espera planejada é Σ h_plan² ÷ (2 × Σ h_plan), não a metade do intervalo médio (5 e 15 min dão 6,25 min, não 5); (b) passagem perdida pelo GPS infla a espera: mostrar **pontos medidos** e não ranquear sentidos com menos de 10 pontos; (c) média simples dos pontos não é média por passageiro (sem demanda); (d) comparar só janelas de mesmo tamanho; (e) a fórmula supõe chegada aleatória de passageiros, o que vale para linhas frequentes, não para quem planeja pela tabela.
- Frase-modelo: "na linha 483, o passageiro esperou em média X min a mais que o planejado, nos 4 sábados medidos".
- **Tarefa M1 (Claude):** `metricas.py` passa a gerar `ewt` por linha e sentido.

### 9.2 Métricas por aba
| Aba | Métrica | Pergunta | Ressalva |
| --- | --- | --- | --- |
| Agora | Eventos de intervalo anormal | Onde falta ônibus agora? | Referência = planejado ou histórico, nunca a mediana da própria janela (dado do futuro) |
| Agora | Comboios | Onde há ônibus grudados? | Exigir intervalo grande atrás |
| Agora | Baixa oferta observada (ativos ÷ planejados) | A linha roda com menos ônibus? | Não prova viagem cancelada |
| Agora | Parado / sem sinal no trajeto | Possível quebra? | Suspeita até confirmação humana |
| Hoje | **EWT por linha** | Quem mais faz o passageiro esperar? | Métrica principal |
| Hoje | Cumprimento: km **no traçado** ÷ km planejado | Quem entregou o contratado? | "A verificar", nunca apuração |
| Hoje | % de linhas abaixo de 80%, por operadora | Onde o fiscal olha primeiro? | Normalizado pelo número de linhas e cruzado com o fornecedor de GPS |
| Hoje | Velocidade anômala | Quem precisa de revisão? | Não é infração |
| Hoje | Qualidade do dado (duplicado, sem traçado) por fornecedor | Posso confiar? | Mostrar antes de qualquer ranking |

### 9.2B Métricas do replanejamento
| Métrica | Cálculo | Ressalva |
| --- | --- | --- |
| Linhas acima do planejado | Espera a mais > 3 min na janela | Sentidos com menos de 10 pontos ficam marcados "leitura incerta" |
| Espera a menos estimada | Média de (espera real − espera real depois) nas linhas com sugestão | Conta de primeira ordem (seção 6D) |
| Ônibus remanejados | Soma de k; frota nova sempre 0 | Só dentro da mesma operadora |
| Linhas com favela de acesso fraco perto | Traçado a até ~450 m do centro de favela com 800+ moradores e acesso fraco | Proxy territorial, não demanda |

### 9.3 Correções de cálculo (autocrítica)
1. **Km com GPS inflado.** Na v1, três operadoras aparecem acima de 100% (Transcarioca 119%, Santa Cruz 112%, Internorte 110%), o que é impossível. A causa provável é contar deslocamento fora da linha (garagem, ruído). **Correção:** somar só o avanço projetado no traçado (afastamento < 60 m) e conferir 3 linhas à mão.
2. **Km planejado** pode ter dupla contagem de calendários de sábado. Conferir antes de publicar.
3. **Ranking:** usar % e não contagem absoluta; comparar só depois da qualidade do dado por fornecedor.
4. **R$:** só como "km a verificar × R$ 3,06". Nunca anualizar nem pôr no pitch como valor devido.
5. **Precisão dos detectores:** rotular uma amostra de 20 a 30 eventos olhando a trajetória e reportar a precisão por tipo (tarefa M2). Essa amostra **não mede recall**; para isso, rotular também janelas sem alerta. Resultado é indicativo, não estável. Número de eventos sem precisão medida não vai para o pitch.
6. **Latência do alerta:** medir do momento em que a condição fica verdadeira até o caso aparecer na tela. Um intervalo anormal só é detectável depois do limiar (≥ 10 min), e isso é dito explicitamente.
7. **Intervalo em aberto (P0):** além do intervalo concluído, alertar quando o tempo desde a última passagem num ponto já passou do limite **e** há veículos da linha transmitindo no trecho. Exemplo: alerta às 10h11 em vez de esperar o próximo ônibus passar às 10h18. Sem veículos transmitindo, vira "sem dado", não "buraco".
8. **Cobertura:** só 2.124 dos 4.102 veículos tiveram ao menos uma chegada reconstruída (21/11). Todo número de linha mostra os pontos medidos; ausência de GPS não é ausência de ônibus.
9. **Tempo de recebimento:** filtrar pelo instante em que o dado chegou, não só pelo horário do GPS, para não usar dado do futuro no replay.
10. **Agrupamento:** juntar alertas por linha, sentido e trecho, com atualização incremental do mesmo evento (sem duplicar quando atravessa a janela de 15 min).
11. **Sem traçado:** 54% na API ao vivo (`shape_id` ausente) e ~22% nos arquivos do evento. São fontes diferentes; não misturar.

### 9.4 Prova de que o produto funciona
| Métrica | Meta | Estado |
| --- | --- | --- |
| Previsão dentro de 2 min | Bater a linha de base | **+26 a +41 p.p.** nos 5 exemplos públicos (64–88% contra 26–47%). Não dizer "2×" |
| CSVs completos | 100% | ✅ 42.480 + 226 |
| Precisão dos detectores (amostra) | Reportar por tipo | Tarefa M2 |
| Tempo da triagem do agente | < 30 s | Medir no app |
| Alarme falso barrado pelo agente | ≥ 1 na demo | Caso do GPS duplicado (mostra uma trajetória, não prova eficácia geral) |
| Capacidade da fila | Triagem em paralelo | 196 eventos altos ou críticos em 70 min = 2,8/min; sequencial a 30 s levaria 98 min. Triar só críticos na hora e o resto em lote |

**Metas do desafio são referência, não resultado:** ETA 90% dentro de ±2 min, alerta em até 2 min, 85% de concordância com o humano. Só dizemos que batemos uma delas se medirmos com protocolo escrito.

### 9.5 Valores provisórios da v1 (sábado A, 10h–11h10, ônibus sem BRT)
Cumprimento 89,4% · 46 de 315 linhas abaixo de 80% · 24 linhas planejadas sem GPS · 1.480 candidatos. **Provisórios** até as correções 1, 2 e 5. Vão ser substituídos pelos valores corrigidos.

### 9.6 No pitch, só três números
1. **EWT** das piores linhas (o que o passageiro sente).
2. **Previsão:** +26 a +41 p.p. sobre a linha de base.
3. **Alarme falso barrado** pelo agente (a IA investiga, não repete o alarme). Não usar "87% menos ruído": redução de contagem não prova redução de trabalho nem de falsos positivos.

---

## 9B. Indicadores do contrato (IDT e IQT) e o que conseguimos medir

**Fontes oficiais** (em `docs/contratos/`):
- [Anexo I.7: Índice de Desempenho de Transporte (IDT)](https://transportes.prefeitura.rio/wp-content/uploads/sites/31/2025/07/ANEXO-I.7-Indice-de-Desempenho-de-Transporte-IDT.pdf), do contrato novo (Sistema RIO). Apurado **por trimestre** e **incide sobre a remuneração** da concessionária. Cada indicador vale 0 (Ótimo), 5, 10, 15 ou 20 (Péssimo).
- [Nota Técnica SMTR 001/2025: IQT do SPPO](https://transportes.prefeitura.rio/wp-content/uploads/sites/31/2025/09/Nota-Tecnica-01_2025-Calculo-e-Metodologia-do-Indice-de-Qualidade-de-Transportes-do-SPPO.pdf), índice de qualidade aplicado às linhas atuais.

| Grupo (peso no IDT) | Indicador oficial | Definição oficial (resumo) | Nossa medida | Status |
| --- | --- | --- | --- | --- |
| Operação e conforto (2) | **Cumprimento de Viagens (ICV)** · coef. 0,2 | Viagens válidas realizadas ÷ programadas | Depende da classificação oficial de viagem válida (apuração SMTR v10); percorrer o traçado não basta | ⚠️ prévia (tarefa M3) |
| Operação e conforto (2) | **Pontualidade de Partida (IPP)** · coef. 0,5 | Partida dentro da tolerância de 50% do intervalo (mín. 5, máx. 15 min), sem antecipação | Exige partidas elegíveis, tolerância e denominador oficiais (incluir partidas não realizadas) | ⚠️ prévia (tarefa M3) |
| Operação e conforto (2) | Viagens Climatizadas (IVC) · coef. 0,3 | Viagens com climatização conforme (sensor de temperatura) | Relatos de "ar não funciona" | ❌ sem sensor; só relato |
| Operação e conforto (2) | Ocupação (IOV) · coef. 0,2 | Lotação das viagens | - | ❌ depende do Jaé |
| Segurança viária (2) | **Infrações de Trânsito (IIT)** · coef. 0,3 | Autuações do CTB ponderadas por 1.000 km | Velocidade anômala como **pista para fiscalização** | ⚠️ não substitui autuação |
| Segurança viária (2) | Sinistros (IST) · coef. 0,7 | Sinistros por km | - | ❌ |
| Satisfação (1) | **Reclamações (IRR)** · coef. 0,4 | Reclamações registradas | Relatos do app e do WhatsApp | ⚠️ dado novo |
| Manutenção (2) | **Km entre Falhas (IQF)** · coef. 0,6 | Falhas que interrompem a operação, informadas pela concessionária e "cruzadas com o monitoramento... com algoritmos que indiquem interrupção de viagem". Falha não reportada leva a "Péssimo" | **Parado: suspeita** + sem sinal no meio do trajeto = falhas a cruzar com o que a concessionária reportou | ⚠️ **insumo**: suspeita não é falha confirmada; o IQF oficial usa falhas confirmadas e km elegível |
| IQT (atual) | **Regularidade (IR)** | Desvio dos intervalos realizados em relação ao planejado, dividido pelo planejado, sem penalizar adiantamento | **Aproximação** (coeficiente de variação nas passagens pelos pontos); falta conferir fórmula e granularidade oficiais | ⚠️ aproximação |

**Regimes diferentes:** o IQT vale para o SPPO atual; o IDT, para o Sistema RIO (contrato novo, por lote). A tela sempre diz de qual regime é o número e não mistura fórmulas.

**Diferença importante:** a SMTR calcula sobre **viagens válidas** apuradas no algoritmo oficial (partidas). Nós calculamos sobre **passagens nos pontos** reconstruídas do GPS. É uma prévia com a mesma lógica, para agir antes do fechamento. Não substitui a apuração.

**Números do sábado A (10h–11h10, ônibus):**

| Medida | Rede | Intersul | Santa Cruz | Transcarioca | Internorte |
| --- | --- | --- | --- | --- | --- |
| **Regularidade IR** (CV mediano, menor é melhor) | 0,085 | 0,062 | 0,062 | 0,099 | **0,166** |
| **EWT mediano** (min a mais de espera) | -0,5 | -1,6 | -0,8 | +0,2 | **+0,3** |

- **32 linhas** com IR acima de 0,5 e **18 linhas** com EWT acima de 5 min.
- Piores: **721** (Internorte, IR 1,11; Vila Cruzeiro espera 15 min com 5 planejados), **917** (IR 1,06), **774** (Transcarioca, IR 1,13), **908** (IR 1,56), **665** e **606**.
- **Suspeitas de falha** para cruzar com o IQF: 23 no sábado A e 34 no sábado B.
- Próximo passo: IR e EWT nos 3 sábados do histórico, para mostrar o que é crônico.

---

## 9C. Indicadores medíveis hoje e valor em jogo (aba Operadoras)

**Sugestão do grupo:** acrescentar os indicadores do contrato que dá para calcular com os dados que já temos. Gerados por `prototipo/rio-integra/scripts/metricas_contrato.py` (GPS do sábado A, 10h às 11h10, e GTFS de sábado).

| Métrica | Contrato | Como medimos | Status |
| --- | --- | --- | --- |
| **Quilometragem (IA)** e **faixas abaixo de 60% (IFPA)** | IQT | Km no traçado (até 60 m dele) contra km programado do GTFS | Prévia na tela |
| **Frota em rua x planejada (T2)** | base do ICV | Ônibus distintos por minuto contra a frota mínima (duração da viagem ÷ intervalo) | Prévia na tela |
| **Desvio de traçado (T4)** | afeta IA | Registros a mais de 60 m do traçado informado | Prévia na tela |
| **Qualidade do dado (gate)** | antes de impugnar | Minutos com registro no período ativo do ônibus e registros sem traçado | Prévia na tela |
| **Pontualidade de partida (IPP)** | IDT, peso 0,5 | Reconstruir a partida de cada viagem no GPS contra as frequências do GTFS | Próximo (falta a tolerância oficial) |
| **Cumprimento de viagens (ICV)** | IDT | Viagens detectadas no GPS contra as programadas | Próximo (a regra de "conforme" não é pública) |
| IOV, IVC, IST, IIT, IRR, IPQ, IVE, IQF | IDT | Sem dado aberto | Marcados como "sem dado" |

**Números do sábado A:**

| | Internorte | Transcarioca | Santa Cruz | Intersul |
| --- | --- | --- | --- | --- |
| Km cumprido (IA) | 68% | 74% | 67% | 50% |
| Linhas abaixo de 60% (IFPA) | 30 de 96 | 9 de 66 | 23 de 100 | 23 de 53 |
| Linhas com frota abaixo de 80% (T2) | 10 de 92 | 2 de 59 | 11 de 95 | 8 de 42 |
| Fora do traçado (T4) | 14,2% | 13,5% | 11,7% | 15,1% |
| Cobertura do GPS (minutos) | 85% | 80% | 85% | 80% |
| Gate da qualidade do dado | atenção | atenção | atenção | atenção |

**Leitura:** nenhuma operadora passa no gate de 90% de cobertura. Por isso todas as medidas servem para **conversa com a concessionária, não para impugnação**. A frota planejada é a mínima, sem tempo de terminal, então a frota em rua costuma passar de 100%; só as linhas abaixo de 80% importam, e isso é **indício a confirmar** (o GPS pode faltar), nunca "frota faltante". O desvio de 12% a 15% inclui garagem, terminal e ruído do GPS.

### Valor em jogo: subsídio por km não comprovado

A remuneração é por km (R$ 3,06). O card mostra uma **faixa**, porque parte do km que "falta" pode ser GPS que não transmitiu.

- **Máximo:** km programado que não aparece no traçado, linha a linha, × R$ 3,06.
- **Ajustado pela cobertura:** desconta o km que pode ser só falha de GPS (km medido ÷ cobertura de minutos da operadora).
- **Mês, ilustrativo:** o ritmo da janela repetido 16 h por dia, 30 dias. Só ordem de grandeza.

| Operadora | Km não comprovado | Na janela (máximo) | Ajustado pela cobertura | Mês, ilustrativo |
| --- | --- | --- | --- | --- |
| Internorte | 4.149 km | R$ 13.374 | R$ 8.046 | R$ 3,3 a 5,5 mi |
| Santa Cruz | 3.387 km | R$ 13.173 | R$ 6.813 | R$ 2,8 a 5,4 mi |
| Transcarioca | 2.096 km | R$ 7.427 | R$ 1.018 | R$ 0,4 a 3,1 mi |
| Intersul | 1.922 km | R$ 6.280 | R$ 4.548 | R$ 1,9 a 2,6 mi |
| **Quatro consórcios** | **11.553 km** | **R$ 40.254** | **R$ 20.425** | **R$ 8,4 a 16,6 mi** |

**Grandes números:** **R$ 20 mil a R$ 40 mil em jogo em 1h10 de sábado** (R$ 17,5 mil a R$ 34,5 mil por hora de operação). Na Transcarioca, o valor cai de R$ 7,4 mil para R$ 1,0 mil depois do ajuste: quase todo o km "faltando" pode ser GPS, e não ônibus parado. É por isso que o produto mostra a qualidade do dado **antes** de cobrar.

**Guardas:** o card diz "estimativa para conversa, não é glosa". Antes de virar desconto, exige cobertura acima de 90% e a apuração oficial da SMTR. Não usar a projeção mensal como número de contrato: há só um sábado de base e nenhum dia útil.

---

## 10. Arquitetura

```
pipeline/ (Python, offline)                 app/ (Next.js 15, App Router, TS, na Vercel)
 eta.py      → entregas/previsoes-*.csv      /gestao  /gestao/hoje  /passageiro  /whatsapp
 eventos.py  → data/eventos-*.json  ───────► lib/data.ts  (lê os JSON, filtra por relógio)
 metricas.py → data/metricas-*.json          lib/tools.ts (ferramentas do agente)
 replay.py   → data/replay-*.json            lib/agent.ts (@anthropic-ai/sdk, tool use, zod)
                                             app/api/{triage,decision,subscribe,export}/route.ts
                                             Neon Postgres (sessions, triage, decisions, ...)
```
- **Sem cron no caminho crítico** (o plano Hobby da Vercel não roda cron por minuto, C15). Ao vivo é P2.
- **Testar a chave e o ID do modelo Claude agora**, com uma chamada mínima, antes de construir o agente.
- Medir e mostrar a latência da triagem (ms) no rastro.

---

## 11. Plano de trabalho em paralelo (PRs)

| Frente | Dono | Entrega | Até | Depende de |
| --- | --- | --- | --- | --- |
| **A** ETA e CSVs | Claude | ✅ CSVs; A1 `docs/benchmark.md` | 12h30 | - |
| **M** Métricas | Claude | ✅ M1 EWT + IR + km no traçado · M2 precisão dos detectores · M3 prévias ICV/IPP · M4 histórico dos 3 sábados | 14h30 | B1 |
| **B** Pipeline | Claude | B1 eventos + rótulos · B2 `replay-sabA.json` · B3 desvio | 12h45 / 13h15 / 14h30 | - |
| **C** Agente e decisões | Dev + Claude | `lib/tools.ts`, `lib/agent.ts`, `/api/triage`, `/api/decision`, export | 13h45 | B1 |
| **D** UI e deploy | Dev | Esqueleto + deploy (12h30), `/gestao` com relógio e fila (13h15), detalhe do caso (13h45) | 13h45 | B1 |
| **E** Comunicação simulada | Dev + Associate | `/passageiro` + `/whatsapp` lendo `messages` | 15h00 | C |
| **F** Testes e README | Associate + Miguel | Roteiro do jurado testado por quem não codou; README; vídeo de 60 s | 17h15 | todos |

**Envio parcial nº 1 (13h45):** deploy com replay, fila e triagem. **Nº 2 (16h15):** fluxo P0 completo + aba Hoje.

**Testes mínimos (frente F):**

| Teste | Resultado esperado |
| --- | --- |
| `python scripts/valida_csv.py` | 0 faltando, 0 duplicado, cabeçalho exato |
| Triagem de um evento de intervalo anormal (483) | `avisar` + evidência com IDs |
| Triagem de um `duplicado` | `nao_avisar`, causa "qualidade do dado" |
| Ferramenta derrubada / timeout | Tela mostra "triagem indisponível" |
| Decidir 2× o mesmo caso | Segunda tentativa bloqueada (unique) |
| Rejeitar um caso | Nenhuma mensagem em `messages` |
| Duas abas = duas sessões | Decisões não se misturam |
| Export | Cabeçalhos iguais aos modelos oficiais |
| Intervalo em aberto | Alerta antes da passagem do próximo ônibus |
| Linha sem GPS no trecho | "Sem dado", não "intervalo anormal" |
| Aviso encerrado | Some do app do passageiro e do WhatsApp |
| Aviso de um sentido | Não chega a quem segue o outro sentido |
| Aprovar e cair antes de publicar | Estado fica "aprovado, não publicado", sem mensagem órfã |

---

## 12. README (obrigatório)

Precisa ter:
- Time, integrantes e trilha
- Problema e posicionamento (complementar ao COM Rio)
- Arquitetura (regras detectam, Claude investiga, humano decide)
- **O que veio pronto** (projeção adaptada de `chegadas_observadas.py`, dados do evento, bibliotecas)
- Benchmark com o protocolo
- Roteiro do jurado
- Limitações honestas (seções 5, 6 e 9)
- Links para os CSVs

## 13. Riscos

| Risco | Mitigação |
| --- | --- |
| Escopo grande demais | Gate das 15h; P1/P2 só depois do P0 no ar |
| Alarme falso / acusação injusta | Rótulos de suspeita e anomalia; o agente checa a qualidade do GPS; nada sem humano |
| Claude fora do ar ou chave errada | Testar agora; estado "triagem indisponível" explícito |
| Jurados se atrapalhando | Sessão por jurado |
| Número de R$ mal interpretado | Rótulo "estimativa" sempre; km a verificar × subsídio **não** é glosa nem economia |
| Fila vira sobrecarga | Triagem em paralelo, só críticos na hora, resto em lote |
| GPS ausente vira falso buraco | Cobertura ao lado do número; "sem dado" separado de "buraco" |
| Concorrência subestimada | Swiftly, Optibus e CAD/AVL já fazem partes do fluxo; posicionar como camada de investigação e contrato, sem dizer que ninguém faz |
| Demo favorece o sistema | Mostrar também um caso em que o agente erra ou se abstém |
| Causa provável lida como certeza | Nível explícito (provável, possível, descartada), evidência ao lado e "confirmar com o COR/operadora" |
| Sugestão de replanejamento tirada de um só dia | Selo "para estudo"; repetir em outros dias antes de decidir; mostrar o efeito na linha doadora |
| Velocidade virar multa | Sempre "possível"; unidade não certificada e limite do trecho não integrado (catálogo C07) |
| Favela virar estatística de impacto | Proxy de acesso com fonte e ano; nunca "pessoas afetadas" (catálogo C03, C08) |

## 14. Pitch (6 min)

1. **Dor** (Medina) + **contrato**: o CCO tem que monitorar, fiscalizar e avisar a tempo, e paga R$ 3,06/km.
2. **O que já existe:** o COM Rio monitora. **O Rio Integra soma investigação com evidência, prévia do contrato e aviso só para quem é afetado.**
3. **Demo ao vivo:** evento na 483 → pop-up no mapa → **por que aconteceu** → decisão → passageiro avisado sem configurar nada → export. Depois, o caso duplicado que o agente **não** deixa virar alarme.
4. **Do caso à rede:** aba Planejamento: nas linhas críticas, a espera a mais cai **de 4 para 2 min (−50%)**, cerca de **2 min por viagem** e **≈ 16 h por ano** para quem usa a linha todo dia, **sem ônibus novo**. Exemplo: remanejar 1 ônibus da 324 para a 721, mostrando o efeito na doadora.
5. **Dinheiro na mesa:** aba Operadoras: **R$ 20 mil a R$ 40 mil de subsídio por km que o GPS não comprova, em 1h10 de sábado**. Mostrar a Transcarioca, onde o valor cai de R$ 7,4 mil para R$ 1 mil quando descontamos a falha de GPS: o produto não cobra sem dado confiável.
6. **Prova técnica:** EWT das piores linhas; previsão +26 a +41 p.p. sobre a linha de base nos exemplos; CSVs completos.
7. **Escala:** mesma arquitetura para BRT, VLT e relatos. Com Jaé e câmeras (P3), entram demanda, lotação e ar-condicionado.
8. **Modelo:** B2G/B2B. Licença para prefeitura e operadoras, sem cobrar o passageiro. Ainda sem cliente: o pedido é um piloto com o CCO.

---

## 15. Business case

### O problema em números oficiais
- A Prefeitura paga **R$ 3,06 por km** de subsídio, cerca de **R$ 931 milhões em 2026** (Nota Técnica SMTR 01/2025).
- No contrato novo, o **IDT incide sobre a remuneração** da concessionária, mas é apurado **por trimestre**. O gestor descobre o problema meses depois.
- O contrato **obriga** o CCO RIO a monitorar em tempo real, fiscalizar, gerir indicadores e avisar o usuário (seção 1B).
- O sistema está em transição: das concessões de 2010 para o **Sistema RIO em 34 lotes até 2028**, com o CCO RIO sendo montado agora.

### O que o Rio Integra muda
| Hoje (contrato) | Com o Rio Integra |
| --- | --- |
| Indicador apurado por trimestre | **Prévia diária e alerta em tempo real** do mesmo indicador |
| Falha mecânica depende do relato da concessionária | **Falha suspeita detectada pelo GPS** e cruzada com o que foi reportado (IQF) |
| Gestor olha alarmes brutos | 1.480 alertas viram 594 eventos agrupados, dos quais 196 críticos ou altos. **Redução de contagem, não de trabalho comprovada**; o piloto mede o trabalho |
| Aviso genérico ao usuário | Aviso só para quem é afetado, aprovado pelo gestor |

### Evidência já medida (sábado A, 70 min)
- A Internorte tem **regularidade 2,7 vezes pior** que Intersul e Santa Cruz (IR 0,166 contra 0,062).
- **18 linhas** fazem o passageiro esperar mais de 5 min além do prometido. Na 721, 15 min contra 5.
- **23 suspeitas de falha** no meio do trajeto em 70 min, para cruzar com os relatos da concessionária.

### Para quem e como cobrar (hipóteses a validar)
| Cliente | Dor | Proposta | Modelo |
| --- | --- | --- | --- |
| **SMTR / CCO RIO** (B2G) | Fiscalizar 34 lotes com equipe limitada | Prévia dos indicadores + agente de alertas + dossiê | Licença por lote por ano |
| **Concessionárias** (B2B) | Saber a própria nota do IDT antes do trimestre fechar (ela mexe na receita) | Mesmo painel, na visão da operadora | Assinatura por frota |
| **Provedor de ITS do contrato** | Entregar inteligência sobre o dado que já coleta | Módulo embarcado | Licenciamento |

Ainda não temos cliente, preço validado nem contrato. **O pedido é um piloto** com o CCO RIO em 1 lote.

### Como medir o sucesso do piloto
1. **Antecipação:** dias entre o alerta do Rio Integra e a apuração oficial do mesmo problema.
2. **Concordância:** % das prévias de IR, ICV e IPP que batem com a apuração oficial do trimestre.
3. **Falhas não reportadas** encontradas no cruzamento com o IQF.
4. **Ruído:** quantos eventos por turno o gestor precisa olhar, e quantos % são aceitos.
5. **Passageiro:** queda do EWT nas linhas acompanhadas (com o dado de demanda do Jaé, minutos de espera evitados).

### Riscos do business case
- A SMTR pode já ter ferramenta interna para parte disso (COM Rio, pipelines de apuração). Posicionamento: **camada de agente e prévia**, que se integra ao que já existe.
- A prévia pode divergir da apuração oficial (passagens vs viagens válidas). Mitigação: medir a concordância no piloto.
- O acesso a dados restritos (autuações, Jaé, sensores) depende de convênio.
- O subsídio total (R$ 931 mi) **não é o mercado endereçável** nem a economia possível. Sem linha de base de produtividade, o retorno do piloto ainda não está demonstrado.
- SMTR, concessionárias e fornecedores de ITS têm incentivos e processos de compra diferentes; validar um comprador por vez.

---

## 16. Referências internacionais (quem já faz e onde ver ao vivo)

### Quem já liga GPS + indicador + contrato
| Onde | O que é | O que aproveitamos | Links |
| --- | --- | --- | --- |
| Londres (TfL) | Quality Incentive Contracts: meta de EWT por linha, bônus ou desconto à operadora; GPS de toda a frota (iBus) mede; ranking público de operadoras | Prova de que EWT + contrato + GPS funciona; formato do ranking | [Ranking de operadoras](https://tfl.gov.uk/corporate/publications-and-reports/bus-operator-league-tables) · [Como o QSI é calculado](https://foi.tfl.gov.uk/FOI-0143-2122/QSI%20Statistics%20Explained%20v2.0%2009.12.13.pdf) · [London Assembly](https://london.gov.uk/media/77533/download) |
| Singapura (LTA) | Bus Service Reliability Framework, inspirado em Londres: incentivo ou multa por variação de EWT; 17 de 22 linhas do piloto reduziram o EWT | Argumento de impacto (menos comboio) | [LTA](https://www.lta.gov.sg/content/ltagov/en/newsroom/2019/3/3/bus-service-reliability-framework-to-improve-service-level.html) · [Estudo acadêmico](https://eprints.whiterose.ac.uk/id/eprint/106500/) · [Resumo](https://landtransportguru.net/bus-service-reliability-framework/) |
| Santiago (Red Movilidad) | Cumprimento de frequência e regularidade por GPS; "fator de pagamento" ajusta o subsídio mensal; regra para eventos externos | Caso latino-americano com subsídio e concessão, como o Rio | [Manual DTPM](https://dtpr.gob.cl/PDF/PA/Exogenos/ManualEEX_V3.pdf) · [Balanço 2022](https://www.infraestructurapublica.cl/?p=67359) |
| Nova York (MTA) | Wait Assessment e "tempo extra no ponto" (parente do EWT) publicados em dados abertos | Como comunicar a métrica em minutos | [Dados abertos](https://catalog.data.gov/dataset/mta-bus-wait-assessment-beginning-2025) · [Perfis de linha do Comptroller](https://comptroller.nyc.gov/reports/bus-route-profiles/) · [Crítica da TransitCenter](https://transitcenter.org/memo-to-mta-board-youre-measuring-performance-wrong/) |
| Swiftly (software para agências nos EUA) | Live Operations (adiantados, sumidos, em comboio), GPS Playback, Headway Insights, Rider Alerts | Referência de produto mais próxima do nosso | [Operações](https://www.goswift.ly/operations-solutions) · [Módulo de intervalos](https://www.goswift.ly/blog/think-like-your-riders-introducing-the-swiftly-headways-module) · [Ajustes de serviço](https://www.goswift.ly/blog/introducing-service-adjustments) |

**Nosso diferencial:** essas ferramentas mostram o dado. Não encontramos nenhuma com um **agente que investiga o caso, cita a cláusula do contrato e redige o aviso** para o gestor aprovar.

### Alternativas ao Swiftly (para comparar)
| Produto | Tipo | O que tem de parecido com o Rio Integra | O que não tem | Link |
| --- | --- | --- | --- | --- |
| **Swiftly** (EUA) | Operação em tempo real para agências | Adesão ao intervalo por veículo e ponto, comboio, sumidos, GPS Playback, histórico, aviso ao passageiro. Roda em Android comum, sem hardware próprio | Contrato e indicadores de concessão; agente que investiga | [Operações](https://www.goswift.ly/operations-solutions) · [GPS Playback](https://swiftly.zendesk.com/hc/en-us/articles/360018793432) |
| **Optibus** (Israel) | Planejamento e operação do dia | Linha do tempo (Gantt) com alertas, métricas na própria tela, troca de motorista e aviso direto no app do motorista. Já tem um "Optibus Agent" que sugere motorista para escala descoberta | Foco é escala e motorista, não intervalo e contrato | [Operações](https://optibus.com/product/operations/) |
| **Hitachi Mobility (ex-Clever Devices)** (EUA) | CAD/AVL embarcado + escala | Monitoramento da frota pelo GPS de bordo, sistema clássico de CCO | Exige hardware próprio; é o "sistema grande" que a SMTR já compra de fornecedor de ITS | [Site](https://www.hitachimms.com/) |
| **Trapeze / INIT** (Canadá, Alemanha) | CAD/AVL e escala para grandes agências | Mesmo papel do anterior | Idem | [Comparativo de alternativas](https://www.cbinsights.com/company/swiftly/alternatives-competitors) |
| **TransitMatters Data Dashboard** (Boston, ONG) | Painel público com dado aberto | Intervalo entre ônibus, tempo de viagem, comboio por linha e dia | Não é operação em tempo real | [Painel de ônibus](https://dashboard.transitmatters.org/bus) |
| **Olho Vivo SPTrans** (São Paulo) | Monitoramento público da frota | Mapa ao vivo da linha, previsão no ponto, velocidade nos corredores. **Referência brasileira de "ver ao vivo"** | Não tem visão de gestor nem contrato | [Olho Vivo](https://olhovivo.sptrans.com.br) |
| **Transit app / Moovit** | App do passageiro | Card de aviso por linha e previsão | Não é ferramenta do gestor | [Comparativo](https://www.trustradius.com/compare-products/optibus-vs-swiftly) |

**Leitura:** Swiftly é o mais próximo na visão de operação; Optibus já fala em "agente", mas para escala de motorista. Os sistemas grandes (Hitachi, Trapeze, INIT) são o CAD/AVL que o fornecedor de ITS entrega. **Nenhum liga o alerta ao indicador do contrato (IDT/IQT) com um agente que investiga e redige o aviso.** É aí que o Rio Integra entra, como camada em cima do dado que já existe.

### Para ver funcionando hoje (abrir e navegar)
| Produto | Acesso | O que olhar |
| --- | --- | --- |
| [TransitMatters Data Dashboard](https://dashboard.transitmatters.org) (Boston) | Público, interativo | Aba de ônibus: intervalos entre ônibus, comboios, tempo de viagem por hora. **Melhor referência visual aberta para a nossa evidência de evento** ([anúncio](https://transitmatters.info/blog/datadashboard3)) |
| [Scorecard de São Francisco (Muni)](https://sfgov.org/scorecards/index.aspx?page=5463) | Público | Viagens com buraco de serviço e % de chegadas bem espaçadas ([história de dados](https://www.sf.gov/resource--2024--transit-and-street-safety-scorecard/percentage-of-evenly-spaced-muni-arrivals/)) |
| [Ranking de operadoras da TfL](https://tfl.gov.uk/corporate/publications-and-reports/bus-operator-league-tables) | Público (PDF) | Formato da nossa aba Contrato |
| [Painel da MTA](https://metrics.mta.info) | Público (a conferir) | Indicadores por linha e por período |
| [Swiftly: GPS Playback](https://swiftly.zendesk.com/hc/en-us/articles/360018793432) | Central de ajuda pública com descrição e imagens; produto só com demonstração comercial | Controles de replay (play, busca por veículo) |
| [Olho Vivo SPTrans](https://olhovivo.sptrans.com.br) | Público, ao vivo | Mapa da linha com os ônibus, previsão no ponto |
| Apps Transit e Moovit | Grátis no celular (conferir cobertura do Rio) | Card de aviso ao passageiro: linha, trecho, validade |

### Padrões de tela para o dev
1. **Diagrama "escada":** uma linha vertical com os pontos e os ônibus como bolinhas. Comboio = bolinhas grudadas; buraco = espaço vazio. É a forma mais clara de mostrar intervalo anormal.
2. **Fila de problemas por linha**, com cor por gravidade (aba Agora).
3. **Ranking de operadoras** com seta de tendência (aba Contrato).
4. **Faixa de intervalos:** cada passagem marcada no tempo, verde dentro do planejado, vermelha quando é buraco (evidência do evento).
5. **Replay com controle de tempo** sobre o mapa.
6. **Card de aviso** com linha, trecho afetado, validade e texto.

---

## 17. Respostas às críticas (rodadas 5 e 6)

| Crítica | O que muda na v10 | O que continua aberto |
| --- | --- | --- |
| C01 Problema e posicionamento | Dores marcadas como não quantificadas; dado diferente por dor; COM Rio sem caricatura; nota sobre apurações intermediárias | Entrevistar o CCO sobre a lacuna real |
| C02 Utilidade para o gestor | Capacidade da fila explícita; ciclo aprovar → operadora confirma → encerrar; "segurar veículo" vira opção a avaliar | Medir o trabalho humano economizado no piloto |
| C03 Dados e confiabilidade | Cobertura ao lado de todo número; "sem dado" separado de "buraco"; filtro por tempo de recebimento | Unidade da velocidade; relógios e reenvios |
| C04 Detectores | Intervalo em aberto no P0; agrupamento incremental; amostra não mede recall | Avaliação de precisão e recall por tipo |
| C05 Métricas | Espera planejada com frequência variável; mínimo de 10 pontos; janelas iguais; ETA ≠ meta oficial | EWT ponderado por demanda (precisa do Jaé) |
| C06 Agente | Diagnóstico com hipótese e "falta confirmar"; sem confiança do modelo na tela; zod não prova verdade | Comparar agente contra regras com as mesmas evidências |
| C07 Contrato | Regime IQT × IDT explícito; IR "aproximação"; IQF "insumo"; ICV e IPP "a construir"; sem nota 0 a 20 | Reconciliar com a apuração SMTR v10 e as erratas por lote |
| C08 Concorrência | Swiftly, Optibus, CAD/AVL reconhecidos (seção 16); sem "ninguém faz" | Comparativo de custo e integração |
| C09 Passageiro | Aviso por linha e sentido, com validade e encerramento | Entrega real, consentimento e minutos evitados |
| C10 Comercial | Subsídio não é mercado; piloto não é viabilidade | Cliente, preço e compromisso de piloto |
| C11 Técnico | Teste de estado "aprovado, não publicado"; replay ≠ operação ao vivo | Ingestão contínua com alerta em até 2 min |
| C12 Hackathon | Um fluxo completo + um caso de erro na demo; CSVs são opcionais no enunciado, produto e README obrigatórios | Teste de um jurado independente no ambiente publicado |

---

## 18. Alinhamento com o catálogo de capacidades v1 (dev)

O catálogo do laboratório (`mobi-1565`) define estados de maturidade (B backend histórico, L laboratório, E experimental, C condicionado, N não demonstrado). O protótipo e este PRD seguem estes limites:

| Funcionalidade | Capacidade | Estado no catálogo | Como aparece |
| --- | --- | --- | --- |
| Fila de eventos e caso | C05 candidatos | B retrospectivo; E alertas | "Candidato para revisão", nunca violação; nada vira aviso sem humano |
| EWT e espera por sentido | C01, C02 | B histórico; EWT exploratório | Cobertura ao lado; mínimo de 10 pontos |
| Causa provável (6C) | C05 + T04 abstenção | E | Hipóteses com nível e evidência; não afirma acidente, pane nem frota faltante |
| Conduta e velocidade | C07 | L anomalia; C segurança | "Velocidade acima do padrão", sempre possível; não autuável |
| Replanejamento (6D) | C01, C03 | B ranking; L territorial | Estimativa para estudo; repetir em outros dias |
| Contexto de acesso | C08 proxy | C demanda; L proxy de oferta | Proxy de acesso; sem "pessoas afetadas" |
| Avisos ao passageiro e assistente | C05 gate | Gate não atendido | Simulação no protótipo; em produção, só após revisão com rótulos independentes |
| Prévia do contrato | C06 | C financeiro | Sem valor financeiro, multa ou economia |

**Ponto em aberto para o time:** o catálogo pede para não anunciar avisos ao público nem agentes autônomos antes do gate de revisão. No pitch, avisos e assistente entram como **direção do produto com aprovação humana**, demonstrados em simulação.
