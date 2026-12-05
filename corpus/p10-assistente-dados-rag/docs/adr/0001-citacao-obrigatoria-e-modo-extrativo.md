# ADR 0001: citação obrigatória, modo extrativo de reserva e busca híbrida

- **Status:** aceito
- **Data:** 23/11/2026

## Contexto

Um assistente que responde sobre a documentação precisa ser confiável mais do
que eloquente: uma resposta bonita com número inventado é pior que "não
encontrei". O projeto também precisa rodar e ser testado sem chave de API.

## Decisões

1. **Citação nativa obrigatória.** Os trechos vão como blocos `document` com
   citação ligada. Resposta sem citação é descartada. Alternativa recusada:
   pedir "cite as fontes" no prompt, que não é verificável.
2. **Modo extrativo como reserva**, com TextRank sobre as frases dos trechos.
   Nunca inventa, porque só usa frase que existe. Alternativa recusada: devolver
   erro quando não há modelo.
3. **Busca híbrida BM25 + TF-IDF de caractere com RRF.** A avaliação mostrou
   empate com o BM25 nas perguntas normais e ganho (75% para 100%) na palavra
   única com erro. Alternativa considerada: embeddings densos. Ficou de fora por
   exigir modelo baixado ou serviço pago; com corpus de 30 documentos, a busca
   lexical acerta 100% no top 3, e o ganho do denso não pagaria o custo.
4. **Sem cache de prompt.** Os documentos mudam a cada pergunta e o system
   prompt fica abaixo do mínimo cacheável.
5. **Modelo `claude-opus-5-5`, esforço `medium` declarado, fallback do servidor
   ligado**, conforme a referência oficial da API em 11/2026.

## O que faria mudar de ideia

- Corpus com centenas de documentos ou perguntas por sinônimo ("faturamento"
  para "receita"): aí a busca densa entra, e a avaliação diz se ganhou.
- Volume alto de perguntas: medir custo por pergunta e testar esforço `low`
  contra a mesma avaliação.
