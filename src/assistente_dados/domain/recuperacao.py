"""BM25 e fusão por posição (RRF).

BM25 é a busca por palavra que os motores de busca usam há décadas: um termo
vale mais quando é raro na coleção (IDF) e quando aparece no trecho, mas com
retorno decrescente (o décimo "cobrança" vale menos que o primeiro) e
descontando trecho longo, que contém mais palavras só por ser longo.

RRF junta duas listas ordenadas sem precisar que as notas estejam na mesma
escala: cada trecho ganha 1 / (k + posição) em cada lista. Um trecho que
aparece bem nas duas sobe; um que só uma lista acha ainda entra.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Trecho:
    id: int
    fonte: str
    titulo: str
    texto: str


class BM25:
    def __init__(
        self, documentos: Sequence[Sequence[str]], k1: float = 1.5, b: float = 0.75
    ) -> None:
        if not documentos:
            raise ValueError("o índice precisa de pelo menos um documento")
        self._k1 = k1
        self._b = b
        self._frequencias = [Counter(doc) for doc in documentos]
        self._tamanhos = [len(doc) for doc in documentos]
        self._tamanho_medio = sum(self._tamanhos) / len(documentos) or 1.0
        presenca: Counter[str] = Counter()
        for doc in documentos:
            presenca.update(set(doc))
        n = len(documentos)
        # IDF com +1 dentro do log: nunca negativo, mesmo para termo que
        # aparece em quase todo documento.
        self._idf = {
            termo: math.log(1 + (n - df + 0.5) / (df + 0.5)) for termo, df in presenca.items()
        }

    def idf(self, termo: str) -> float:
        """IDF de um termo; termo fora da coleção recebe o maior IDF possível."""
        if termo in self._idf:
            return self._idf[termo]
        n = len(self._tamanhos)
        return math.log(1 + (n + 0.5) / 0.5)

    def notas(self, consulta: Sequence[str]) -> list[float]:
        saida = []
        for frequencia, tamanho in zip(self._frequencias, self._tamanhos, strict=True):
            nota = 0.0
            norma = self._k1 * (1 - self._b + self._b * tamanho / self._tamanho_medio)
            for termo in consulta:
                f = frequencia.get(termo, 0)
                if f:
                    nota += self._idf[termo] * f * (self._k1 + 1) / (f + norma)
            saida.append(nota)
        return saida


def ordem(notas: Sequence[float]) -> list[int]:
    """Índices do maior para o menor, com desempate pelo índice (determinístico)."""
    return sorted(range(len(notas)), key=lambda i: (-notas[i], i))


def fundir_por_posicao(listas: Sequence[Sequence[int]], k: int = 60) -> list[tuple[int, float]]:
    """Reciprocal Rank Fusion (Cormack, Clarke e Büttcher, 2009)."""
    pontos: dict[int, float] = {}
    for lista in listas:
        for posicao, indice in enumerate(lista, start=1):
            pontos[indice] = pontos.get(indice, 0.0) + 1.0 / (k + posicao)
    return sorted(pontos.items(), key=lambda par: (-par[1], par[0]))
