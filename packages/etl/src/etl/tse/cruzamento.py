"""Cruzamento das cartas com as candidaturas do TSE.

- Câmara: pelo hash do CPF, que vem no cadastro `/deputados/{id}`. Sem CPF, cai na regra do
  Senado.
- Senado: a API não expõe CPF. O cruzamento usa data de nascimento + UF e exige nome civil
  compatível; mais de uma pessoa possível = sem cruzamento, para revisão manual. Nome sozinho
  não serve (homônimos e nomes abreviados: veja SOURCES.md).

O hash usa uma chave aleatória por execução, a menos que `CPF_HASH_KEY` exista. Nem o CPF nem o
hash saem deste processo, então a chave não precisa ser estável entre execuções.
"""

import os
import re
import secrets
import unicodedata
from dataclasses import dataclass
from datetime import date

import polars as pl

from etl.config import Legislatura
from etl.http import Fetcher
from etl.models import BensDeclarados, Candidatura
from etl.privacy import cpf_hash
from etl.tse import arquivos

CARGOS = {"camara": ("DEPUTADO FEDERAL",), "senado": ("SENADOR", "1º SUPLENTE", "2º SUPLENTE")}


def eleicoes(casa: str, leg: Legislatura) -> list[int]:
    """Eleições que deram mandato na legislatura. Senador tem mandato de 8 anos: duas eleições."""
    ano = leg.inicio.year - 1
    return [ano] if casa == "camara" else [ano - 4, ano]


