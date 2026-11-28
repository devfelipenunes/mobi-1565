# Chat do gestor — contrato (branch `feature/cco-chat`)

Chat que responde o gestor sobre linhas, episódios e operadoras, usando **somente** os dados históricos já presentes no repositório (replay de 7, 14 e 21/11/2026, 10h–11h30; oficiais de agosto). Sem login, sem persistência no servidor: o histórico da conversa vive no navegador.

## Fluxo
navegador → `POST /api/cco/chat` (Next.js, BFF) → `POST /v1/operations/chat` (FastAPI) → LLM (API compatível com OpenAI; padrão DeepSeek) → ferramentas Python que leem os mesmos módulos dos painéis.

## Requisição (`POST /v1/operations/chat`)
```json
{"messages":[{"role":"user","content":"A linha 721 piorou?"}],
 "context":{"line":"721","day":"2026-11-21","direction":"0","episode_id":null}}
```
- `messages`: 1–12 itens, `role` ∈ `user|assistant`, `content` ≤ 2000 caracteres. O último deve ser `user`.
- `context` (opcional): o que o gestor tem aberto na tela. Todos os campos opcionais. `line` ≤ 32 caracteres, `day` ∈ `2026-11-07|14|21`, `direction` ∈ `0|1`, `episode_id` = 24 hex.

## Resposta (200)
```json
{"answer":"texto em markdown simples",
 "mode":"llm" | "local",
 "model":"deepseek-chat" | null,
 "tools_used":[{"name":"line_profile","args":{"line":"721"}}],
 "actions":[{"type":"open_line","line":"721"}],
 "notice":"mensagem opcional, ex.: IA indisponível, resposta montada pelos dados"}
```
- `mode:"local"` = sem chave/modelo ou falha do modelo; a resposta vem de regras determinísticas.
- `actions`: pedidos de navegação para o front (`open_line`). O servidor nunca altera nada.
- Erros: `400` entrada inválida, `502` falha inesperada. O BFF devolve `{state:"invalid_filter"|"unavailable"}`.

## Ferramentas (somente leitura)
| nome | argumentos | fonte |
|---|---|---|
| `line_profile` | `line` | `/v1/operations/line-profile` |
| `list_rankings` | `day?`, `direction?`, `line?`, `limit?` | ranking nominal (intervalos longos), ≥ 20 intervalos elegíveis |
| `list_episodes` | `day?`, `line?`, `direction?`, `limit?` | episódios nominais |
| `episode_guidance` | `id` | `/v1/operations/episode-guidance` |
| `review_guidance` | `id` (candidato) | `/v1/operations/review-guidance` |
| `planning_profile` | `line`, `day`, `direction` | `/v1/operations/planning-profile` |
| `operator_summary` | — | `/v1/operations/operator-summary` (oficial, agosto, não comparável a novembro) |
| `open_line` | `line` | gera uma `action` |

## Regras do assistente (prompt de sistema)
1. Português do Brasil, simples, respostas curtas; "linha 721" para citar linha.
2. Só números vindos das ferramentas, sempre com unidade; se não houver dado, dizer.
3. Candidatos e episódios são **indícios a verificar**, nunca ocorrência confirmada, infração, multa ou causa provada.
4. Não há dado ao vivo: tudo é histórico de 3 sábados.
5. Não aprova, não envia aviso, não decide: quem decide é o gestor. Terminar com o próximo passo de verificação quando fizer sentido.

## Configuração (variáveis de ambiente, nunca no código)
`LLM_API_KEY` (ou `DEEPSEEK_API_KEY`), `LLM_BASE_URL` (padrão `https://api.deepseek.com`), `LLM_MODEL` (padrão `deepseek-chat`). O backend lê também `.env` na raiz do repositório e em `apps/api/`. Sem chave: modo `local`.

## Fora do escopo
Autenticação, histórico persistente, dados ao vivo, streaming (fica para depois), envio de avisos.
