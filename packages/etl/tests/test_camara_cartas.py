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

    (ano,) = cartas.gastos(None, "141464", LEG57)
    assert ano.ano == 2025
    assert ano.total == pytest.approx(37048.18)
    assert ano.deputados_na_mediana == 2
    assert ano.source_url == fixture.url
