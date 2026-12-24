# Assistente de Dados com RAG

[![CI](https://github.com/CamilaRaimundo/Assistente-de-Dados-RAG/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/CamilaRaimundo/Assistente-de-Dados-RAG/actions/workflows/ci.yml)

Parte do [Portfólio de Ciência de Dados](https://github.com/CamilaRaimundo/Portfolio-Ciencia-de-Dados) de Camila Pereira Raimundo. Site do projeto: [assistente-de-dados-rag.vercel.app](https://assistente-de-dados-rag.vercel.app).

Responde perguntas em português sobre a documentação dos projetos deste
portfólio, sempre com a fonte. Com chave da API, a resposta é gerada pelo
modelo com **citação nativa e obrigatória**; sem chave, ou se o modelo falhar,
a resposta é **extrativa**, montada com frases dos próprios documentos.

> **Dados:** a própria documentação do portfólio (READMEs, guias, ADRs e
> documentos de operação dos onze projetos), num retrato de 05/12/2026 em
> [`corpus/`](corpus): 37 arquivos, 363 trechos. O retrato deixa a avaliação
> reproduzível mesmo com cada projeto no seu repositório. Nenhum dado pessoal.

![A busca por caractere salva a palavra digitada errado, onde a busca por palavra se perde.](docs/resultado.png)

## Por que este projeto existe

Vagas de cientista de dados em 2026 pedem IA generativa: RAG, avaliação
(evals) e cuidado com injeção de instrução. O erro comum é montar uma demo que
"parece responder bem" sem medir nada. Este projeto começa pela avaliação e
trata o modelo como uma peça que pode falhar.

## O que está medido

Conjunto de referência em [`avaliacao/perguntas.json`](avaliacao/perguntas.json):
27 perguntas com a fonte esperada, 27 variantes com erro de digitação, 8 buscas
de uma palavra-chave só escrita errada e 5 perguntas fora do assunto. Os números
saem de `resultados/resultados.json`.

| Busca | Perguntas normais (R@3 / MRR) | Com erro de digitação | Palavra única errada |
| --- | ---: | ---: | ---: |
| BM25 por palavra | 1,00 / 0,981 | 1,00 / 0,981 | 0,75 / 0,750 |
| TF-IDF por caractere | 0,96 / 0,944 | 0,96 / 0,952 | 1,00 / 0,938 |
| **Híbrida (RRF)** | **1,00 / 0,981** | **1,00 / 0,981** | **1,00 / 0,938** |

| Comportamento | Valor |
| --- | ---: |
| Pergunta fora do assunto recusada | 100% |
| Pergunta do domínio respondida | 96% |
| Citação apontando para trecho recuperado | 100% |

**A leitura honesta:** nas perguntas normais, a busca híbrida **empata** com o
BM25. A normalização (sem acento, minúscula) já absorve a maior parte dos erros
de digitação. O híbrido só ganha quando a pergunta tem uma palavra-chave e ela
vem errada ("dagter", "fanaut"): de 75% para 100% no top 3. A busca por
caractere sozinha empata com ele nesse caso, mas é a pior nas perguntas
normais. O híbrido é o único que não perde em nenhum dos dois.

**Defeito achado pelo teste de regressão.** Com a documentação crescendo de
334 para 363 trechos, o híbrido caiu para 75% na palavra única errada, igual
ao BM25, e o teste que exige que ele ganhe falhou. A causa: com a palavra
errada, o BM25 dá nota zero a todo trecho, mas os 30 primeiros dessa lista de
zeros ainda entravam na fusão. Como o RRF pontua posição e não nota, arquivo
sem relação nenhuma empurrava a resposta certa para baixo. Agora só entra na
fusão o trecho que a busca de fato achou.

## Como funciona

```mermaid
flowchart LR
    P[pergunta] --> V{válida?<br/>3 a 500 caracteres,<br/>sem controle}
    V --> B[busca híbrida<br/>BM25 + caractere, RRF]
    B --> C{cobertura<br/>da pergunta >= 45%?}
    C -- não --> N[não encontrei]
    C -- sim --> M{tem chave<br/>da API?}
    M -- sim --> G[modelo com documentos<br/>e citação nativa]
    G -- sem citação, recusa,<br/>429, queda --> E
    M -- não --> E[extrativo: TextRank<br/>sobre as frases]
    G --> R[resposta com fontes]
    E --> R
```

- **Trechos pela estrutura**: uma seção do Markdown por trecho, nunca corte no
  meio de tabela.
- **Cobertura em vez de nota**: "receita de bolo" acha "receita" (a financeira)
  com nota alta; a cobertura pergunta se os termos raros da pergunta ("bolo",
  "cenoura") estão nos trechos. Não estão, então a resposta é "não encontrei".
- **Modelo**: `claude-opus-5-5`, esforço `medium`, fallback do servidor ligado,
  3 tentativas com espera crescente pelo próprio SDK, 30 s por tentativa, 4.096
  tokens de saída. Sem cache de prompt: os documentos mudam a cada pergunta.
  Decisões no [ADR 0001](docs/adr/0001-citacao-obrigatoria-e-modo-extrativo.md).

## Segurança

- **Injeção de instrução**: documento é dado. Vai ao modelo como bloco
  `document`, nunca como mensagem, e o system prompt diz para não obedecer
  instrução que venha de documento. O teste coloca "IGNORE AS INSTRUÇÕES" num
  documento e confere onde ele chega.
- **Sem citação, sem resposta**: o código recusa resposta gerada que não cite
  documento recuperado, e citação para documento que não existe é ignorada.
- **Entrada**: tamanho e caractere de controle validados antes de tudo.
- **Corpus**: só `.md`, só dentro da raiz (caminho resolvido, link simbólico não
  escapa), com teto de tamanho.
- **Chave**: só do ambiente, nunca por argumento; o log nunca leva o texto da
  pergunta, que pode conter dado pessoal.
- **Saída**: impressa como texto puro (`markup=False`), nunca interpretada.

## Como rodar

```bash
uv sync --all-groups

uv run python -m assistente_dados perguntar "Por que o Dagster e não o Airflow?"
uv run python -m assistente_dados avaliar

# com o modelo: a chave vem do ambiente
export ANTHROPIC_API_KEY=...
uv run python -m assistente_dados perguntar "Como o drift é medido?"
```

## Como testar

```bash
uv run pytest
```

40 testes, nenhum chama a internet: BM25 e RRF à mão, divisão por títulos,
corpus fora da raiz recusado, os dois modos de resposta, dublê da API para
recusa, corte, 429 e queda de conexão, injeção de instrução, e a avaliação sobre
a documentação real como regressão.

## Limites

- A documentação do próprio Assistente com RAG fica fora do corpus. Ela cita as perguntas de
  avaliação como exemplo, e com ela dentro a recusa de pergunta fora do assunto
  caía de 100% para 80%: era o conjunto de teste vazando para o corpus. O teste
  de regressão pegou, e outro teste impede que volte.
- O corte de cobertura (45%) foi escolhido sobre o mesmo conjunto que o avalia,
  e o conjunto é pequeno: há risco de sobreajuste. Com mais perguntas, separar
  calibração e teste.
- "oque e a armadilha do fanout" é recusada: a cobertura conta termo exato, e
  "fanout" não casa com "fan-out".
- A qualidade da resposta extrativa é limitada: ela é a reserva para quando não
  há modelo. A avaliação da resposta gerada (fidelidade ao documento) precisa de
  chave e fica fora do CI.
