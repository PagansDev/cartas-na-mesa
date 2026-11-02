"""Acesso às APIs do Senado.

Dois estilos convivem: os serviços antigos (`/senador/...`) vêm de XML convertido, com números
como texto e listas que viram objeto quando têm um item só; os novos (`/processo`, `/votacao`)
são JSON puro, sem paginação, limitados a 1 ano por consulta.
"""

from datetime import date
from typing import Any

from etl.config import Legislatura
from etl.http import Cached, Fetcher

BASE = "https://legis.senado.leg.br/dadosabertos"
CEAPS = "https://adm.senado.gov.br/adm-dadosabertos/api/v1/senadores/despesas_ceaps/{ano}"


def get(fetcher: Fetcher, path: str, params: dict[str, Any] | None = None) -> Cached:
    return fetcher.get_json(f"{BASE}{path}", params)


def lista(valor: Any) -> list:
    """XML convertido: zero itens = ausente, um item = objeto, vários = lista."""
    if valor is None:
        return []
    return valor if isinstance(valor, list) else [valor]


def janelas(leg: Legislatura) -> list[tuple[date, date]]:
    """Uma janela por ano civil da legislatura (a API limita a 1 ano por consulta).

    A janela vai até 31/12 mesmo no ano corrente: a URL fica estável, e coleta e build acham o
    mesmo cache. Atualizar o ano corrente é papel da coleta periódica (Etapa 7).
    """
    return [
        (max(leg.inicio, date(ano, 1, 1)), min(leg.fim, date(ano, 12, 31))) for ano in leg.anos()
    ]
