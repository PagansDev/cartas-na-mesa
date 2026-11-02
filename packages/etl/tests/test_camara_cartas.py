import json
from datetime import date
from pathlib import Path

import pytest

from etl.camara import arquivos, cartas
from etl.config import LEGISLATURAS

FIXTURES = Path(__file__).parent / "fixtures" / "camara"
LEG57 = LEGISLATURAS[57]


def test_periodos_exercicio_titular_desde_a_posse():
    historico = json.loads((FIXTURES / "historico.json").read_text())["dados"]
    periodos = cartas.periodos_exercicio(historico, LEG57, ate=date(2026, 11, 1))
    assert [(p.inicio, p.fim) for p in periodos] == [(date(2023, 2, 1), date(2026, 11, 1))]


def test_periodos_exercicio_com_licenca():
    historico = [
        {"idLegislatura": 57, "dataHora": "2023-02-01T12:00", "situacao": "Exercício"},
        {"idLegislatura": 57, "dataHora": "2024-03-10T10:00", "situacao": "Licença"},
        {"idLegislatura": 57, "dataHora": "2024-07-01T10:00", "situacao": "Exercício"},
        {"idLegislatura": 56, "dataHora": "2019-02-01T12:00", "situacao": "Exercício"},
    ]
    periodos = cartas.periodos_exercicio(historico, LEG57, ate=date(2027, 5, 1))
    assert [(p.inicio, p.fim) for p in periodos] == [
        (date(2023, 2, 1), date(2024, 3, 10)),
        (date(2024, 7, 1), LEG57.fim),  # nunca passa do fim da legislatura
    ]


def test_gastos_seguem_a_regra_da_pagina_oficial(monkeypatch):
    """Janeiro/2025 do deputado de referência: a página oficial mostra R$ 37.048,18.

    A soma de `vlrLiquido` daria 28.954,18, porque a complementação do auxílio-moradia vem com
    valor líquido negativo; a página usa `vlrDocumento - vlrGlosa`.
    """
    fixture = arquivos.Arquivo(
        "https://exemplo/Ano-2025.csv.zip", FIXTURES / "cota_2025_jan.csv", "t"
    )
    monkeypatch.setattr(cartas.arquivos, "baixar_cota", lambda fetcher, ano: fixture)
    monkeypatch.setattr(type(LEG57), "anos", lambda self, hoje=None: [2025])

    por_dep = cartas.gastos(None, LEG57)
    (ano,) = por_dep["141464"]
    assert ano.ano == 2025
    assert ano.total == pytest.approx(37048.18)
    assert ano.parlamentares_na_mediana == 2
    assert ano.mediana_casa == pytest.approx((37048.18 + por_dep["204495"][0].total) / 2)
    assert ano.source_url == fixture.url


def test_periodo_que_comeca_e_termina_no_mesmo_dia_e_ignorado():
    historico = [
        {"idLegislatura": 57, "dataHora": "2024-05-02T10:00", "situacao": "Exercício"},
        {"idLegislatura": 57, "dataHora": "2024-05-02T18:00", "situacao": "Fim de Mandato"},
    ]
    assert cartas.periodos_exercicio(historico, LEG57, ate=date(2026, 1, 1)) == []


def test_resumo_proposicoes_separa_normas_dos_demais_tipos():
    def prop(i, tipo, principal):
        return cartas.Proposicao(
            id_oficial=str(i),
            sigla_tipo=tipo,
            numero="1",
            ano="2024",
            ementa="",
            temas=[],
            data_apresentacao=None,
            autor_principal=principal,
            situacao=None,
        )

    def outra(tipo, principal, coautoria):
        return cartas.OutrasProposicoes(
            sigla_tipo=tipo, descricao=tipo, autoria_principal=principal, coautoria=coautoria
        )

    normas = [prop(1, "PL", True), prop(2, "PEC", True), prop(3, "PL", True), prop(4, "PL", False)]
    r = cartas.resumo_proposicoes(
        cartas.ProposicoesDep(normas=normas, outras=[outra("REQ", 5, 2), outra("PRL", 900, 0)])
    )
    assert (r.autoria_principal, r.coautoria) == (3, 1)
    assert r.por_tipo_principal == {"PL": 2, "PEC": 1}
    assert (r.outras_autoria_principal, r.outras_coautoria) == (905, 2)


