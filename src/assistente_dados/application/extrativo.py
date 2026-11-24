"""Resposta extrativa: as frases dos trechos recuperados que melhor respondem.

Sem modelo de linguagem, a resposta é montada com frases que já existem nos
documentos, então não há como inventar. A escolha combina duas coisas:

* parecença com a pergunta (cosseno de TF-IDF);
* centralidade entre as frases candidatas, pelo **TextRank** (Mihalcea e
  Tarau, 2004): a frase que se parece com muitas outras é central no assunto.
  É PageRank sobre um grafo de frases, como visto na disciplina de PLN.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from assistente_dados.application.indice import Achado
from assistente_dados.application.resposta import Citacao, ModoDeResposta, Resposta
from assistente_dados.domain.texto import frases, normalizar

AMORTECIMENTO = 0.85
ITERACOES = 50
PESO_DA_PERGUNTA = 0.7
FRASES_NA_RESPOSTA = 3


def textrank(similaridade: np.ndarray) -> np.ndarray:
    """PageRank por iteração de potência sobre a matriz de similaridade."""
    n = similaridade.shape[0]
    grafo = similaridade.copy()
    np.fill_diagonal(grafo, 0.0)
    somas = grafo.sum(axis=1, keepdims=True)
    transicao = np.divide(grafo, somas, out=np.full_like(grafo, 1.0 / n), where=somas > 0)
    pontos = np.full(n, 1.0 / n)
    for _ in range(ITERACOES):
        pontos = (1 - AMORTECIMENTO) / n + AMORTECIMENTO * transicao.T @ pontos
    return pontos


def responder(pergunta: str, achados: Sequence[Achado]) -> Resposta:
    candidatas: list[tuple[str, int]] = []
    for posicao, achado in enumerate(achados):
        candidatas.extend((frase, posicao) for frase in frases(achado.trecho.texto))
    if not candidatas:
        return Resposta(
            "Não encontrei frase que responda nos documentos.", ModoDeResposta.sem_resposta
        )

    vetorizador = TfidfVectorizer(preprocessor=normalizar)
    matriz = vetorizador.fit_transform([pergunta, *(f for f, _ in candidatas)])
    pergunta_vetor, frases_vetor = matriz[0], matriz[1:]
    com_a_pergunta = np.asarray((frases_vetor @ pergunta_vetor.T).todense()).ravel()
    entre_frases = np.asarray((frases_vetor @ frases_vetor.T).todense())
    centralidade = textrank(entre_frases) if len(candidatas) > 1 else np.ones(1)
    centralidade = centralidade / centralidade.max()
    nota = PESO_DA_PERGUNTA * com_a_pergunta + (1 - PESO_DA_PERGUNTA) * centralidade

    escolhidas = sorted(range(len(candidatas)), key=lambda i: (-nota[i], i))[:FRASES_NA_RESPOSTA]
    numeros: dict[int, int] = {}
    citacoes: list[Citacao] = []
    partes: list[str] = []
    for indice in escolhidas:
        frase, posicao = candidatas[indice]
        if posicao not in numeros:
            numeros[posicao] = len(numeros) + 1
            trecho = achados[posicao].trecho
            citacoes.append(Citacao(numeros[posicao], trecho.fonte, trecho.titulo, frase))
        partes.append(f"{frase} [{numeros[posicao]}]")
    return Resposta(" ".join(partes), ModoDeResposta.extrativo, citacoes)
