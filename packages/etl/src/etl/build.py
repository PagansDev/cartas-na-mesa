"""Build de uma legislatura: Câmara e Senado em `data/cards/{legislatura}/`, com índice único."""

import shutil
from pathlib import Path

from etl.camara import cartas as camara
from etl.config import CARDS_DIR, LEGISLATURAS
from etl.http import Fetcher, SemCache
from etl.saida import gravar_json
from etl.senado import cartas as senado
from etl.tse.cruzamento import Cruzamento

CASAS = {"câmara": camara.gravar, "senado": senado.gravar}


def construir(fetcher: Fetcher, legislatura: int, log=print) -> tuple[Path, int]:
    """Constrói o que der com o que está em `data/raw/` e devolve o total de pendências.

    Coleta incompleta não derruba o build: a casa sem dados da casa inteira fica de fora, e o
    parlamentar sem dados fica sem carta (ou sem discursos), sempre com aviso.
    """
    destino = CARDS_DIR / str(legislatura)
    if destino.exists():
        shutil.rmtree(destino)  # nada de carta velha de quem saiu da lista
    indice = []
    pendencias = 0
    try:
        tse = Cruzamento(fetcher, LEGISLATURAS[legislatura])
    except SemCache as e:
        log(f"tse: coleta incompleta, cartas sem candidaturas ({e})")
        tse = None
        pendencias += 1
    for nome, gravar in CASAS.items():
        try:
            itens, pendentes = gravar(fetcher, legislatura, destino, log, tse)
        except SemCache as e:
            log(f"{nome}: coleta incompleta, casa fora deste build ({e})")
            pendencias += 1
            continue
        indice += itens
        pendencias += pendentes
    gravar_json(destino / "index.json", sorted(indice, key=lambda i: (i.nome, i.id)))
    return destino, pendencias
