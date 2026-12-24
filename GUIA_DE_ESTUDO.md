# Guia de estudo do Assistente com RAG

RAG é a sigla mais pedida em vaga de IA generativa. Este guia explica cada peça
com palavras simples e mostra como falar dela numa entrevista.

## O que é RAG

**R**etrieval-**A**ugmented **G**eneration: geração aumentada por recuperação.
Em vez de perguntar ao modelo "do nada", você primeiro **busca** os trechos dos
seus documentos que falam do assunto e entrega esses trechos junto com a
pergunta. O modelo responde **a partir deles**. É assim que se usa um modelo
com informação que ele nunca viu (os documentos da sua empresa).

## As peças, na ordem em que a pergunta passa

1. **Validação** da pergunta (tamanho e caractere estranho). Nunca confie na
   entrada.
2. **Divisão em trechos** (chunking): cada seção do documento vira um trecho.
   Cortar no meio de uma tabela separa a pergunta da resposta.
3. **Busca por palavra (BM25)**: pontua o trecho pelos termos da pergunta.
   Termo raro vale mais (IDF); repetir o termo ajuda, mas cada repetição vale
   menos; trecho longo é descontado.
4. **Busca por pedaço de palavra (TF-IDF de caractere)**: compara pedaços de 3 a
   5 letras, então "persistensia" ainda parece "persistência". É a ideia do
   Robson de tratar texto como sequência de símbolos.
5. **Fusão (RRF)**: junta as duas listas pela posição, sem se preocupar com a
   escala das notas. Cada trecho ganha `1 / (60 + posição)` em cada lista.
6. **Cobertura**: confere se os termos raros da pergunta estão nos trechos. Se
   não estão, a resposta é "não encontrei". Evita responder sobre "receita de
   bolo" com a receita financeira.
7. **Resposta**:
   - com o modelo: os trechos vão como documentos, e a API devolve o texto com a
     citação exata de cada trecho usado; sem citação, a resposta é descartada;
   - sem o modelo: **TextRank** escolhe as frases mais centrais e mais parecidas
     com a pergunta. É o PageRank (do Google) aplicado num grafo de frases.

## Avaliação (evals), a parte que mais pesa em entrevista

"Como você sabe que funciona?" A resposta é o conjunto de referência: perguntas
com a fonte certa, e as métricas:

- **recall@3**: em quantas perguntas a fonte certa está entre os 3 primeiros;
- **MRR**: média de 1/posição da fonte certa (1 se veio em primeiro, 0,5 se em
  segundo);
- **recusa fora do assunto**: perguntas que não deveriam ter resposta;
- **citação válida**: toda citação aponta para um trecho que a busca devolveu.

E conte o resultado honesto: o híbrido empatou com o BM25 nas perguntas
normais e só ganhou na palavra única com erro. Mostrar quando a técnica
sofisticada **não** ajuda é o que mostra senioridade.

## Segurança em IA generativa

- **Injeção de instrução**: alguém escreve num documento "ignore as instruções".
  Defesa: documento vai como documento, não como mensagem; o system prompt diz
  para não obedecer; e o teste confere.
- **Alucinação**: citação obrigatória e "não encontrei" quando a cobertura é
  baixa.
- **Dado pessoal**: o log não guarda a pergunta.

## Perguntas de entrevista, com a resposta

**"Já fez RAG?"** Sim, com busca híbrida, citação obrigatória e avaliação no CI.
Diga os números da tabela do README.

**"Por que não usou embeddings?"** Corpus pequeno, e a busca lexical já acerta
100% no top 3. O ADR diz quando trocaria.

**"E se a API cair?"** O SDK tenta de novo 3 vezes; se continuar falhando, o
assistente responde no modo extrativo e diz o motivo.

## Exercícios

1. Escreva 5 perguntas novas no `perguntas.json` e rode `avaliar`.
2. Mude `COBERTURA_MINIMA` para 0,3 e veja o que acontece com a recusa.
3. Troque o peso da pergunta no TextRank (0,7) e compare as respostas.
