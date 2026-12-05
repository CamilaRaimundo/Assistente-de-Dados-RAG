# Guia de estudo do P4

dbt é a ferramenta que mais cresceu nas vagas de dados dos últimos anos, e é
o que separa "analista que escreve SQL" de "analista que mantém um
warehouse". Este guia tem o que você precisa conseguir explicar.

## Ordem de leitura

1. `dbt_ecommerce/dbt_project.yml`: as três camadas e a materialização de cada uma.
2. `models/staging/stg_olist__pedidos.sql` e o `.yml` ao lado.
3. `models/intermediate/int_itens_por_pedido.sql`: o comentário do fan-out.
4. `models/marts/core/fct_pedidos.sql`: incremental.
5. `models/marts/core/_core__modelos.yml`: contrato.
6. `snapshots/snp_produtos.sql`.
7. `tests/dbt/test_comportamento.py`.

## Conceitos

### O que é o dbt

Ferramenta que transforma dado **dentro** do banco usando `SELECT`. Você
escreve o SQL de cada modelo, e o dbt resolve a ordem (pelo `ref()`), cria a
view ou tabela, roda os testes e gera a documentação. Ele não extrai dado: o
`carga.py` faz esse papel aqui.

### `ref()` e `source()`

`source('olist', 'olist_orders')` aponta para tabela de origem.
`ref('stg_olist__pedidos')` aponta para outro modelo. É pelo `ref` que o dbt
monta o grafo de dependência e sabe o que construir primeiro.

### Materializações

- **view**: não guarda dado, só a consulta. Barato, sempre atual.
- **table**: guarda o resultado. Rápido para ler.
- **incremental**: guarda e só processa o que é novo.
- **ephemeral**: não existe no banco, vira CTE dentro de quem usa.

### Incremental

Pergunta certa de entrevista: "o que acontece com um pedido que muda de
status depois de carregado?". Resposta: a janela de 30 dias reprocessa os
pedidos recentes, e o `unique_key` com `delete+insert` substitui a linha
antiga. Depois conte o defeito que o teste pegou: reconstruir sobre uma raw
nova sem `--full-refresh` mantinha os pedidos antigos.

### Testes do dbt

- **Genérico**: aplicado a uma coluna pelo `.yml` (`unique`, `not_null`).
- **Singular**: um `SELECT` que devolve as linhas com problema. Zero linhas é
  sucesso.
- **Unitário** (dbt 1.8+): você dá linhas de entrada e a saída esperada, e o
  dbt confere a lógica do modelo sem depender da base.

### Contrato

`contract: enforced: true` obriga o modelo a ter exatamente as colunas e os
tipos declarados. É a garantia que o consumidor (Power BI) precisa.

### SCD tipo 2

Slowly Changing Dimension. O tipo 1 sobrescreve (perde o histórico). O tipo 2
fecha a linha antiga com data de fim e abre uma nova. O snapshot do dbt faz
isso sozinho com `dbt_valid_from` e `dbt_valid_to`.

## Perguntas de entrevista, com a resposta

**"Como você organiza um projeto dbt?"**
Staging um para um com a origem, sem JOIN; intermediate para regra que vários
marts reusam; marts no formato que o consumidor precisa. Nomes com prefixo
(`stg_`, `int_`, `fct_`, `dim_`).

**"Como garante que o número do warehouse está certo?"**
Testes genéricos em toda chave, teste singular que confere a receita por dois
caminhos, teste unitário na lógica de janela, e um teste em Python que
compara com valores calculados à mão.

**"O que é fan-out e como evitar?"**
JOIN entre duas tabelas que têm várias linhas para a mesma chave multiplica as
linhas. Evito agregando cada lado no grão comum antes de juntar.

**"Quando usar incremental?"**
Quando reprocessar tudo fica caro e o dado novo é identificável (por data ou
chave). Nunca sem pensar no dado que muda depois de carregado.

## Exercícios

1. Crie `mart_vendas_por_categoria` usando `fct_itens_pedido` e `dim_produtos`,
   com teste de que a soma bate com a receita total.
2. Mude `valor_total` para `double` no contrato e rode o build. Leia o erro.
3. Escreva um teste unitário do dbt para `int_pagamentos_por_pedido`
   conferindo a forma principal com dois pagamentos de mesmo valor.
4. Rode `documentar` e abra o grafo de linhagem.
