import httpx
import pytest

from etl.http import Fetcher, cache_path


def make_fetcher(tmp_path, handler, **kw):
    client = httpx.Client(transport=httpx.MockTransport(handler))
    return Fetcher(tmp_path, client=client, min_interval=0, **kw)


def test_get_json_grava_cache_e_nao_volta_a_rede(tmp_path):
    calls = []

    def handler(request):
        calls.append(str(request.url))
        return httpx.Response(200, json={"dados": [1, 2]})

    f = make_fetcher(tmp_path, handler)
    first = f.get_json("https://exemplo.gov.br/api/x", {"b": 2, "a": 1})
    second = f.get_json("https://exemplo.gov.br/api/x", {"a": 1, "b": 2})

    assert len(calls) == 1
    assert first.body == second.body == {"dados": [1, 2]}
    assert first.url == "https://exemplo.gov.br/api/x?a=1&b=2"
    assert second.fetched_at == first.fetched_at
    assert cache_path(first.url, tmp_path).exists()


def test_retry_em_504_e_depois_sucesso(tmp_path, monkeypatch):
    monkeypatch.setattr("etl.http.time.sleep", lambda s: None)
    responses = iter(
        [httpx.Response(504), httpx.Response(504), httpx.Response(200, json={"ok": 1})]
    )
    f = make_fetcher(tmp_path, lambda r: next(responses))
    assert f.get_json("https://exemplo.gov.br/y").body == {"ok": 1}


def test_4xx_nao_tem_retry_nem_cache(tmp_path):
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(400, json={"erro": "intervalo maior que 3 meses"})

    f = make_fetcher(tmp_path, handler)
    with pytest.raises(httpx.HTTPStatusError):
        f.get_json("https://exemplo.gov.br/votacoes")
    assert len(calls) == 1
    assert not cache_path("https://exemplo.gov.br/votacoes", tmp_path).exists()


def test_offline_sem_cache_falha(tmp_path):
    f = make_fetcher(tmp_path, lambda r: httpx.Response(200, json={}), offline=True)
    with pytest.raises(RuntimeError, match="offline"):
        f.get_json("https://exemplo.gov.br/z")


def test_download_grava_arquivo_e_meta(tmp_path):
    f = make_fetcher(tmp_path, lambda r: httpx.Response(200, content=b"a;b\n1;2\n"))
    path, fetched_at = f.download("https://exemplo.gov.br/arquivos/x-2024.csv")
    assert path.read_bytes() == b"a;b\n1;2\n"
    assert path.with_name(path.name + ".meta.json").exists()
    assert f.download("https://exemplo.gov.br/arquivos/x-2024.csv")[1] == fetched_at
