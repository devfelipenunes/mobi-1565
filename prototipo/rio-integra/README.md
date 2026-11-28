# Rio Integra: protótipo do CCO

Protótipo navegável da ferramenta do CCO para a gestão do contrato de ônibus (Desafio 10, SMTR). É um protótipo e não um sistema oficial da Prefeitura.

- Versão ao vivo (com o chat de IA): https://claude.ai/artifact/RQj3mQaCiEzvFwdKXPSkVc
- PRD: [docs/PRD-RioIntegra-v10.md](../../docs/PRD-RioIntegra-v10.md)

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

## O que está simulado

- A triagem do agente, ou seja, os passos de "O que o agente encontrou", é simulada a partir dos dados do evento.
- Os avisos ao passageiro e o WhatsApp do gestor são simulações. Nenhuma mensagem é enviada.
- O número de pessoas avisadas é uma estimativa simulada.
- Os indicadores (IR e EWT) são uma prévia aproximada, não a apuração oficial do IQT.

## Chat de IA

O chat usa a capacidade `sample` do Artifact do claude.ai e só responde com IA dentro do link do Artifact. Fora dele, por exemplo em localhost, o chat responde só com os números da página e avisa isso.

Para levar a IA ao app de produção, as funções `contexto()`, `REGRAS` e `TOOLS` (`dados_linha`, `listar_eventos`, `dados_operadora` e `abrir_no_mapa`) servem de especificação. Basta trocar `claude.use("sample")` por uma rota da API que chame o modelo com o mesmo prompt e as mesmas ferramentas.

## Fontes e créditos

- GPS e GTFS: dados abertos da mobilidade do Rio, sábado A.
- Mapa: © colaboradores do OpenStreetMap (ODbL). Malhas do IBGE.
- O visual é inspirado no gov.br Design System. A Raleway substitui a Rawline.
