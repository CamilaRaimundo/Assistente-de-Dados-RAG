# Portfólio de BI e ciência de dados

Onze projetos, do SQL ao modelo em produção na nuvem, cada um com teste, guia
de estudo e os números que ele mediu de verdade. Seis na trilha de BI, cinco
na de ciência de dados, e um site que mostra tudo sem número digitado à mão.

Camila Pereira Raimundo. [LinkedIn](https://www.linkedin.com/in/camila-pereira-raimundo)

## Os projetos

### Trilha de BI

| | Projeto | Pergunta | Dado | Destaque medido |
| --- | --- | --- | --- | --- |
| P1 | [MIS de recuperação de crédito](p1-mis-recuperacao-credito) | quanto a carteira recupera e onde o funil perde gente | simulado | Power BI em PBIP com RLS; 18,0% recuperado em 90 dias |
| P2 | [Relatório gerencial em Excel](p2-relatorio-gerencial-excel) | como fechar o mês quando cada arquivo chega de um jeito | simulado | Power Query conferido contra referência em Python |
| P3 | [SQL analítico na Olist](p3-sql-analitico-ecommerce) | o que o SQL responde e quando índice ajuda | simulado | 25 consultas; índice 25,2x mais rápido na consulta pontual, nada nas de agregação |
| P4 | [Analytics engineering com dbt](p4-analytics-engineering-dbt) | como virar SQL em warehouse confiável | simulado | 92 nós do dbt, contrato, incremental e SCD2 |
| P9 | [Orquestração com Dagster](p9-orquestracao-dagster) | quem roda o quê, em que ordem, e o que acontece com dado ruim | simulado | checagem bloqueante medida: com o limite zerado, o modelo não roda e o warehouse segue |
| P11 | [Robô de conciliação (RPA)](p11-robo-conciliacao) | como baixar 2 mil pagamentos num portal instável sem duplicar | simulado | portal falhando 10% das vezes; 0 itens perdidos, conciliação bate |

### Trilha de ciência de dados

| | Projeto | Pergunta | Dado | Destaque medido |
| --- | --- | --- | --- | --- |
| P5 | [Propensão a pagamento](p5-propensao-pagamento) | quem vai pagar e se o modelo ganha da regra | simulado | AUC 0,931 contra 0,872 da regra; API com chave, drift por PSI e infraestrutura na AWS |
| P6 | [Teste A/B de mensagens](p6-teste-ab-mensagens) | qual mensagem funciona e como saber que não é sorte | simulado | SRM, CUPED, Holm; espiar todo dia leva o falso positivo de 5% a 25% |
| P7 | [Energia solar no Nordeste](p7-previsao-energia-solar) | quanto a rede cortou e se dá para prever o dia seguinte | **real, ONS** | 27,0% da energia possível cortada; alerta que separa falha de corte; corte também em PySpark |
| P8 | [Mercado de dados no Brasil](p8-mercado-de-dados) | quanto se ganha por cargo e se cresceu acima da inflação | **real, State of Data** | mediana por faixa com bootstrap; salário real parado desde 2021 |
| P10 | [Assistente com citação (RAG)](p10-assistente-dados-rag) | dá para perguntar à documentação e ter resposta com fonte | **real, este repositório** | trecho certo no top 3 em 100%; 100% de recusa fora do assunto; toda citação aponta trecho real |

O [site](site) junta tudo numa página, com o gráfico de cada projeto gerado
do resultado dele.

## O que vale para todos

- **Teste em tudo.** 2.090 testes rápidos, mais os de integração com
  PostgreSQL real, os `live` contra as fontes públicas e os da infraestrutura
  com provider simulado.
- **Tipagem estrita** (`mypy --strict`) e `ruff` em todo projeto.
- **Número com origem.** Dado simulado leva o selo "Dados simulados" e
  semente fixa; dado real tem fonte, licença, data de acesso e hash do
  arquivo baixado.
- **Observabilidade.** Todo pipeline grava log JSON com id de execução e
  métricas Prometheus; a API tem métricas RED, trace e SLO com alerta por
  taxa de queima ([observabilidade](observabilidade)).
- **Guia de estudo** em cada projeto, com as perguntas de entrevista e as
  respostas que o próprio projeto sustenta.
- **Resultado ruim também aparece**: o LightGBM do P7 quase empata com a
  persistência, e o README diz isso.

## Nuvem

A API do P5 está descrita em OpenTofu para a AWS: ECS Fargate em duas zonas,
balanceador só com TLS 1.2 e 1.3, imagem imutável por digest, segredo no
Secrets Manager, logs cifrados, alarmes de SLO e de custo, e deploy pelo
GitHub Actions por OIDC, sem chave guardada. Quinze testes com provider
simulado provam as propriedades de segurança sem conta nem custo. Detalhes e
risco aceito em [infra](infra).

## Como rodar

```bash
uv python install 3.12
uv sync --all-packages --all-groups

uv run pytest -m "not integration and not live"   # testes rápidos
docker compose up -d && uv run pytest -m integration   # bancos reais
uv run pytest -m live                             # fontes públicas (internet)
cd infra/aws && tofu init -backend=false && tofu test   # infraestrutura
```

Cada projeto tem o seu README com os comandos próprios.

## Integração contínua

| Job | O que faz |
| --- | --- |
| qualidade | ruff, formato, `mypy --strict` por projeto e testes rápidos com cobertura |
| site | contraste dos tokens nos dois temas e nenhuma cor fora dos tokens |
| integracao | PostgreSQL real em container (o SQL Server sobe junto, com a conexão pronta) |
| dbt | `dbt build` do P4 |
| seguranca | gitleaks no histórico inteiro, `pip-audit` sobre o lock, Semgrep e Bandit |
| workflows | actionlint e zizmor sobre os próprios workflows |
| conteiner | hadolint, build da imagem da API, usuário sem root, SBOM e Grype |
| alertas | regras do Prometheus checadas e testadas com promtool |
| infra | OpenTofu (formato, validação, testes) e Trivy na configuração |

Actions fixadas por SHA, toda ferramenta baixada com hash conferido,
permissão só de leitura e Dependabot semanal com espera de 7 dias. O deploy
da API é um workflow à parte, manual e com aprovação do ambiente.

## Segurança e LGPD

Nenhum dado pessoal real. A API do P5 tem chave guardada só como hash, limite
de requisição, contrato fechado e log sem corpo. Download de fonte pública
aceita só a origem oficial, por https, com limite de tamanho e hash. O robô do
P11 recebe a credencial só pelo ambiente. Como reportar falha:
[SECURITY.md](SECURITY.md).

## Licença

O código está sob a [licença MIT](LICENSE). Os dados públicos usados nos
projetos seguem a licença da fonte, citada no README de cada um (a base da
Olist, por exemplo, é CC BY-NC-SA 4.0 e por isso não é versionada aqui), e as
fontes tipográficas do site têm a licença própria em
[site/publico/fontes](site/publico/fontes).
