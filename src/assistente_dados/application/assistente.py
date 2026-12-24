"""O assistente: valida a pergunta, busca, decide o modo e responde.

Ordem das decisões:
1. pergunta fora do formato é recusada (tamanho, caractere de controle);
2. se os termos raros da pergunta não aparecem nos trechos achados
   (cobertura abaixo de 45%), a resposta é "não encontrei": melhor dizer que
   não sabe do que responder com trecho que não tem a ver;
3. com cliente do modelo, tenta a resposta gerada com citação obrigatória;
4. qualquer falha do modelo (rede, limite, recusa, resposta sem citação) cai
   para o modo extrativo, e o motivo vai junto na resposta.

O log nunca leva o texto da pergunta: pode conter dado pessoal. Leva o
tamanho, o modo e o motivo.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass

import anthropic

from assistente_dados.application import extrativo, gerativo
from assistente_dados.application.indice import Indice, Modo
from assistente_dados.application.resposta import ModoDeResposta, Resposta

_log = logging.getLogger("assistente_rag.assistente")

MIN_CARACTERES = 3
MAX_CARACTERES = 500
# Parte mínima do peso da pergunta que precisa estar nos trechos achados.
# Escolhido pela varredura do conjunto de avaliação: com 0,45 o assistente
# responde 96% das perguntas do domínio e recusa 100% das de fora; com 0,6,
# respondia 85%. O conjunto é pequeno e o corte foi escolhido nele mesmo:
# risco de sobreajuste declarado no README.
COBERTURA_MINIMA = 0.45
TRECHOS = 5
CONTROLE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


class PerguntaInvalida(ValueError):
    """Pergunta vazia, longa demais ou com caractere de controle."""


def validar(pergunta: str) -> str:
    limpa = pergunta.strip()
    if CONTROLE.search(limpa):
        raise PerguntaInvalida("a pergunta tem caractere de controle")
    if not MIN_CARACTERES <= len(limpa) <= MAX_CARACTERES:
        raise PerguntaInvalida(
            f"a pergunta precisa ter de {MIN_CARACTERES} a {MAX_CARACTERES} caracteres"
        )
    return limpa


@dataclass
class Assistente:
    indice: Indice
    cliente: gerativo.ClienteDeModelo | None = None

    def responder(self, pergunta: str) -> Resposta:
        texto = validar(pergunta)
        achados = self.indice.buscar(texto, k=TRECHOS, modo=Modo.hibrido)
        if not achados or self.indice.cobertura(texto, achados) < COBERTURA_MINIMA:
            _log.info("sem resposta", extra={"tamanho": len(texto)})
            return Resposta(
                "Não encontrei a resposta na documentação do portfólio.",
                ModoDeResposta.sem_resposta,
                motivo="os termos da pergunta não aparecem na documentação",
            )

        motivo = "sem chave da API: modo extrativo"
        if self.cliente is not None:
            try:
                resposta = gerativo.responder(self.cliente, texto, achados)
                _log.info(
                    "resposta gerada",
                    extra={"tamanho": len(texto), "citacoes": len(resposta.citacoes)},
                )
                return resposta
            except gerativo.SemCitacao:
                motivo = "o modelo respondeu sem citar documento"
            except gerativo.RespostaInterrompida as erro:
                motivo = str(erro)
            except anthropic.RateLimitError:
                motivo = "limite de requisições da API"
            except anthropic.APIStatusError as erro:
                motivo = f"erro da API ({erro.status_code})"
            except anthropic.APIConnectionError:
                motivo = "sem conexão com a API"

        resposta = extrativo.responder(texto, achados)
        _log.info("resposta extrativa", extra={"tamanho": len(texto), "motivo": motivo})
        return Resposta(resposta.texto, resposta.modo, resposta.citacoes, motivo)
