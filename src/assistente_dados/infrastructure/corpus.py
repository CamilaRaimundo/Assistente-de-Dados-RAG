"""Leitura da documentação do portfólio e divisão em trechos.

O trecho segue a estrutura do documento (uma seção por título), e não um
tamanho fixo de caracteres: uma seção fala de uma coisa só, e cortar no meio
de uma tabela ou de uma lista separa a pergunta da resposta. Seção grande
demais é dividida por parágrafo.

Segurança: só arquivo `.md`, só dentro da raiz informada (caminho resolvido
e conferido, então link simbólico não escapa), e com teto de tamanho.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from pathlib import Path

from assistente_dados.domain.recuperacao import Trecho

PADROES = (
    "README.md",
    "SECURITY.md",
    "*/README.md",
    "*/GUIA_DE_ESTUDO.md",
    "*/docs/*.md",
    "*/docs/adr/*.md",
)
# A documentação do próprio assistente fica fora do corpus: ela descreve o
# assistente, não os projetos, e cita as perguntas de avaliação como exemplo.
# Com ela dentro, "receita de bolo de cenoura" achava os próprios termos e a
# recusa de pergunta fora do assunto caía de 100% para 80%. É vazamento do
# conjunto de teste para o corpus, o mesmo erro de vazamento de um modelo.
EXCLUIDOS = ("p10-assistente-dados-rag/",)
MAX_BYTES = 512 * 1024
MAX_CARACTERES_POR_TRECHO = 1_800
TITULO = re.compile(r"^(#{1,3})\s+(.*)$")


class ArquivoRecusado(ValueError):
    """Arquivo fora da raiz, que não é Markdown ou grande demais."""


def arquivos(raiz: Path, padroes: Iterable[str] = PADROES) -> list[Path]:
    raiz = raiz.resolve()
    achados: set[Path] = set()
    for padrao in padroes:
        for caminho in raiz.glob(padrao):
            achados.add(conferir(raiz, caminho))
    return sorted(achados)


def conferir(raiz: Path, caminho: Path) -> Path:
    real = caminho.resolve()
    if not real.is_relative_to(raiz):
        raise ArquivoRecusado(f"fora da raiz: {caminho.name}")
    if real.suffix.lower() != ".md":
        raise ArquivoRecusado(f"não é Markdown: {caminho.name}")
    if real.stat().st_size > MAX_BYTES:
        raise ArquivoRecusado(f"grande demais: {caminho.name}")
    return real


def _quebrar(texto: str) -> list[str]:
    if len(texto) <= MAX_CARACTERES_POR_TRECHO:
        return [texto]
    partes: list[str] = []
    atual = ""
    for paragrafo in texto.split("\n\n"):
        if atual and len(atual) + len(paragrafo) > MAX_CARACTERES_POR_TRECHO:
            partes.append(atual)
            atual = ""
        atual = f"{atual}\n\n{paragrafo}" if atual else paragrafo
    if atual:
        partes.append(atual)
    return partes


def dividir(texto: str) -> list[tuple[str, str]]:
    """Pares (caminho de títulos, conteúdo), um por seção."""
    secoes: list[tuple[str, str]] = []
    caminho: list[str] = []
    linhas: list[str] = []

    def fechar() -> None:
        conteudo = "\n".join(linhas).strip()
        if conteudo:
            for parte in _quebrar(conteudo):
                secoes.append((" > ".join(caminho) or "início", parte))

    dentro_de_codigo = False
    for linha in texto.splitlines():
        if linha.strip().startswith("```"):
            dentro_de_codigo = not dentro_de_codigo
        achado = None if dentro_de_codigo else TITULO.match(linha)
        if achado:
            fechar()
            linhas = []
            nivel = len(achado.group(1))
            caminho = [*caminho[: nivel - 1], achado.group(2).strip()]
        else:
            linhas.append(linha)
    fechar()
    return secoes


def carregar(raiz: Path, padroes: Iterable[str] = PADROES) -> list[Trecho]:
    raiz = raiz.resolve()
    trechos: list[Trecho] = []
    for caminho in arquivos(raiz, padroes):
        fonte = caminho.relative_to(raiz).as_posix()
        if fonte.startswith(EXCLUIDOS):
            continue
        for titulo, conteudo in dividir(caminho.read_text(encoding="utf-8")):
            trechos.append(Trecho(len(trechos), fonte, titulo, conteudo))
    return trechos
