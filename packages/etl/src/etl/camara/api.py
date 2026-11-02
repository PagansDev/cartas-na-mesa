"""Acesso à API v2 da Câmara: envelope `{"dados", "links"}` e paginação por `rel="next"`."""

from collections.abc import Iterator
from typing import Any

from etl.http import Cached, Fetcher

BASE = "https://dadosabertos.camara.leg.br/api/v2"


def get(fetcher: Fetcher, path: str, params: dict[str, Any] | None = None) -> Cached:
    return fetcher.get_json(f"{BASE}{path}", params)


def paginate(
    fetcher: Fetcher, path: str, params: dict[str, Any] | None = None, *, itens: int | None = 100
) -> Iterator[tuple[dict[str, Any], Cached]]:
    """Itera os itens de todas as páginas, cada um com a página (URL e `fetched_at`) de origem.

    Segue o link `next` em vez de calcular páginas: o máximo de `itens` varia por endpoint, e
    alguns (`/historico`, `/eventos/{id}/deputados`) recusam o parâmetro com HTTP 400.
    """
    extra = {"itens": itens} if itens else {}
    page = fetcher.get_json(f"{BASE}{path}", {**(params or {}), **extra})
    while True:
        for item in page.body["dados"]:
            yield item, page
        links = page.body.get("links", [])
        nxt = next((link["href"] for link in links if link["rel"] == "next"), None)
        if not nxt:
            return
        page = fetcher.get_json(nxt)
