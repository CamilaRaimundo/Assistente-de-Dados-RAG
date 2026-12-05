"""Índice de busca híbrido.

Duas buscas com forças diferentes:

* **BM25 por palavra**: acerta quando a pergunta usa o mesmo termo do texto.
* **TF-IDF por n-grama de caractere (3 a 5)**: acerta quando a palavra vem
  com erro de digitação, flexão diferente ou sem acento ("recuperaçao",
  "recuperacao", "recuperar" dividem pedaços). É a lição do Robson de tratar
  texto como sequência de símbolos.

A fusão por RRF usa as duas listas.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from assistente_dados.domain.recuperacao import BM25, Trecho, fundir_por_posicao, ordem
from assistente_dados.domain.texto import normalizar, tokens

# Profundidade de cada lista antes da fusão: mais que o k pedido, para o RRF
# ter onde achar o trecho que só uma das buscas pôs no alto.
PROFUNDIDADE = 30


class Modo(StrEnum):
    palavra = "palavra"
    caractere = "caractere"
    hibrido = "hibrido"


@dataclass(frozen=True)
class Achado:
    trecho: Trecho
    nota: float
    nota_palavra: float


class Indice:
    def __init__(self, trechos: Sequence[Trecho]) -> None:
        if not trechos:
            raise ValueError("índice vazio: nenhum trecho carregado")
        self.trechos = list(trechos)
        textos = [f"{t.titulo}\n{t.texto}" for t in self.trechos]
        self._bm25 = BM25([tokens(texto) for texto in textos])
        self._vetorizador = TfidfVectorizer(
            analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, preprocessor=normalizar
        )
        self._matriz = self._vetorizador.fit_transform(textos)

    def _por_palavra(self, pergunta: str) -> list[float]:
        return self._bm25.notas(tokens(pergunta))

    def _por_caractere(self, pergunta: str) -> list[float]:
        consulta = self._vetorizador.transform([pergunta])
        return list(np.asarray((self._matriz @ consulta.T).todense()).ravel())

    def cobertura(self, pergunta: str, achados: Sequence[Achado]) -> float:
        """Parte da pergunta, pesada pelo IDF, que aparece nos trechos achados.

        Nota absoluta não separa pergunta fora do assunto: "receita de bolo"
        acha "receita" (a financeira) com nota alta. A cobertura pergunta outra
        coisa: os termos raros da pergunta estão nos trechos? "bolo" e
        "cenoura" não estão em lugar nenhum, então a cobertura fica baixa.
        """
        termos = set(tokens(pergunta))
        if not termos:
            return 0.0
        presentes: set[str] = set()
        for achado in achados:
            presentes |= set(tokens(f"{achado.trecho.titulo} {achado.trecho.texto}"))
        total = sum(self._bm25.idf(t) for t in termos)
        return sum(self._bm25.idf(t) for t in termos & presentes) / total

    def buscar(self, pergunta: str, k: int = 5, modo: Modo = Modo.hibrido) -> list[Achado]:
        palavra = self._por_palavra(pergunta)
        if modo is Modo.palavra:
            escolhidos = [(i, palavra[i]) for i in ordem(palavra)[:k]]
        elif modo is Modo.caractere:
            caractere = self._por_caractere(pergunta)
            escolhidos = [(i, caractere[i]) for i in ordem(caractere)[:k]]
        else:
            caractere = self._por_caractere(pergunta)
            # Só entra na fusão o trecho que a busca de fato achou. Com a
            # palavra digitada errado, o BM25 dá zero para todo trecho, e a
            # "lista" dele vira os 30 primeiros arquivos em ordem alfabética.
            # O RRF pontua posição, não nota, então esse ruído empurrava a
            # resposta certa da busca por caractere para baixo.
            listas = [
                [i for i in ordem(notas)[:PROFUNDIDADE] if notas[i] > 0]
                for notas in (palavra, caractere)
            ]
            escolhidos = fundir_por_posicao(listas)[:k]
        return [Achado(self.trechos[i], nota, palavra[i]) for i, nota in escolhidos]
