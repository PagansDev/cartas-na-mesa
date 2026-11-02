import pytest

from etl.privacy import cpf_hash


def test_hash_estavel_e_sem_cpf_em_claro():
    h = cpf_hash("123.456.789-09", key="k")
    assert h == cpf_hash("12345678909", key="k")
    assert "12345678909" not in h
    assert h != cpf_hash("12345678909", key="outra")


def test_cpf_mascarado_ou_invalido_vira_none():
    assert cpf_hash("00000000000", key="k") is None
    assert cpf_hash("", key="k") is None
    assert cpf_hash(None, key="k") is None


def test_sem_chave_falha(monkeypatch):
    monkeypatch.delenv("CPF_HASH_KEY", raising=False)
    with pytest.raises(RuntimeError, match="CPF_HASH_KEY"):
        cpf_hash("12345678909")
