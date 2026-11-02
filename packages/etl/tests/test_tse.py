from datetime import date
from pathlib import Path

import pytest

from etl.camara.arquivos import Arquivo
from etl.config import LEGISLATURAS
from etl.tse import arquivos, cruzamento
from etl.tse.cruzamento import Cruzamento, Pessoa, nome_compativel

FIXTURES = Path(__file__).parent / "fixtures" / "tse"
# A fixture tem o CPF mascarado (zeros); este é inventado, só para exercitar o hash.
CPF_FICTICIO = "12345678901"


@pytest.fixture
def tse(tmp_path, monkeypatch):
    """Cruzamento lendo as fixtures reais do CE 2022, convertidas para UTF-8 como na extração."""

    def baixar(fetcher, conjunto, ano):
        texto = (FIXTURES / f"{conjunto}_2022_CE.csv").read_text(encoding="latin-1")
        if conjunto == "consulta_cand":
            texto = texto.replace('"00000000000"', f'"{CPF_FICTICIO}"')
        csv = tmp_path / f"{conjunto}.csv"
        csv.write_text(texto, encoding="utf-8")
        return Arquivo(arquivos.url(conjunto, ano), csv, "2026-11-01T06:20:09Z")

    monkeypatch.setattr(arquivos, "baixar", baixar)
    monkeypatch.setattr(cruzamento, "eleicoes", lambda casa, leg: [2022])
    return Cruzamento(None, LEGISLATURAS[57])


def test_cruza_pelo_cpf_e_soma_os_bens(tse):
    (c,) = tse.candidaturas(
        "camara", Pessoa("Outro Nome Qualquer", None, "SP", cpf="123.456.789-01")
    )
    assert (c.cruzamento, c.eleicao, c.cargo, c.numero) == ("cpf", 2022, "DEPUTADO FEDERAL", "1333")
    assert (c.situacao, c.resultado, c.partido) == ("DEFERIDO", "ELEITO POR MÉDIA", "PT")
    assert c.declarou_bens is True
    assert c.source_url.endswith("consulta_cand_2022.zip")
    # Oito bens na fixture; vírgula decimal convertida.
    assert c.bens.quantidade == 8
    assert c.bens.total == pytest.approx(407658.34)
    assert c.bens.por_tipo["Casa"] == pytest.approx(117566.70)
    assert next(iter(c.bens.por_tipo)) == "Outros fundos"  # maior valor primeiro


def test_sem_cpf_cruza_por_nascimento_uf_e_nome(tse):
    """O nome da Câmara é mais curto que o do TSE: José Airton Félix Cirilo (da Silva)."""
    pessoa = Pessoa("José Airton Félix Cirilo", date(1957, 2, 21), "CE")
    (c,) = tse.candidaturas("camara", pessoa)
    assert c.cruzamento == "nome_nascimento"


@pytest.mark.parametrize(
    "pessoa",
    [
        Pessoa("José Airton Félix Cirilo", date(1957, 2, 22), "CE"),  # outro nascimento
        Pessoa("José Airton Félix Cirilo", date(1957, 2, 21), "PI"),  # outra UF
        Pessoa("Joaquim Airton Cirilo", date(1957, 2, 21), "CE"),  # outro primeiro nome
    ],
)
def test_sem_cpf_nao_cruza_com_dado_divergente(tse, pessoa):
    assert tse.candidaturas("camara", pessoa) == []


def test_cpf_divergente_nao_vira_cruzamento(tse):
    pessoa = Pessoa("Fulano", None, "CE", cpf="98765432100")
    assert tse.candidaturas("camara", pessoa) == []


def test_cargo_de_outra_casa_fica_de_fora(tse):
    assert tse.candidaturas("senado", Pessoa("x", None, "CE", cpf=CPF_FICTICIO)) == []


def test_cpf_em_claro_nao_fica_na_tabela(tse):
    assert "cpf" not in tse.candidatos.columns
    assert CPF_FICTICIO not in tse.candidatos.write_csv()


def test_nome_compativel():
    assert nome_compativel("Paulo Renato Paim", "PAULO RENATO PAIM")
    assert nome_compativel("José Airton Félix Cirilo", "JOSE AIRTON FELIX CIRILO DA SILVA")
    assert not nome_compativel("Paulo Paim", "PAULO PIMENTA")
    assert not nome_compativel("", "PAULO PAIM")


def test_eleicoes_por_casa():
    leg = LEGISLATURAS[57]
    assert cruzamento.eleicoes("camara", leg) == [2022]
    assert cruzamento.eleicoes("senado", leg) == [2018, 2022]
