"""O formato da resposta, igual nos dois modos (extrativo e gerado)."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class ModoDeResposta(StrEnum):
    extrativo = "extrativo"
    gerado = "gerado"
    sem_resposta = "sem_resposta"


@dataclass(frozen=True)
class Citacao:
    numero: int
    fonte: str
    titulo: str
    trecho_citado: str


@dataclass(frozen=True)
class Resposta:
    texto: str
    modo: ModoDeResposta
    citacoes: list[Citacao] = field(default_factory=list)
    motivo: str = ""

    def citacoes_validas(self, fontes_recuperadas: set[str]) -> bool:
        """Toda citação aponta para um trecho que a busca de fato devolveu."""
        return all(c.fonte in fontes_recuperadas for c in self.citacoes)
