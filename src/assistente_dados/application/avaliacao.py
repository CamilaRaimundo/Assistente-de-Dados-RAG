"""Avaliação do assistente, antes de olhar qualquer resposta gerada.

Mede separado o que se mede separado:

* **recuperação**: a fonte certa está entre os k primeiros trechos?
  (recall@k e MRR, por modo de busca, com e sem erro de digitação);
* **recusa**: pergunta fora do assunto recebe "não encontrei"?
* **citação**: toda citação da resposta aponta para trecho recuperado?

Sem esse conjunto, trocar o chunk, o peso ou o modelo vira opinião. Ele roda no
CI, sem chamar API nenhuma.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from assistente_dados.application.assistente import Assistente
from assistente_dados.application.indice import Indice, Modo
from assistente_dados.application.resposta import ModoDeResposta

KS = (1, 3, 5)


@dataclass(frozen=True)
class Caso:
    pergunta: str
    fonte: str


@dataclass(frozen=True)
class Conjunto:
    casos: list[Caso]
    com_erro: list[Caso]
    palavra_unica: list[Caso]
    fora_do_assunto: list[str]


def carregar(caminho: Path) -> Conjunto:
    dados: dict[str, Any] = json.loads(caminho.read_text(encoding="utf-8"))
    casos = [Caso(p["pergunta"], p["fonte"]) for p in dados["perguntas"]]
    com_erro = [Caso(v, p["fonte"]) for p in dados["perguntas"] for v in p.get("variantes", [])]
    palavra_unica = [
        Caso(p["pergunta"], p["fonte"]) for p in dados.get("palavra_unica_com_erro", [])
    ]
    return Conjunto(casos, com_erro, palavra_unica, list(dados["fora_do_assunto"]))


@dataclass
class Metricas:
    recall: dict[int, float] = field(default_factory=dict)
    mrr: float = 0.0
    errou: list[str] = field(default_factory=list)


def medir_recuperacao(indice: Indice, casos: Sequence[Caso], modo: Modo) -> Metricas:
    acertos = dict.fromkeys(KS, 0)
    reciprocos = 0.0
    errou: list[str] = []
    for caso in casos:
        achados = indice.buscar(caso.pergunta, k=max(KS), modo=modo)
        posicao = next(
            (i for i, a in enumerate(achados, start=1) if a.trecho.fonte.startswith(caso.fonte)),
            None,
        )
        if posicao is None:
            errou.append(caso.pergunta)
            continue
        reciprocos += 1 / posicao
        for k in KS:
            acertos[k] += posicao <= k
    n = len(casos)
    return Metricas({k: acertos[k] / n for k in KS}, reciprocos / n, errou)


@dataclass(frozen=True)
class Relatorio:
    recuperacao: dict[str, dict[str, Metricas]]
    recusa_fora_do_assunto: float
    responde_no_assunto: float
    citacoes_validas: float


def avaliar(indice: Indice, conjunto: Conjunto) -> Relatorio:
    recuperacao = {
        nome: {modo.value: medir_recuperacao(indice, casos, modo) for modo in Modo}
        for nome, casos in (
            ("sem_erro", conjunto.casos),
            ("com_erro", conjunto.com_erro),
            ("palavra_unica_com_erro", conjunto.palavra_unica),
        )
        if casos
    }
    assistente = Assistente(indice)
    recusas = sum(
        assistente.responder(p).modo is ModoDeResposta.sem_resposta
        for p in conjunto.fora_do_assunto
    )
    respondidas = 0
    validas = 0
    for caso in conjunto.casos:
        resposta = assistente.responder(caso.pergunta)
        if resposta.modo is ModoDeResposta.sem_resposta:
            continue
        respondidas += 1
        fontes = {a.trecho.fonte for a in indice.buscar(caso.pergunta, k=5)}
        validas += resposta.citacoes_validas(fontes)
    return Relatorio(
        recuperacao=recuperacao,
        recusa_fora_do_assunto=recusas / len(conjunto.fora_do_assunto),
        responde_no_assunto=respondidas / len(conjunto.casos),
        citacoes_validas=validas / respondidas if respondidas else 0.0,
    )
