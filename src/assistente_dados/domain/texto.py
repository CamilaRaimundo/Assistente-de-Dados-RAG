"""Normalização de texto em português para busca.

A busca por palavra compara termos exatos, então "Recuperação", "recuperacao"
e "RECUPERAÇÃO" precisam virar a mesma coisa. Tirar acento, passar para
minúscula e ignorar palavra sem conteúdo (artigo, preposição) é o mínimo.
"""

from __future__ import annotations

import re
import unicodedata

# Palavras que aparecem em quase toda frase e não ajudam a achar o trecho.
PALAVRAS_VAZIAS = frozenset(
    [
        "a",
        "o",
        "as",
        "os",
        "um",
        "uma",
        "uns",
        "umas",
        "de",
        "da",
        "do",
        "das",
        "dos",
        "em",
        "na",
        "no",
        "nas",
        "nos",
        "por",
        "para",
        "pra",
        "com",
        "sem",
        "que",
        "e",
        "ou",
        "se",
        "ao",
        "aos",
        "à",
        "às",
        "é",
        "ser",
        "foi",
        "são",
        "como",
        "mais",
        "menos",
        "muito",
        "qual",
        "quais",
        "quando",
        "onde",
        "porque",
        "por",
        "que",
        "isso",
        "isto",
        "esse",
        "essa",
        "este",
        "esta",
        "ele",
        "ela",
        "eles",
        "elas",
        "seu",
        "sua",
        "seus",
        "suas",
        "meu",
        "minha",
        "já",
        "não",
        "sim",
        "também",
        "entre",
        "sobre",
        "até",
        "cada",
    ]
)
TOKEN = re.compile(r"[a-z0-9]+")
FIM_DE_FRASE = re.compile(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÂÊÔÃÕÇ0-9])")


def sem_acento(texto: str) -> str:
    decomposto = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in decomposto if not unicodedata.combining(c))


def normalizar(texto: str) -> str:
    return sem_acento(texto).lower()


def tokens(texto: str) -> list[str]:
    """Termos de busca: sem acento, minúsculos, sem palavra vazia."""
    vazias = {sem_acento(p) for p in PALAVRAS_VAZIAS}
    return [t for t in TOKEN.findall(normalizar(texto)) if t not in vazias and len(t) > 1]


ITEM_DE_LISTA = re.compile(r"^([-*+]|\d+\.)\s+")


def _unidades(bloco: str) -> list[str]:
    """Junta as linhas quebradas de um parágrafo e separa os itens de lista.

    O Markdown do projeto quebra linha a cada 80 caracteres. Tratar cada linha
    como frase cortava a frase no meio.
    """
    unidades: list[str] = []
    for linha in bloco.splitlines():
        texto = linha.strip()
        if not texto or texto.startswith("|"):
            continue
        if ITEM_DE_LISTA.match(texto) or texto.startswith(("#", ">")):
            unidades.append(ITEM_DE_LISTA.sub("", texto).lstrip("#> ").strip())
        elif unidades:
            unidades[-1] = f"{unidades[-1]} {texto}"
        else:
            unidades.append(texto)
    return unidades


def frases(texto: str) -> list[str]:
    """Frases completas, sem tabela, código e frase curta demais."""
    limpo = re.sub(r"```.*?```", " ", texto, flags=re.S).replace("**", "")
    partes: list[str] = []
    for bloco in re.split(r"\n\s*\n", limpo):
        for unidade in _unidades(bloco):
            partes.extend(p.strip() for p in FIM_DE_FRASE.split(unidade))
    return [p for p in partes if len(p) >= 25]
