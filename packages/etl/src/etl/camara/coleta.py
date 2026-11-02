"""Coleta da Câmara: grava em `data/raw/` tudo o que a construção das cartas vai ler.

Arquivos em lote cobrem a casa inteira por ano; a API completa o que só existe por deputado.
"""

from etl.camara import api, arquivos
from etl.config import LEGISLATURAS
from etl.http import Fetcher
from etl.paralelo import em_paralelo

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


def coletar_deputados(fetcher: Fetcher, legislatura: int, log=print, workers: int = 4) -> list[int]:
    """Cadastro, histórico e discursos de cada deputado da legislatura (só existem na API).

    O cadastro traz o CPF (o arquivo em lote `deputados.csv` vem com a coluna vazia), usado só
    para cruzar com o TSE e nunca copiado para fora de `data/raw/`.

    Poucas threads em paralelo: a API não publica limite, mas responde devagar e corta em ~15s
    com HTTP 504. O `Fetcher` mantém o ritmo mínimo entre requisições para todas elas juntas.
    Devolve os deputados com alguma pendência; rodar de novo só busca o que falta no cache.
    """
    from etl.camara.cartas import deputados

    leg = LEGISLATURAS[legislatura]
    ids = [d["id"] for d, _ in deputados(fetcher, leg)]
    log(f"{len(ids)} deputados na legislatura {legislatura}")

    def historico(dep: int) -> None:
        api.get(fetcher, f"/deputados/{dep}")
        api.get(fetcher, f"/deputados/{dep}/historico")  # sem paginação: não aceita `itens`

    def discursos(dep: int) -> None:
        params = {"idLegislatura": legislatura}
        for _ in api.paginate(fetcher, f"/deputados/{dep}/discursos", params):
            pass

    pendentes = em_paralelo("historico", historico, ids, log, workers, desistir_apos=20)
    pendentes += em_paralelo("discursos", discursos, ids, log, workers, desistir_apos=8)
    return sorted(set(pendentes))
