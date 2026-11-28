# Entregas opcionais do desafio (mobilidade, Nível 1)

| Arquivo | Pedidos | Em branco |
| --- | --- | --- |
| `previsoes-caso-principal.csv` | 42.480 | 0 |
| `previsoes-caso-adicional.csv` | 226 | 0 |

## Como foi feito
`previsao/prever.py`, em Python puro (sem dependências):
1. Última posição do veículo disponível em `feita_em`, com a regra de corte do desafio (`datetime` e `minuto_utc` anteriores a `feita_em`).
2. Distância ao longo da cadeia de pontos pedidos, que vêm na ordem do trajeto: posição → ponto 1 → ponto 2 → …
3. Velocidade: 30% a do próprio veículo nos últimos 10 min e 70% a mediana da linha no mesmo instante, entre 6 e 35 km/h.
4. Chegada = último registro + 0,7 × distância / velocidade + 15 s por ponto à frente.
5. Sem posição recente, regra de bolso de 1,3 min por ponto. Nenhum pedido fica em branco.

## Calibração e resultado relatado no PR #83 (não independente)
Os três parâmetros foram escolhidos em `previsao/calibrar.py` sobre os 5 exemplos com saída conhecida (linhas 629, 557, 483, 867 e 863): **68,6% dentro de 2 min** em 4.195 pedidos com resposta. Referências do desafio nesses exemplos: linha de base entre 26% e 47%; no caso principal, linha de base 41,4% e regra de bolso 46,0%. Os exemplos foram utilizados para selecionar os parâmetros; o número não representa desempenho fora da amostra. A nota dos casos oficiais só os jurados medem. Não usamos a API ao vivo nem tentamos descobrir as datas reais.

## Reproduzir
```bash
D=caminho/para/builders-day-rio/mobilidade
python3 entregas/previsao/prever.py --gps $D/caso-principal/gps-sabado-a.jsonl.xz $D/caso-principal/gps-sabado-b.jsonl.xz \
  --gtfs $D/referencias/gtfs_schedule.zip --pedidos $D/caso-principal/pedidos-de-previsao.csv --saida entregas/previsoes-caso-principal.csv
python3 entregas/previsao/prever.py --gps $D/caso-adicional/gps.jsonl.gz \
  --gtfs $D/referencias/gtfs_schedule.zip --pedidos $D/caso-adicional/pedidos-de-previsao.csv --saida entregas/previsoes-caso-adicional.csv
python3 entregas/previsao/calibrar.py entregas/previsao $D
```