class LoteFixo:
    """Lote que devolve fixtures em vez de baixar arquivos."""

    def __init__(self, **arquivos_por_conjunto):
        self._arquivos = arquivos_por_conjunto

    def arquivos(self, conjunto):
        return self._arquivos[conjunto]


def test_presenca_ignora_sessao_sem_lista_publicada():
    """Três sessões reais de 2025: 75480 não tem lista de presença publicada, 76033 tem e o
    deputado 141464 não está nela, 80835 tem e ele está."""
    lote = LoteFixo(
        eventos=[arquivos.Arquivo("u/eventos", FIXTURES / "eventos_2025.csv", "t")],
        eventosPresencaDeputados=[
            arquivos.Arquivo("u/presenca", FIXTURES / "presenca_2025.csv", "t")
        ],
    )
    periodos = cartas.pl.DataFrame(
        {"dep": ["141464"], "inicio": [LEG57.inicio], "fim": [date(2026, 11, 1)]}
    )
    (ano,) = cartas.presenca(lote, periodos)["141464"]
    assert (ano.ano, ano.sessoes, ano.sessoes_sem_lista, ano.presentes) == (2025, 2, 1, 1)
    assert (ano.dias_com_sessao, ano.dias_presente) == (2, 1)
    assert ano.source_url == "u/presenca"


def test_presenca_respeita_periodo_de_exercicio():
    lote = LoteFixo(
        eventos=[arquivos.Arquivo("u/eventos", FIXTURES / "eventos_2025.csv", "t")],
        eventosPresencaDeputados=[
            arquivos.Arquivo("u/presenca", FIXTURES / "presenca_2025.csv", "t")
        ],
    )
    # Em exercício só até junho: a sessão de dezembro (80835) não conta.
    periodos = cartas.pl.DataFrame(
        {"dep": ["141464"], "inicio": [LEG57.inicio], "fim": [date(2025, 6, 30)]}
    )
    (ano,) = cartas.presenca(lote, periodos)["141464"]
    assert (ano.sessoes, ano.sessoes_sem_lista, ano.presentes) == (1, 1, 0)


class LoteDeVotos(LoteFixo):
    def ler(self, conjunto):
        (a,) = self.arquivos(conjunto)
        return arquivos.ler(a).with_columns(cartas.pl.lit(a.fetched_at).alias("_fetched_at"))


def test_votacoes_nominais_e_nao_votou():
    """Três votações reais do plenário em fev/2025: em 2162802-89 o deputado 141464 votou, em
    2438467-41 não votou (não aparece na lista) e 2458405-38 foi simbólica (sem votos)."""
    lote = LoteDeVotos(
        votacoes=[arquivos.Arquivo("u/votacoes", FIXTURES / "votacoes_2025.csv", "t1")],
        votacoesVotos=[arquivos.Arquivo("u/votos", FIXTURES / "votos_2025.csv", "t1")],
    )
    periodos = cartas.pl.DataFrame(
        {"dep": ["141464"], "inicio": [LEG57.inicio], "fim": [date(2026, 11, 1)]}
    )
    tabela, votos, por_ano = cartas.votacoes(lote, periodos)

    assert set(tabela.itens) == {"2162802-89", "2438467-41"}  # simbólica fica de fora
    assert dict(votos["141464"])["2438467-41"] == cartas.NAO_VOTOU
    assert dict(votos["141464"])["2162802-89"] != cartas.NAO_VOTOU
    assert por_ano.row(0, named=True) == {
        "dep": "141464",
        "ano": 2025,
        "nominais_em_exercicio": 2,
        "votou": 1,
    }
