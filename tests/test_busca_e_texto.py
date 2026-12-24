from __future__ import annotations

import math
from pathlib import Path

import pytest

from assistente_dados.application.indice import Indice, Modo
from assistente_dados.domain.recuperacao import BM25, Trecho, fundir_por_posicao, ordem
from assistente_dados.domain.texto import frases, tokens
from assistente_dados.infrastructure.corpus import ArquivoRecusado, carregar, conferir, dividir


def _trechos(*textos: str) -> list[Trecho]:
    return [Trecho(i, f"doc{i}.md", f"titulo {i}", t) for i, t in enumerate(textos)]


class TestTexto:
    def test_tira_acento_caixa_e_palavra_vazia(self):
        assert tokens("A Recuperação DA carteira") == ["recuperacao", "carteira"]

    def test_frase_quebrada_no_markdown_volta_inteira(self):
        texto = "Esta frase foi quebrada\nno meio pelo editor de texto.\n\n- item de lista com texto suficiente"
        assert frases(texto) == [
            "Esta frase foi quebrada no meio pelo editor de texto.",
            "item de lista com texto suficiente",
        ]

    def test_tabela_e_codigo_ficam_de_fora(self):
        assert frases("| a | b |\n```\ncodigo grande aqui dentro\n```") == []


class TestBM25:
    def test_termo_raro_pesa_mais(self):
        bm25 = BM25([["cobranca", "rls"], ["cobranca"], ["cobranca"]])
        assert bm25.idf("rls") > bm25.idf("cobranca")

    def test_documento_com_o_termo_vence(self):
        notas = BM25([["cobranca", "rls"], ["painel"]]).notas(["rls"])
        assert notas[0] > 0 == notas[1]

    def test_termo_desconhecido_recebe_o_maior_idf(self):
        bm25 = BM25([["a1"], ["b2"]])
        assert bm25.idf("inexistente") == pytest.approx(math.log(1 + 2.5 / 0.5))

    def test_colecao_vazia_e_recusada(self):
        with pytest.raises(ValueError):
            BM25([])


def test_rrf_soma_as_duas_listas_e_desempata_pelo_indice():
    fundido = fundir_por_posicao([[0, 1, 2], [1, 0, 2]], k=60)
    assert [i for i, _ in fundido] == [0, 1, 2]
    assert fundido[0][1] == pytest.approx(1 / 61 + 1 / 62)


def test_ordem_e_deterministica():
    assert ordem([1.0, 3.0, 3.0]) == [1, 2, 0]


class TestIndice:
    @pytest.fixture
    def indice(self):
        return Indice(
            _trechos(
                "A segurança em nível de linha nega acesso a quem não está cadastrado.",
                "O fan-out multiplica linhas quando o JOIN junta itens e pagamentos.",
                "A previsão de energia solar usa a persistência como referência.",
            )
        )

    @pytest.mark.parametrize("modo", list(Modo))
    def test_cada_modo_acha_o_assunto(self, indice, modo):
        assert indice.buscar("fan-out no JOIN", k=1, modo=modo)[0].trecho.id == 1

    def test_caractere_tolera_erro_de_digitacao(self, indice):
        assert indice.buscar("persistensia solr", k=1, modo=Modo.caractere)[0].trecho.id == 2

    def test_cobertura_baixa_para_pergunta_fora_do_assunto(self, indice):
        pergunta = "receita de bolo de cenoura"
        assert indice.cobertura(pergunta, indice.buscar(pergunta)) < 0.45

    def test_indice_vazio_e_recusado(self):
        with pytest.raises(ValueError):
            Indice([])


class TestCorpus:
    def test_divide_pelos_titulos_mantendo_o_caminho(self):
        secoes = dividir(
            "# Projeto\nintro\n## Parte A\ntexto a\n### Detalhe\ntexto d\n## Parte B\ntexto b"
        )
        assert [t for t, _ in secoes] == [
            "Projeto",
            "Projeto > Parte A",
            "Projeto > Parte A > Detalhe",
            "Projeto > Parte B",
        ]

    def test_titulo_dentro_de_codigo_nao_divide(self):
        assert len(dividir("# T\n```\n# comentário de shell\n```\nfim")) == 1

    def test_so_markdown_dentro_da_raiz(self, tmp_path):
        (tmp_path / "ok.md").write_text("# Ok\ntexto", encoding="utf-8")
        (tmp_path / "x.py").write_text("print()", encoding="utf-8")
        with pytest.raises(ArquivoRecusado):
            conferir(tmp_path, tmp_path / "x.py")
        fora = tmp_path.parent / "fora.md"
        fora.write_text("x", encoding="utf-8")
        with pytest.raises(ArquivoRecusado):
            conferir(tmp_path, fora)

    def test_carrega_a_documentacao_real(self):
        raiz = Path(__file__).resolve().parents[1] / "corpus"
        trechos = carregar(raiz)
        assert len({t.fonte for t in trechos}) >= 20
        assert all(t.fonte.endswith(".md") for t in trechos)

    def test_documentacao_do_proprio_assistente_fica_fora(self):
        """Regressão do vazamento: a doc do Assistente com RAG cita as perguntas de avaliação."""
        raiz = Path(__file__).resolve().parents[1] / "corpus"
        assert not any(t.fonte.startswith("p10-") for t in carregar(raiz))
