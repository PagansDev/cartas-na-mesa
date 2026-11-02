"""Formato publicado em `data/cards/{legislatura}/`. Nada aqui é dado pessoal sensível.

Toda informação exibível carrega `source_url` + `fetched_at` (princípio 1). As notas por área
chegam na Etapa 5; até lá, `areas` fica vazio e a carta traz só fatos coletados.

Arquivos por legislatura:
- `index.json`: lista leve para a home (busca e filtros).
- `{id}.json`: a carta (resumo), carregada ao abrir o parlamentar.
- `detalhe/{id}.json`: listas longas (proposições, votos, discursos), carregadas sob demanda.
- `votacoes.json`: votações nominais da casa, compartilhadas por todos os detalhes.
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
    situacao: str | None
    condicao_eleitoral: str | None
    periodos_exercicio: list[Periodo]


class ResumoProposicoes(Modelo):
    """Propostas de norma (PEC, PLP, PL, PDL, PRC) e, à parte, o total dos demais tipos."""

    autoria_principal: int
    coautoria: int
    por_tipo_principal: dict[str, int]
    outras_autoria_principal: int
    outras_coautoria: int


class VotacoesAno(Modelo):
    """Votações nominais em plenário no ano, durante os períodos em exercício."""

    ano: int
    nominais_em_exercicio: int
    votou: int


class PresencaAno(Fonte):
    """Sessões do plenário no ano, durante os períodos em exercício.

    `base` diz de onde vem a presença:
    - `lista_presenca` (Câmara): sessões deliberativas com lista de presença publicada; as sem
      lista vão em `sessoes_sem_lista` e ficam fora da conta;
    - `votacoes_nominais` (Senado, que não publica lista por sessão): só as sessões que tiveram
      votação nominal, e presente é quem votou ou registrou presença nelas.
    """

    base: Literal["lista_presenca", "votacoes_nominais"]
    ano: int
    sessoes: int
    sessoes_sem_lista: int
    presentes: int
    dias_com_sessao: int
    dias_presente: int


class GastoAno(Fonte):
    ano: int
    total: float
    mediana_casa: float
    parlamentares_na_mediana: int


class BensDeclarados(Fonte):
    """Bens declarados ao TSE no registro da candidatura: valor declarado, não de mercado."""

    total: float
    quantidade: int
    por_tipo: dict[str, float]


class Candidatura(Fonte):
    """Uma candidatura no TSE. `cruzamento` diz como ela foi ligada ao parlamentar.

    `situacao` é o detalhe do registro (DEFERIDO, INDEFERIDO...). INDEFERIDO cobre de falta de
    documento a inelegibilidade, então não é lido como inelegibilidade (princípio 2).
    """

    eleicao: int
    descricao_eleicao: str
    cargo: str
    uf: str
    numero: str
    nome_urna: str
    partido: str
    situacao: str | None
    resultado: str | None
    cruzamento: Literal["cpf", "nome_nascimento"]
    # Resposta do candidato no registro: False = declarou não ter bens. None = não informado.
    declarou_bens: bool | None
    # None: nenhum bem na base do TSE para esta candidatura (não quer dizer patrimônio zero).
    bens: BensDeclarados | None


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
    votacoes: list[VotacoesAno]
    presenca: list[PresencaAno]
    # None = não coletado (a API falhou), diferente de 0 discursos.
    discursos: int | None
    gastos: list[GastoAno]
    # None: TSE não cruzado neste build. Lista vazia: cruzado, nenhuma candidatura encontrada.
    candidaturas: list[Candidatura] | None = None
    areas: list[dict] = []
    metodologia_versao: str
    atualizado_em: str


class IndiceItem(Modelo):
    id: str
    casa: Literal["camara", "senado"]
    nome: str
    partido: str
    uf: str
    foto_url: str | None
    em_exercicio: bool


class Proposicao(Modelo):
    """Fonte: `Detalhe.proposicao_url` com o `id_oficial`; coleta em `Detalhe.fetched_at`."""

    id_oficial: str
    sigla_tipo: str
    numero: str
    ano: str
    ementa: str
    data_apresentacao: date | None
    autor_principal: bool
    temas: list[str]
    situacao: str | None


class Discurso(Fonte):
    data: date
    tipo: str | None
    fase: str | None
    trecho: str


class OutrasProposicoes(Modelo):
    """Tipos que não são proposta de norma: requerimentos, emendas, pareceres, expediente."""

    sigla_tipo: str
    descricao: str
    autoria_principal: int
    coautoria: int


class Detalhe(Modelo):
    id: str
    fetched_at: str
    proposicao_url: str
    proposicoes: list[Proposicao]
    outras_proposicoes: list[OutrasProposicoes]
    # Os arquivos em lote de onde saem as contagens de `outras_proposicoes`.
    outras_proposicoes_fontes: list[str]
    # [id_votacao, voto]: a descrição e a fonte de cada votação ficam em `votacoes.json`.
    votos: list[tuple[str, str]]
    discursos: list[Discurso] | None


class Votacao(Modelo):
    data: date
    descricao: str
    # Quando a fonte não segue o modelo de `Votacoes.source_url` (Senado: URL por sessão).
    source_url: str | None = None


class Votacoes(Fonte):
    """`source_url` é o modelo da URL oficial de cada votação (troque `{id}` pelo ID), a menos
    que o item traga a sua própria."""

    itens: dict[str, Votacao]
