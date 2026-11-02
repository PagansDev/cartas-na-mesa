"""Coleta do Senado: grava em `data/raw/` tudo o que a construção das cartas vai ler.

O Senado não tem arquivos em lote. Votações e despesas vêm da casa inteira por ano; o resto,
por senador. A API pede no máximo 10 req/s, e o `Fetcher` fica bem abaixo disso.
"""

from datetime import date

from etl.config import LEGISLATURAS, Legislatura
from etl.http import Fetcher
from etl.paralelo import em_paralelo
from etl.senado import api


def senadores(fetcher: Fetcher, leg: Legislatura) -> list[str]:
    """Códigos de todos com mandato na legislatura, inclusive suplentes que nunca assumiram."""
    body = api.get(fetcher, f"/senador/lista/legislatura/{leg.numero}").body
    parlamentares = api.lista(body["ListaParlamentarLegislatura"]["Parlamentares"]["Parlamentar"])
    return sorted({p["IdentificacaoParlamentar"]["CodigoParlamentar"] for p in parlamentares})


def params_discursos(inicio: date, fim: date) -> dict:
    return {"dataInicio": inicio.strftime("%Y%m%d"), "dataFim": fim.strftime("%Y%m%d")}


def params_processos(codigo: str, inicio: date, fim: date) -> dict:
    return {
        "codigoParlamentarAutor": codigo,
        "dataInicioApresentacao": inicio.isoformat(),
        "dataFimApresentacao": fim.isoformat(),
    }


def coletar(fetcher: Fetcher, legislatura: int, log=print, workers: int = 4) -> list[str]:
    """Devolve os senadores com alguma pendência; rodar de novo só busca o que falta."""
    leg = LEGISLATURAS[legislatura]
    janelas = api.janelas(leg)

    for inicio, fim in janelas:
        n = len(api.get(fetcher, "/votacao", {"dataInicio": inicio, "dataFim": fim}).body)
        log(f"senado votações {inicio.year}: {n}")
    for ano in leg.anos():
        n = len(fetcher.get_json(api.CEAPS.format(ano=ano)).body)
        log(f"senado CEAPS {ano}: {n} despesas")

    codigos = senadores(fetcher, leg)
    log(f"{len(codigos)} senadores com mandato na legislatura {legislatura}")

    def cadastro(codigo: str) -> None:
        api.get(fetcher, f"/senador/{codigo}")
        api.get(fetcher, f"/senador/{codigo}/mandatos")

    def atuacao(codigo: str) -> None:
        for inicio, fim in janelas:
            api.get(fetcher, f"/senador/{codigo}/discursos", params_discursos(inicio, fim))
            api.get(fetcher, "/processo", params_processos(codigo, inicio, fim))

    pendentes = em_paralelo("senado cadastro", cadastro, codigos, log, workers, desistir_apos=20)
    pendentes += em_paralelo("senado atuação", atuacao, codigos, log, workers, desistir_apos=8)
    return sorted(set(pendentes))
