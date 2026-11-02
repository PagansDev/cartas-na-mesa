"""Coleta da Câmara: grava em `data/raw/` tudo o que a construção das cartas vai ler.

Arquivos em lote cobrem a casa inteira por ano; a API completa o que só existe por deputado.
"""

from etl.camara import api, arquivos
from etl.config import LEGISLATURAS
from etl.http import Fetcher

CONJUNTOS = [
    "proposicoes",
    "proposicoesAutores",
    "proposicoesTemas",
    "votacoes",
    "votacoesVotos",
    "votacoesProposicoes",
    "eventos",
    "eventosPresencaDeputados",
]


def coletar_lote(fetcher: Fetcher, legislatura: int, log=print) -> None:
    for ano in LEGISLATURAS[legislatura].anos():
        for conjunto in CONJUNTOS:
            a = arquivos.baixar(fetcher, conjunto, ano)
            log(f"lote {conjunto}-{ano}: {a.path.stat().st_size / 1e6:.0f} MB")
        a = arquivos.baixar_cota(fetcher, ano)
        log(f"cota {ano}: {a.path.stat().st_size / 1e6:.0f} MB")
    api.get(fetcher, "/referencias/proposicoes/codTema")


def coletar_deputado(fetcher: Fetcher, deputado_id: int, legislatura: int, log=print) -> None:
    api.get(fetcher, f"/deputados/{deputado_id}")
    api.get(fetcher, f"/deputados/{deputado_id}/historico")  # sem paginação: não aceita `itens`
    n = sum(
        1
        for _ in api.paginate(
            fetcher, f"/deputados/{deputado_id}/discursos", {"idLegislatura": legislatura}
        )
    )
    log(f"deputado {deputado_id}: {n} discursos na legislatura {legislatura}")
