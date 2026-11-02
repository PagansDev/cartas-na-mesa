"""Formato publicado em `data/cards/{legislatura}/`. Nada aqui é dado pessoal sensível.

Toda informação exibível carrega `source_url` + `fetched_at` (princípio 1). Na Etapa 1 a carta
traz só fatos coletados; as notas por área chegam na Etapa 5 e, até lá, `areas` fica vazio.
"""

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict


class Modelo(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Fonte(Modelo):
    source_url: str
    fetched_at: str


class Periodo(Modelo):
    inicio: date
    fim: date


class Mandato(Modelo):
    legislatura: int
    inicio: date
    fim: date
    situacao_atual: str | None
    condicao_eleitoral: str | None
    periodos_exercicio: list[Periodo]


class Proposicao(Fonte):
    id_oficial: str
    sigla_tipo: str
    numero: str
    ano: str
    ementa: str
    data_apresentacao: date | None
    autor_principal: bool
    temas: list[str]
    situacao: str | None


class ResumoProposicoes(Modelo):
    autoria_principal: int
    coautoria: int
    por_tipo_principal: dict[str, int]
    itens: list[Proposicao]


class Voto(Fonte):
    id_votacao: str
    data: date
    descricao: str
    voto: str


class ResumoVotacoes(Modelo):
    """Votações nominais em plenário durante os períodos em exercício."""

    nominais_em_exercicio: int
    votou: int
    nao_votou: int
    itens: list[Voto]


class PresencaAno(Fonte):
    """Sessões deliberativas do plenário no ano, durante os períodos em exercício.

    `sessoes` conta só as que têm lista de presença publicada; as outras vão em `sessoes_sem_lista`.
    """

    ano: int
    sessoes: int
    sessoes_sem_lista: int
    presentes: int
    dias_com_sessao: int
    dias_presente: int


class Discurso(Fonte):
    data: date
    tipo: str | None
    fase: str | None
    trecho: str


class GastoAno(Fonte):
    ano: int
    total: float
    mediana_casa: float
    deputados_na_mediana: int


class Card(Modelo):
    id: str
    casa: Literal["camara", "senado"]
    id_oficial: str
    nome: str
    partido: str
    uf: str
    foto_url: str | None
    perfil: Fonte
    mandato: Mandato
    proposicoes: ResumoProposicoes
    votacoes: ResumoVotacoes
    presenca: list[PresencaAno]
    discursos: list[Discurso]
    gastos: list[GastoAno]
    areas: list[dict] = []
    metodologia_versao: str
    atualizado_em: str
