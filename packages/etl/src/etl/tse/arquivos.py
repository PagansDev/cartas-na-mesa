"""Arquivos do TSE: um ZIP por conjunto e eleição, com um CSV por UF e um `BRASIL` com tudo.

Formato: latin-1, separador `;`, tudo entre aspas, valor ausente como `#NULO` ou `#NE`. Na
extração o CSV é convertido para UTF-8 uma vez, e a leitura vira um `scan_csv` comum.
"""

import zipfile

import polars as pl

from etl.camara.arquivos import Arquivo
from etl.http import Fetcher

BASE = "https://cdn.tse.jus.br/estatistica/sead/odsele"
CONJUNTOS = ("consulta_cand", "consulta_cand_complementar", "bem_candidato")
NULOS = ["#NULO", "#NE", "#NULO#"]


def url(conjunto: str, ano: int) -> str:
    return f"{BASE}/{conjunto}/{conjunto}_{ano}.zip"


def baixar(fetcher: Fetcher, conjunto: str, ano: int) -> Arquivo:
    origem = url(conjunto, ano)
    path, fetched_at = fetcher.download(origem)
    csv = path.with_name(f"{conjunto}_{ano}_BRASIL.utf8.csv")
    if not csv.exists() or csv.stat().st_mtime < path.stat().st_mtime:
        with zipfile.ZipFile(path) as z:
            (member,) = [n for n in z.namelist() if n.upper().endswith("_BRASIL.CSV")]
            tmp = csv.with_suffix(".part")
            tmp.write_text(z.read(member).decode("latin-1"), encoding="utf-8")
            tmp.replace(csv)
    return Arquivo(origem, csv, fetched_at)


def ler(arquivo: Arquivo) -> pl.LazyFrame:
    return pl.scan_csv(arquivo.path, separator=";", infer_schema=False, null_values=NULOS)