def normalizar(nome: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return " ".join(re.sub(r"[^A-Za-z ]", " ", sem_acento).upper().split())


def nome_compativel(a: str, b: str) -> bool:
    """Mesmo primeiro nome e mesmo último sobrenome (o TSE às vezes traz um sobrenome a mais)."""
    x, y = normalizar(a).split(), normalizar(b).split()
    return bool(x and y) and x[0] == y[0] and (x[-1] == y[-1] or x[-1] in y or y[-1] in x)


@dataclass(frozen=True)
class Pessoa:
    nome_civil: str
    nascimento: date | None
    uf: str
    cpf: str | None = None


class Cruzamento:
    """Carrega as candidaturas das eleições da legislatura; `SemCache` se faltar algum arquivo."""

    def __init__(self, fetcher: Fetcher, leg: Legislatura):
        self._chave = os.environ.get("CPF_HASH_KEY") or secrets.token_hex(32)
        anos = sorted({a for casa in CARGOS for a in eleicoes(casa, leg)})
        cargos = [c for cs in CARGOS.values() for c in cs]
        cands, compl, bens = [], [], []
        for ano in anos:
            cand = arquivos.baixar(fetcher, "consulta_cand", ano)
            cands.append(
                arquivos.ler(cand)
                .filter(pl.col("DS_CARGO").is_in(cargos))
                .select(
                    pl.col("ANO_ELEICAO").cast(pl.Int32).alias("eleicao"),
                    pl.col("SQ_CANDIDATO").alias("sq"),
                    pl.col("DS_ELEICAO").alias("descricao_eleicao"),
                    pl.col("DS_CARGO").alias("cargo"),
                    pl.col("SG_UF").alias("uf"),
                    pl.col("NR_CANDIDATO").alias("numero"),
                    pl.col("NM_CANDIDATO").alias("nome"),
                    pl.col("NM_URNA_CANDIDATO").alias("nome_urna"),
                    pl.col("SG_PARTIDO").alias("partido"),
                    pl.col("DS_SIT_TOT_TURNO").alias("resultado"),
                    pl.col("DT_NASCIMENTO")
                    .str.to_date("%d/%m/%Y", strict=False)
                    .alias("nascimento"),
                    pl.col("NR_CPF_CANDIDATO").alias("cpf"),
                    pl.lit(cand.url).alias("source_url"),
                    pl.lit(cand.fetched_at).alias("fetched_at"),
                )
                .collect()
            )
            c = arquivos.baixar(fetcher, "consulta_cand_complementar", ano)
            compl.append(
                arquivos.ler(c)
                .select(
                    pl.col("SQ_CANDIDATO").alias("sq"),
                    pl.col("DS_DETALHE_SITUACAO_CAND").alias("situacao"),
                    pl.col("ST_DECLARAR_BENS")
                    .replace_strict({"S": True, "N": False}, default=None, return_dtype=pl.Boolean)
                    .alias("declarou_bens"),
                )
                .collect()
            )
            b = arquivos.baixar(fetcher, "bem_candidato", ano)
            bens.append(
                arquivos.ler(b)
                .select(
                    pl.col("SQ_CANDIDATO").alias("sq"),
                    pl.col("DS_TIPO_BEM_CANDIDATO").fill_null("Não informado").alias("tipo"),
                    pl.col("VR_BEM_CANDIDATO")
                    .str.replace(",", ".", literal=True)
                    .cast(pl.Float64, strict=False)
                    .fill_null(0)
                    .alias("valor"),
                    pl.lit(b.url).alias("source_url"),
                    pl.lit(b.fetched_at).alias("fetched_at"),
                )
                .collect()
            )

        # O CPF vira hash na leitura e a coluna em claro sai da tabela antes de qualquer uso.
        self.candidatos = (
            pl.concat(cands)
            .unique("sq")
            .join(pl.concat(compl).unique("sq"), on="sq", how="left")
            .with_columns(
                pl.col("cpf")
                .map_elements(lambda c: cpf_hash(c, self._chave), return_dtype=pl.String)
                .alias("cpf_hash"),
                pl.col("nome").map_elements(normalizar, return_dtype=pl.String).alias("nome_norm"),
            )
            .drop("cpf")
        )
        self._bens = {
            sq: _bens(grupo)
            for (sq,), grupo in pl.concat(bens)
            .join(self.candidatos.select("sq"), on="sq", how="semi")
            .partition_by("sq", as_dict=True)
            .items()
        }
        self.leg = leg

    def candidaturas(self, casa: str, pessoa: Pessoa) -> list[Candidatura]:
        """Candidaturas da pessoa nas eleições da legislatura, para os cargos da casa."""
        pool = self.candidatos.filter(
            pl.col("eleicao").is_in(eleicoes(casa, self.leg)), pl.col("cargo").is_in(CARGOS[casa])
        )
        metodo = "cpf"
        h = cpf_hash(pessoa.cpf, self._chave)
        achados = pool.filter(pl.col("cpf_hash") == h) if h else pool.clear()
        if achados.is_empty() and pessoa.nascimento:
            mesmos = pool.filter(
                pl.col("nascimento") == pessoa.nascimento, pl.col("uf") == pessoa.uf
            ).filter(
                pl.col("nome").map_elements(
                    lambda n: nome_compativel(n, pessoa.nome_civil), return_dtype=pl.Boolean
                )
            )
            # Duas pessoas diferentes possíveis: melhor sem cruzamento do que errado.
            if mesmos["nome_norm"].n_unique() == 1:
                achados, metodo = mesmos, "nome_nascimento"
        return [
            Candidatura(
                **{k: r[k] for k in _CAMPOS},
                cruzamento=metodo,
                bens=self._bens.get(r["sq"]),
            )
            for r in achados.sort("eleicao", "sq").iter_rows(named=True)
        ]


_CAMPOS = (
    "eleicao",
    "descricao_eleicao",
    "cargo",
    "uf",
    "numero",
    "nome_urna",
    "partido",
    "situacao",
    "resultado",
    "declarou_bens",
    "source_url",
    "fetched_at",
)


def _bens(grupo: pl.DataFrame) -> BensDeclarados:
    por_tipo = grupo.group_by("tipo").agg(pl.col("valor").sum()).sort("valor", descending=True)
    return BensDeclarados(
        total=round(grupo["valor"].sum(), 2),
        quantidade=grupo.height,
        por_tipo={t: round(v, 2) for t, v in por_tipo.iter_rows()},
        source_url=grupo["source_url"][0],
        fetched_at=grupo["fetched_at"][0],
    )
