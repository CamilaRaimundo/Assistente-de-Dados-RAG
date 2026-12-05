# P4. Analytics Engineering com dbt

Data warehouse de e-commerce em três camadas, construído e testado pelo dbt:
staging, intermediate e marts, com contrato de tipos, fato incremental,
histórico SCD2, teste unitário de SQL e exposures que ligam cada modelo ao
painel que o consome.

> **Dados simulados no esquema da Olist.** A base em escala do P3 reproduz as
> tabelas e as proporções do Brazilian E-Commerce Public Dataset by Olist
> (Kaggle, CC BY-NC-SA 4.0). Com os CSVs reais baixados, o mesmo projeto roda
> sobre eles: `--origem csv --pasta-csv <pasta>`.

## Por que este projeto existe

As vagas de BI pleno e de Analytics Engineer pedem SQL, modelagem dimensional
e **dbt**. O P3 mostra que eu sei escrever SQL analítico; este mostra que sei
transformar SQL em um warehouse que outra pessoa consegue manter, testar e
confiar.

## O que está medido

Base em escala: 20.000 pedidos, semente 20261016. Os números saem de
`resultados/resultados.json`.

| Indicador | Valor |
| --- | ---: |
| Nós do dbt construídos e testados | 92 |
| Testes de dado, unitários e singulares | 73 |
| Pedidos na fato | 20.000 |
| Itens na fato | 31.699 |
| Taxa de recompra, pela pessoa | 3,0% |
| Pedidos entregues com atraso | 9,2% |

## As camadas

```mermaid
flowchart LR
    R[raw<br/>tabelas como vieram] --> S[staging<br/>8 views:<br/>renomeia, tipa, limpa]
    S --> I[intermediate<br/>agrega no grão do pedido]
    I --> C[marts.core<br/>4 dimensões e 2 fatos<br/>com contrato]
    S --> C
    C --> F[marts.financeiro<br/>receita mensal, recompra]
    S --> SN[snapshot SCD2<br/>histórico de produto]
    C --> E1((Power BI))
    F --> E2((site))
```

| Camada | Materialização | Regra |
| --- | --- | --- |
| staging | view | Um modelo por tabela de origem. Sem JOIN. |
| intermediate | ephemeral | Agrega cada lado no grão do pedido antes de juntar. |
| marts | table e incremental | O que o BI consome. Core tem contrato de tipos. |

## Cinco decisões que caem em entrevista

**1. Agregar antes de juntar.** Um pedido com 3 itens e 2 pagamentos vira 6
linhas num JOIN direto, e a receita sai inflada sem erro. Os modelos
intermediate agregam itens e pagamentos no grão do pedido; o teste singular
`receita_do_mart_bate_com_os_itens` confere a receita do mart por outro
caminho.

**2. Cliente é a pessoa, não o `customer_id`.** Na Olist o `customer_id` muda a
cada compra. `dim_clientes` agrupa por `customer_unique_id`, e a recompra do
P4 bate com a calculada à mão no P3 (20% na base de teste).

**3. Incremental com janela e chave.** `fct_pedidos` processa só os pedidos
dos últimos 30 dias a partir do último carregado e substitui pela chave
(`delete+insert`), porque o status muda depois da compra. Quando a raw é
trocada inteira, o comando `construir` usa `--full-refresh`; sem isso, os
pedidos antigos ficavam com o valor da carga anterior, defeito que um teste
agora impede.

**4. Contrato nos modelos de core.** Nome e tipo de cada coluna são
garantidos. Se uma mudança de SQL alterar um tipo, o dbt recusa a construção
antes de o Power BI quebrar na atualização agendada.

**5. SCD tipo 2 no produto.** Quando a categoria muda, a linha antiga é
fechada e outra é aberta. Sem isso, a receita histórica por categoria muda
sozinha a cada recategorização.

## Testes

| Tipo | Onde | O que prova |
| --- | --- | --- |
| Genéricos do dbt | `models/**/*.yml` | unique, not_null, relationships, accepted_values |
| Genéricos próprios | `tests/generic/` | valor não negativo; cobertura da junção |
| Singulares | `tests/*.sql` | receita do mart igual à dos itens; pagamento cobre pedido |
| Unitário do dbt | `_financeiro__modelos.yml` | a variação mensal usa o mês anterior certo |
| pytest | `tests/` | valores à mão, incremental, SCD2, falha injetada que bloqueia o build |

## Como rodar

```bash
uv sync --all-packages --all-groups
cd p4-analytics-engineering-dbt

uv run python -m warehouse_dbt construir              # base em escala, 20 mil pedidos
uv run python -m warehouse_dbt construir --origem teste
uv run python -m warehouse_dbt documentar             # catálogo e linhagem do dbt
uv run python -m warehouse_dbt resultados
```

O dbt é chamado pela API Python (`dbtRunner`), então não depende do
executável `dbt` no PATH.

## Como testar

```bash
uv run pytest p4-analytics-engineering-dbt
```

## Segurança e LGPD

- O texto livre das avaliações (título e comentário) não entra no warehouse:
  pode conter dado pessoal e nenhum indicador usa.
- O caminho do banco vem de variável de ambiente; nenhuma credencial no
  projeto.
- O executor aceita só uma lista fechada de comandos do dbt, e o nome de
  tabela que entra no SQL de carga vem de lista fechada.
- A telemetria anônima do dbt está desligada.

## Limites declarados

- A base é simulada no esquema da Olist; as proporções de status, recompra e
  atraso foram calibradas pelo dataset real, mas não são o dataset.
- O projeto roda no DuckDB. A troca para PostgreSQL é de profile, mas
  `dim_datas` usa `generate_series` com `unnest`, que precisaria de ajuste.

## Autora

Camila Pereira Raimundo. [LinkedIn](https://www.linkedin.com/in/camila-pereira-raimundo)
· [GitHub](https://github.com/CamilaRaimundo)
