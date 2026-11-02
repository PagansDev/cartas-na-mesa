import json
from datetime import date
from pathlib import Path

import pytest

from etl.config import LEGISLATURAS
from etl.http import Cached
from etl.senado import api, cartas

FIXTURES = Path(__file__).parent / "fixtures" / "senado"
LEG57 = LEGISLATURAS[57]


def carregar(nome):
    return json.loads((FIXTURES / nome).read_text())


@pytest.fixture
def uma_janela(monkeypatch):
    monkeypatch.setattr(api, "janelas", lambda leg: [(date(2025, 1, 1), date(2025, 12, 31))])


def responde(monkeypatch, corpo):
    monkeypatch.setattr(
        api, "get", lambda fetcher, path, params=None: Cached(f"u{path}", "t", corpo)
    )


def test_periodos_exercicio_titular():
    mandatos = carregar("mandatos.json")["MandatoParlamentar"]["Parlamentar"]["Mandatos"]
    periodos = cartas.periodos_exercicio(
        api.lista(mandatos["Mandato"]), LEG57, ate=date(2026, 11, 1)
    )
    assert [(p.inicio, p.fim) for p in periodos] == [(LEG57.inicio, date(2026, 11, 1))]


def test_periodos_exercicio_suplente_que_volta_a_assumir():
    """Estrutura real de /senador/5917/mandatos: um exercício vira objeto quando é único."""
    mandato = {
        "PrimeiraLegislaturaDoMandato": {"NumeroLegislatura": "56"},
        "SegundaLegislaturaDoMandato": {"NumeroLegislatura": "57"},
        "Exercicios": {
            "Exercicio": [
                {"DataInicio": "2023-09-04"},
                {"DataInicio": "2022-12-07", "DataFim": "2023-09-04"},
            ]
        },
    }
    periodos = cartas.periodos_exercicio([mandato], LEG57, ate=date(2026, 11, 1))
    # 2022-12-07 a 2023-09-04 cortado no início da legislatura e unido ao exercício seguinte.
    assert [(p.inicio, p.fim) for p in periodos] == [(LEG57.inicio, date(2026, 11, 1))]


def test_votacao_lista_os_81_com_motivo(monkeypatch, uma_janela):
    responde(monkeypatch, carregar("votacao_sessao.json"))
    tabela, votos, _ = cartas.votacoes(None, LEG57)

    assert list(tabela.itens) == ["7015"]
    assert tabela.itens["7015"].source_url.endswith("codigoSessao=513326")
    assert votos.height == 81
    paim = votos.filter(cartas.pl.col("sen") == "825").row(0, named=True)
    assert paim["voto"] == "Sim"


def test_presenca_pelas_votacoes_nominais(monkeypatch, uma_janela):
    responde(monkeypatch, carregar("votacao_sessao.json"))
    _, votos, fontes = cartas.votacoes(None, LEG57)
    pres = cartas.presenca(votos, fontes)

    # Na sessão 513326: 70 Sim, 1 Abstenção, 1 presidente e 1 P-NRV estão presentes;
    # 7 em atividade parlamentar (AP) e 1 de licença saúde (LS), não.
    presentes = sum(p[0].presentes for p in pres.values())
    assert (len(pres), presentes) == (81, 73)
    assert pres["825"][0].base == "votacoes_nominais"
    assert pres["825"][0].source_url == "u/votacao"  # a consulta do ano, não um modelo de URL


def test_autor_principal_e_tipos_que_nao_sao_norma(monkeypatch, uma_janela):
    """Três requerimentos reais (RQS): Leila Barros é a primeira autora em dois."""
    responde(monkeypatch, carregar("processos.json"))
    normas, outras, _ = cartas.proposicoes(None, "5894", "Leila Barros", LEG57)
    assert normas == []
    (rqs,) = outras
    assert (rqs.sigla_tipo, rqs.autoria_principal, rqs.coautoria) == ("RQS", 2, 1)


def test_ceaps_soma_valor_reembolsado(monkeypatch):
    corpo = carregar("ceaps.json")
    monkeypatch.setattr(type(LEG57), "anos", lambda self, hoje=None: [2025])

    class F:
        def get_json(self, url):
            return Cached(url, "t", corpo)

    (ano,) = cartas.gastos(F(), LEG57)["825"]
    assert ano.total == pytest.approx(11887.97)
    assert ano.parlamentares_na_mediana == 1


def test_uf_vem_do_mandato_da_legislatura():
    """Quem saiu do cargo vem sem `UfParlamentar` no cadastro; o mandato sempre traz."""
    mandatos = [
        {"PrimeiraLegislaturaDoMandato": {"NumeroLegislatura": "55"}, "UfParlamentar": "SP"},
        {
            "PrimeiraLegislaturaDoMandato": {"NumeroLegislatura": "56"},
            "SegundaLegislaturaDoMandato": {"NumeroLegislatura": "57"},
            "UfParlamentar": "MG",
        },
    ]
    assert cartas.uf_do_mandato(mandatos, LEG57) == "MG"
    assert cartas.uf_do_mandato(mandatos[:1], LEG57) is None
