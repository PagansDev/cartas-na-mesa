"""Coleta do TSE: os ZIPs das eleições que deram mandato na legislatura."""

from etl.config import LEGISLATURAS
from etl.http import Fetcher
from etl.tse import arquivos
from etl.tse.cruzamento import CARGOS, eleicoes


def coletar(fetcher: Fetcher, legislatura: int, log=print) -> None:
    leg = LEGISLATURAS[legislatura]
    for ano in sorted({a for casa in CARGOS for a in eleicoes(casa, leg)}):
        for conjunto in arquivos.CONJUNTOS:
            arquivos.baixar(fetcher, conjunto, ano)
            log(f"tse {conjunto} {ano}: ok")
