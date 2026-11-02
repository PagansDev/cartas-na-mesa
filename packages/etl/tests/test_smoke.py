import pytest

import etl
from etl import __main__ as cli


def test_package_has_version():
    assert etl.__version__ == "0.1.0"


def test_cli_rejeita_comando_desconhecido():
    with pytest.raises(SystemExit):
        cli.main(["publicar"])


def test_build_sem_dados_brutos_nao_falha(tmp_path, monkeypatch, capsys):
    """Clone novo ou CI sem coleta: o build passa e o site segue com os mocks."""
    monkeypatch.setattr(cli, "RAW_DIR", tmp_path)
    assert cli.main(["build"]) == 0
    assert "data/raw/ vazio" in capsys.readouterr().out


def test_casa_sem_coleta_fica_fora_sem_derrubar_o_build(tmp_path, monkeypatch):
    from etl import build
    from etl.http import SemCache
    from etl.models import IndiceItem

    item = IndiceItem(
        id="camara-1",
        casa="camara",
        nome="A",
        partido="X",
        uf="CE",
        foto_url=None,
        em_exercicio=True,
    )

    def senado_sem_coleta(*args):
        raise SemCache("sem cache para /votacao")

    def tse_sem_coleta(*args):
        raise SemCache("sem cache para consulta_cand_2022.zip")

    monkeypatch.setattr(build, "CARDS_DIR", tmp_path)
    monkeypatch.setattr(build, "Cruzamento", tse_sem_coleta)
    monkeypatch.setattr(
        build, "CASAS", {"câmara": lambda *a: ([item], 2), "senado": senado_sem_coleta}
    )
    destino, pendencias = build.construir(None, 57, log=lambda m: None)

    # 2 deputados pendentes + o Senado inteiro + o TSE (cartas saem sem candidaturas)
    assert pendencias == 4
    assert (destino / "index.json").read_text().count('"camara-1"') == 1


def test_estrito_falha_com_pendencias(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "RAW_DIR", tmp_path)
    (tmp_path / "x" / "y").mkdir(parents=True)
    from etl import build

    monkeypatch.setattr(build, "construir", lambda fetcher, leg: (tmp_path, 5))
    assert cli.main(["build"]) == 0
    assert cli.main(["build", "--estrito"]) == 1
