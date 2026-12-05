# Observabilidade do portfólio

Todo projeto é medido, e não só o que tem API. Serviço tem requisição; pipeline
e modelo têm execução.

## O que cada projeto emite

| Projeto | Comando medido | Log JSON | Métricas |
| --- | --- | --- | --- |
| P1 | `executar` | id da execução em toda linha | linhas lidas, gravadas e rejeitadas por motivo |
| P2 | `fechar` | idem | linhas lidas e rejeitadas por data e valor |
| P3 | `rodar` | idem | linhas devolvidas |
| P4 | `construir` | idem | nós e avisos do dbt |
| P5 | `treinar`, `monitorar` e a API | idem; a API ainda leva `trace_id` | linhas de treino, validação e teste; variáveis em alerta de drift; API com RED e prioridade |
| P6 | `analisar` | idem | pessoas no experimento |
| P7 | `analisar` | idem | linhas lidas e horas da série |
| P8 | `analisar` | idem | respondentes |
| P9 | cada asset (`carteira_cobranca`, `modelo_propensao`, `warehouse_ecommerce`) | idem; o Dagster guarda também os metadados de cada materialização | linhas de modelagem e nós do dbt |
| P10 | `avaliar` | idem; a pergunta nunca vai para o log | trechos indexados |
| P11 | `demonstrar`, `rodar` | idem; o log de evidência leva o id do item e o motivo, nunca o valor | itens por estado (feito, erro de negócio, erro de sistema) |

Toda execução grava, na pasta `PIPELINE_METRICAS_DIR` (padrão `metricas/`):

- `<projeto>_<etapa>.prom`: duração, linhas por tipo, rejeitadas por motivo e o
  fim da última execução com o status;
- `<projeto>_<etapa>_sucesso.prom`: o fim do último **sucesso**, num arquivo à
  parte para a falha seguinte não apagar essa data.

O módulo é `biblioteca-comum/src/shared/execucao.py`. Log em JSON com
`LOG_JSON=1`.

## Subir localmente

```bash
uv run python -m propensao chave        # dentro de p5-propensao-pagamento
# copiar o hash para .env como PROPENSAO_CHAVES_SHA256=...
docker compose --profile observabilidade up -d --build
# Prometheus em http://localhost:9090 (regras em Status > Rules)
```

## Alertas

Regras em [`regras/`](regras/), checadas e testadas no CI com
`promtool test rules teste-regras.yml`.

### Pipeline não rodou

`time() - pipeline_ultimo_sucesso_timestamp_segundos > 26h`. É o alerta mais
importante de dados: pipeline parado não dá erro, só deixa o painel com número
velho.

1. Ver se a execução começou (log com `execução iniciada` do projeto).
2. Se não começou, é o agendador: o cron ou o orquestrador parou.
3. Se começou e não terminou, ver o último log com o id da execução.

### Pipeline falhou

A última execução tem status `falha` e é mais nova que o último sucesso.

1. Filtrar o log pelo id da execução: a linha `execução falhou` traz duração e
   contagens até o ponto da falha.
2. Rodar de novo só depois de entender a causa: as camadas são idempotentes, e
   repetir não duplica.

### Rejeição alta

Mais de 5% das linhas lidas rejeitadas. Quase sempre é a origem que mudou
(coluna nova, formato de data, domínio novo). Ver o motivo com mais linhas em
`pipeline_linhas_rejeitadas` e conversar com quem produz o dado antes de afrouxar
a regra.

## SLO da API

Ver [`p5-propensao-pagamento/docs/operacao.md`](../p5-propensao-pagamento/docs/operacao.md).
