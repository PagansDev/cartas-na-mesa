"""Coleta da Câmara: grava em `data/raw/` tudo o que a construção das cartas vai ler.

Arquivos em lote cobrem a casa inteira por ano; a API completa o que só existe por deputado.
"""

import threading
from concurrent.futures import ThreadPoolExecutor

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


def _em_paralelo(nome: str, fn, ids: list[int], log, workers: int, desistir_apos: int) -> list[int]:
    """Roda `fn` para cada deputado; falha em um não derruba os outros.

    Se `desistir_apos` falhas seguidas acontecerem, o endpoint provavelmente está fora do ar:
    o resto é pulado em vez de gastar minutos de retries por deputado. Devolve quem faltou.
    """
    falhas: list[int] = []
    seguidas = 0
    lock = threading.Lock()

    def um(dep: int) -> None:
        nonlocal seguidas
        if seguidas >= desistir_apos:
            with lock:
                falhas.append(dep)
            return
        try:
            fn(dep)
        except Exception as e:  # noqa: BLE001 - qualquer falha vira pendência, não aborto
            with lock:
                falhas.append(dep)
                seguidas += 1
            log(f"{nome} {dep}: {e}")
        else:
            with lock:
                seguidas = 0

    with ThreadPoolExecutor(workers) as pool:
        for i, _ in enumerate(pool.map(um, ids), 1):
            if i % 100 == 0 or i == len(ids):
                log(f"{nome}: {i}/{len(ids)} ({len(falhas)} pendentes)")
    return sorted(falhas)


def coletar_deputados(fetcher: Fetcher, legislatura: int, log=print, workers: int = 4) -> list[int]:
    """Histórico e discursos de cada deputado da legislatura (só existem na API).

    Poucas threads em paralelo: a API não publica limite, mas responde devagar e corta em ~15s
    com HTTP 504. O `Fetcher` mantém o ritmo mínimo entre requisições para todas elas juntas.
    Devolve os deputados com alguma pendência; rodar de novo só busca o que falta no cache.
    """
    from etl.camara.cartas import deputados

    leg = LEGISLATURAS[legislatura]
    ids = [d["id"] for d, _ in deputados(fetcher, leg)]
    log(f"{len(ids)} deputados na legislatura {legislatura}")

    def historico(dep: int) -> None:
        api.get(fetcher, f"/deputados/{dep}/historico")  # sem paginação: não aceita `itens`

    def discursos(dep: int) -> None:
        params = {"idLegislatura": legislatura}
        for _ in api.paginate(fetcher, f"/deputados/{dep}/discursos", params):
            pass

    pendentes = _em_paralelo("historico", historico, ids, log, workers, desistir_apos=20)
    pendentes += _em_paralelo("discursos", discursos, ids, log, workers, desistir_apos=8)
    return sorted(set(pendentes))
