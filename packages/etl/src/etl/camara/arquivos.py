"""Arquivos em lote da Câmara: um CSV por conjunto e ano, mais eficientes que a API para a carga.

Formato: UTF-8 com BOM, separador `;`, tudo entre aspas. Lemos tudo como texto e convertemos
coluna a coluna onde precisa, para não depender da inferência de tipos.
"""

import zipfile
from dataclasses import dataclass
from pathlib import Path

import polars as pl

from etl.http import Fetcher

BASE = "https://dadosabertos.camara.leg.br/arquivos"
COTA = "https://www.camara.leg.br/cotas/Ano-{ano}.csv.zip"


@dataclass(frozen=True)
class Arquivo:
    url: str
    path: Path
    fetched_at: str


def _strip_bom(cols: list[str]) -> list[str]:
    return [c.lstrip("﻿") for c in cols]


def baixar(fetcher: Fetcher, conjunto: str, ano: int) -> Arquivo:
    url = f"{BASE}/{conjunto}/csv/{conjunto}-{ano}.csv"
    path, fetched_at = fetcher.download(url)
    return Arquivo(url, path, fetched_at)


def baixar_cota(fetcher: Fetcher, ano: int) -> Arquivo:
    url = COTA.format(ano=ano)
    path, fetched_at = fetcher.download(url)
    csv = path.with_suffix("")  # Ano-2025.csv.zip -> Ano-2025.csv
    if not csv.exists() or csv.stat().st_mtime < path.stat().st_mtime:
        with zipfile.ZipFile(path) as z:
            (member,) = z.namelist()
            csv.write_bytes(z.read(member))
    return Arquivo(url, csv, fetched_at)


def ler(arquivo: Arquivo) -> pl.LazyFrame:
    return pl.scan_csv(
        arquivo.path,
        separator=";",
        infer_schema=False,
        with_column_names=_strip_bom,
        encoding="utf8-lossy",
    )
