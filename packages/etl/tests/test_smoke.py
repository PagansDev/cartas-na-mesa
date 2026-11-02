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
