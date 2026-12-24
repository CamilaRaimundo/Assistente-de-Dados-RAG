"""Linha de comando do Assistente com RAG.

    python -m assistente_dados perguntar "texto"   responde com citação (gerado com chave, extrativo sem)
    python -m assistente_dados avaliar             roda o conjunto de avaliação e grava os resultados

A chave da API vem do ambiente (`ANTHROPIC_API_KEY` ou perfil do `ant auth
login`), nunca de argumento: argumento fica no histórico do terminal.
"""

from __future__ import annotations

import os
from dataclasses import asdict
from pathlib import Path
from typing import Annotated

import anthropic
import typer
from rich.console import Console

from assistente_dados.application import avaliacao, gerativo
from assistente_dados.application.assistente import Assistente, PerguntaInvalida
from assistente_dados.application.indice import Indice
from assistente_dados.infrastructure.corpus import carregar
from shared.execucao import atual, medir
from shared.registro import configurar
from shared.resultados import gravar_resultados

app = typer.Typer(help="Assistente de dados com RAG.", no_args_is_help=True, add_completion=False)
console = Console()

# Retrato da documentação do portfólio (ver corpus/LEIA-ME.md).
RAIZ_PADRAO = Path(__file__).resolve().parents[2] / "corpus"
PERGUNTAS = Path(__file__).resolve().parents[2] / "avaliacao" / "perguntas.json"


def _cliente() -> gerativo.ClienteDeModelo | None:
    if not os.environ.get("ANTHROPIC_API_KEY") and not os.environ.get("ANTHROPIC_PROFILE"):
        return None
    return anthropic.Anthropic(timeout=gerativo.TIMEOUT_S, max_retries=gerativo.TENTATIVAS)


@app.callback()
def principal(verboso: Annotated[bool, typer.Option("--verboso", "-v")] = False) -> None:
    configurar("DEBUG" if verboso else "WARNING")


@app.command()
def perguntar(
    pergunta: Annotated[str, typer.Argument()],
    raiz: Annotated[Path, typer.Option(help="Raiz do portfólio")] = RAIZ_PADRAO,
) -> None:
    """Responde uma pergunta sobre a documentação, com as fontes."""
    assistente = Assistente(Indice(carregar(raiz)), _cliente())
    try:
        resposta = assistente.responder(pergunta)
    except PerguntaInvalida as erro:
        raise typer.BadParameter(str(erro)) from erro
    console.print(resposta.texto, markup=False)
    for citacao in resposta.citacoes:
        console.print(f"[{citacao.numero}] {citacao.fonte} > {citacao.titulo}", markup=False)
    console.print(
        f"modo: {resposta.modo.value}" + (f" ({resposta.motivo})" if resposta.motivo else "")
    )


@app.command("avaliar")
@medir("assistente_rag", "avaliar")
def avaliar_comando(
    raiz: Annotated[Path, typer.Option()] = RAIZ_PADRAO,
    destino: Annotated[Path, typer.Option()] = Path("resultados/resultados.json"),
) -> None:
    """Mede recuperação, recusa e citação sobre o conjunto de referência."""
    trechos = carregar(raiz)
    atual().contar("trechos", len(trechos))
    relatorio = avaliacao.avaliar(Indice(trechos), avaliacao.carregar(PERGUNTAS))
    for nome, modos in relatorio.recuperacao.items():
        for modo, m in modos.items():
            console.print(f"{nome:24} {modo:10} R@3 {m.recall[3]:.2f}  MRR {m.mrr:.3f}")
    console.print(
        f"recusa fora do assunto {relatorio.recusa_fora_do_assunto:.0%}, "
        f"responde no assunto {relatorio.responde_no_assunto:.0%}, "
        f"citações válidas {relatorio.citacoes_validas:.0%}"
    )
    gravar_resultados(
        {
            "projeto": "Assistente-de-Dados-RAG",
            "dados": "documentação do próprio portfólio",
            "trechos": len(trechos),
            "recuperacao": {
                nome: {modo: asdict(m) for modo, m in modos.items()}
                for nome, modos in relatorio.recuperacao.items()
            },
            "recusa_fora_do_assunto": relatorio.recusa_fora_do_assunto,
            "responde_no_assunto": relatorio.responde_no_assunto,
            "citacoes_validas": relatorio.citacoes_validas,
        },
        destino,
    )
