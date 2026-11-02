"""Cartas da Câmara a partir de `data/raw/` (sem rede), para todos os deputados da legislatura.

Os arquivos em lote são lidos uma vez e agregados por deputado. As notas por área (Etapa 5)
dependem da casa inteira, porque são percentis dentro da mesma casa e legislatura.
"""

from collections import defaultdict
from contextlib import suppress
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

import polars as pl

from etl.camara import api, arquivos
from etl.config import LEGISLATURAS, Legislatura
from etl.http import Cached, Fetcher, SemCache
from etl.models import (
    Card,
    Detalhe,
    Discurso,
    Fonte,
    GastoAno,
    IndiceItem,
    Mandato,
    OutrasProposicoes,
    Periodo,
    PresencaAno,
    Proposicao,
    ResumoProposicoes,
    Votacao,
    Votacoes,
    VotacoesAno,
)
from etl.saida import gravar_json
from etl.tse.cruzamento import Cruzamento, Pessoa

METODOLOGIA_VERSAO = "0.4-etapa4"
# Propostas de norma: emenda constitucional, lei complementar, lei, decreto legislativo e
# resolução. É o que entra item a item no detalhe e, na Etapa 5, em "Produção relevante".
TIPOS_NORMA = ["PEC", "PLP", "PL", "PDL", "PRC"]
URL_PROPOSICAO = f"{api.BASE}/proposicoes/{{id}}"
URL_VOTACAO = f"{api.BASE}/votacoes/{{id}}"
NAO_VOTOU = "Não votou"
NAO_DIVULGADO = "Não divulgado"


def _data(s: str | None) -> date | None:
    return date.fromisoformat(s[:10]) if s else None


def _num(col: str) -> pl.Expr:
    return pl.col(col).cast(pl.Float64, strict=False).fill_null(0)


def _dia(col: str) -> pl.Expr:
    return pl.col(col).str.slice(0, 10).str.to_date()


def periodos_exercicio(historico: list[dict], leg: Legislatura, ate: date) -> list[Periodo]:
    """Intervalos em que o deputado esteve em exercício na legislatura.

    Cada registro do histórico muda a situação a partir da sua data. Suplentes e licenças fazem
    o deputado entrar e sair; ausência em votação só conta dentro destes intervalos.
    """
    fim_leg = min(leg.fim, ate)
    eventos = sorted(
        (h for h in historico if h["idLegislatura"] == leg.numero and h.get("situacao")),
        key=lambda h: h["dataHora"],
    )
    periodos: list[Periodo] = []
    inicio: date | None = None
    for h in eventos:
        dia = _data(h["dataHora"])
        assert dia is not None
        if h["situacao"] == "Exercício" and inicio is None:
            inicio = max(dia, leg.inicio)
        elif h["situacao"] != "Exercício" and inicio is not None:
            if dia > inicio:
                periodos.append(Periodo(inicio=inicio, fim=dia))
            inicio = None
    if inicio is not None and inicio <= fim_leg:
        periodos.append(Periodo(inicio=inicio, fim=fim_leg))
    return periodos


@dataclass
class _Fontes:
    arquivos: list[arquivos.Arquivo]

    @property
    def urls(self) -> list[str]:
        return [a.url for a in self.arquivos]

    @property
    def fetched_at(self) -> str:
        return max(a.fetched_at for a in self.arquivos)


class Lote:
    """Arquivos em lote de vários anos, com URL e `fetched_at` por ano."""

    def __init__(self, fetcher: Fetcher, anos: list[int]) -> None:
        self.fetcher = fetcher
        self.anos = anos

    def arquivos(self, conjunto: str) -> list[arquivos.Arquivo]:
        return [arquivos.baixar(self.fetcher, conjunto, ano) for ano in self.anos]

    def ler(self, conjunto: str) -> pl.LazyFrame:
        frames = [
            arquivos.ler(a).with_columns(pl.lit(a.fetched_at).alias("_fetched_at"))
            for a in self.arquivos(conjunto)
        ]
        return pl.concat(frames, how="diagonal_relaxed")


def _em_exercicio(eventos: pl.DataFrame, periodos: pl.DataFrame, col: str) -> pl.DataFrame:
    """Cruza eventos datados com os períodos de exercício: uma linha por (deputado, evento)."""
    return (
        eventos.join(periodos, how="cross")
        .filter(pl.col(col).is_between(pl.col("inicio"), pl.col("fim")))
        .drop("inicio", "fim")
        .unique(["dep", "id"])
    )


@dataclass
class ProposicoesDep:
    normas: list[Proposicao] = field(default_factory=list)
    outras: list[OutrasProposicoes] = field(default_factory=list)


def proposicoes(lote: Lote, leg: Legislatura) -> dict[str, ProposicoesDep]:
    """Proposições apresentadas na legislatura, por deputado autor ou coautor.

    Só as propostas de norma vão item a item para o detalhe. Os demais tipos (requerimentos,
    emendas, pareceres, expediente) viram contagem: um membro da Mesa assina milhares de
    pareceres por legislatura, e isso não é produção legislativa dele.
    """
    autoria = (
        lote.ler("proposicoesAutores")
        .filter(pl.col("idDeputadoAutor").is_not_null())
        .group_by(pl.col("idDeputadoAutor").alias("dep"), "idProposicao")
        # Autor principal é quem assina primeiro; `proponente` vale 1 também para coautores.
        .agg((pl.col("ordemAssinatura") == "1").any().alias("principal"))
    )
    base = (
        lote.ler("proposicoes")
        .rename({"id": "idProposicao"})
        .filter(_dia("dataApresentacao").is_between(leg.inicio, leg.fim))
        .unique("idProposicao")
        .join(autoria, on="idProposicao")
    )
    temas = (
        lote.ler("proposicoesTemas")
        .with_columns(pl.col("uriProposicao").str.extract(r"/(\d+)$").alias("idProposicao"))
        .group_by("idProposicao")
        .agg(pl.col("tema").unique().sort())
    )
    normas = (
        base.filter(pl.col("siglaTipo").is_in(TIPOS_NORMA))
        .join(temas, on="idProposicao", how="left")
        .sort("dataApresentacao", "idProposicao", descending=True)
        .collect()
    )
    outras = (
        base.filter(~pl.col("siglaTipo").is_in(TIPOS_NORMA))
        .group_by("dep", "siglaTipo")
        .agg(
            pl.col("descricaoTipo").mode().first().alias("descricao"),
            pl.col("principal").sum().alias("autoria_principal"),
            (~pl.col("principal")).sum().alias("coautoria"),
        )
        .sort("dep", "autoria_principal", "siglaTipo", descending=[False, True, False])
        .collect()
    )

    por_dep: dict[str, ProposicoesDep] = defaultdict(ProposicoesDep)
    for r in normas.iter_rows(named=True):
        por_dep[r["dep"]].normas.append(
            Proposicao(
                id_oficial=r["idProposicao"],
                sigla_tipo=r["siglaTipo"],
                numero=r["numero"],
                ano=r["ano"],
                ementa=(r["ementa"] or "").strip(),
                data_apresentacao=_data(r["dataApresentacao"]),
                autor_principal=r["principal"],
                temas=r["tema"] or [],
                situacao=r["ultimoStatus_descricaoSituacao"] or None,
            )
        )
    for r in outras.iter_rows(named=True):
        por_dep[r.pop("dep")].outras.append(OutrasProposicoes(sigla_tipo=r.pop("siglaTipo"), **r))
    return por_dep


def resumo_proposicoes(props: ProposicoesDep) -> ResumoProposicoes:
    principais = [p for p in props.normas if p.autor_principal]
    por_tipo: dict[str, int] = {}
    for p in principais:
        por_tipo[p.sigla_tipo] = por_tipo.get(p.sigla_tipo, 0) + 1
    return ResumoProposicoes(
        autoria_principal=len(principais),
        coautoria=len(props.normas) - len(principais),
        por_tipo_principal=dict(sorted(por_tipo.items(), key=lambda kv: (-kv[1], kv[0]))),
        outras_autoria_principal=sum(o.autoria_principal for o in props.outras),
        outras_coautoria=sum(o.coautoria for o in props.outras),
    )


def votacoes(lote: Lote, periodos: pl.DataFrame) -> tuple[Votacoes, dict[str, list], pl.DataFrame]:
    """Votações nominais em plenário e o voto de cada deputado em exercício em cada uma."""
    votos = lote.ler("votacoesVotos").select(
        "idVotacao", pl.col("deputado_id").alias("dep"), "voto"
    )
    # Nominal = tem voto individual registrado. Simbólicas não entram em participação.
    nominais = (
        lote.ler("votacoes")
        .filter(pl.col("siglaOrgao") == "PLEN")
        .join(votos.select("idVotacao").unique(), left_on="id", right_on="idVotacao", how="semi")
        .select("id", _dia("data").alias("data"), "descricao", "_fetched_at")
        .unique("id")
        .collect()
    )
    tabela = Votacoes(
        source_url=URL_VOTACAO,
        fetched_at=max(nominais["_fetched_at"]),
        itens={
            r["id"]: Votacao(data=r["data"], descricao=(r["descricao"] or "").strip())
            for r in nominais.sort("data", "id").iter_rows(named=True)
        },
    )
    df = (
        _em_exercicio(nominais.select("id", "data"), periodos, "data")
        .join(votos.collect(), left_on=["dep", "id"], right_on=["dep", "idVotacao"], how="left")
        .with_columns(
            # Câmara lista só quem votou: quem estava em exercício e não aparece, não votou.
            # Em votação secreta (ex.: indicação ao TCU) o votante aparece com voto vazio.
            pl.when(pl.col("voto").is_null())
            .then(pl.lit(NAO_VOTOU))
            .when(pl.col("voto") == "")
            .then(pl.lit(NAO_DIVULGADO))
            .otherwise("voto")
            .alias("voto")
        )
        .unique(["dep", "id"])
        .sort("dep", "data", "id", descending=[False, True, True])
    )
    por_dep: dict[str, list] = defaultdict(list)
    for dep, vid, voto in df.select("dep", "id", "voto").iter_rows():
        por_dep[dep].append((vid, voto))
    por_ano = df.group_by("dep", pl.col("data").dt.year().alias("ano")).agg(
        pl.len().alias("nominais_em_exercicio"), (pl.col("voto") != NAO_VOTOU).sum().alias("votou")
    )
    return tabela, por_dep, por_ano


def presenca(lote: Lote, periodos: pl.DataFrame) -> dict[str, list[PresencaAno]]:
    """Presença nas sessões deliberativas do plenário, por deputado e ano.

    Algumas sessões não têm lista de presença publicada (nem no lote nem na API). Elas ficam
    fora da conta em vez de virar falta: ausência de dado não é ausência do deputado.
    """
    por_dep: dict[str, list[PresencaAno]] = defaultdict(list)
    pares = zip(lote.arquivos("eventos"), lote.arquivos("eventosPresencaDeputados"), strict=True)
    for ev, pres in pares:
        presencas = (
            arquivos.ler(pres)
            .select(pl.col("idEvento").alias("id"), pl.col("idDeputado").alias("dep"))
            .unique()
            .collect()
        )
        sessoes = (
            arquivos.ler(ev)
            .filter(
                pl.col("descricaoTipo") == "Sessão Deliberativa",
                pl.col("localCamara.nome") == "Plenário da Câmara dos Deputados",
                pl.col("situacao").str.starts_with("Encerrada"),
            )
            .select("id", _dia("dataHoraInicio").alias("dia"))
            .collect()
            .with_columns(pl.col("id").is_in(presencas["id"].unique().implode()).alias("com_lista"))
        )
        if sessoes.height == 0:
            continue
        ano = sessoes["dia"][0].year
        df = (
            _em_exercicio(sessoes, periodos, "dia")
            .join(
                presencas.with_columns(pl.lit(True).alias("presente")), on=["dep", "id"], how="left"
            )
            .with_columns(pl.col("presente").fill_null(False))
        )
        com_lista = df.filter("com_lista")
        agg = (
            df.group_by("dep")
            .agg((~pl.col("com_lista")).sum().alias("sessoes_sem_lista"))
            .join(
                com_lista.group_by("dep").agg(
                    pl.len().alias("sessoes"),
                    pl.col("presente").sum().alias("presentes"),
                    pl.col("dia").n_unique().alias("dias_com_sessao"),
                    pl.col("dia").filter("presente").n_unique().alias("dias_presente"),
                ),
                on="dep",
                how="left",
            )
            .fill_null(0)
        )
        for r in agg.iter_rows(named=True):
            por_dep[r.pop("dep")].append(
                PresencaAno(
                    base="lista_presenca",
                    ano=ano,
                    source_url=pres.url,
                    fetched_at=pres.fetched_at,
                    **r,
                )
            )
    return por_dep


def gastos(fetcher: Fetcher, leg: Legislatura) -> dict[str, list[GastoAno]]:
    """Cota parlamentar por ano de competência, com a regra da página oficial do deputado.

    A página soma `vlrDocumento - vlrGlosa` por `numAno`/`numMes`. O `vlrLiquido` não serve: as
    linhas de "complementação do auxílio-moradia" vêm com valor líquido negativo.
    """
    por_dep: dict[str, list[GastoAno]] = defaultdict(list)
    for ano in leg.anos():
        cota = arquivos.baixar_cota(fetcher, ano)
        totais = (
            arquivos.ler(cota)
            .filter(
                pl.col("ideCadastro").is_not_null(),  # sem ID = liderança, não deputado
                pl.col("codLegislatura") == str(leg.numero),
                pl.col("numAno") == str(ano),
            )
            .group_by("ideCadastro")
            .agg((_num("vlrDocumento") - _num("vlrGlosa")).sum().alias("total"))
            .collect()
        )
        if totais.height == 0:
            continue
        mediana = round(totais["total"].median(), 2)
        for dep, total in totais.iter_rows():
            por_dep[dep].append(
                GastoAno(
                    ano=ano,
                    total=round(total, 2),
                    mediana_casa=mediana,
                    parlamentares_na_mediana=totais.height,
                    source_url=cota.url,
                    fetched_at=cota.fetched_at,
                )
            )
    return por_dep


def discursos(fetcher: Fetcher, dep: str, leg: Legislatura) -> list[Discurso]:
    itens = []
    for d, page in api.paginate(
        fetcher, f"/deputados/{dep}/discursos", {"idLegislatura": leg.numero}
    ):
        texto = " ".join((d.get("transcricao") or "").split())
        itens.append(
            Discurso(
                data=_data(d["dataHoraInicio"]),
                tipo=d.get("tipoDiscurso"),
                fase=(d.get("faseEvento") or {}).get("titulo"),
                trecho=texto[:280] + ("…" if len(texto) > 280 else ""),
                source_url=page.url,
                fetched_at=page.fetched_at,
            )
        )
    return sorted(itens, key=lambda d: (d.data, d.trecho), reverse=True)


def deputados(fetcher: Fetcher, leg: Legislatura) -> list[tuple[dict, Cached]]:
    """Todos os deputados que tomaram posse na legislatura, inclusive suplentes.

    A lista repete o deputado uma vez por partido em que ele passou na legislatura; fica a
    primeira linha, e partido/UF atuais vêm do histórico.
    """
    vistos: dict[int, tuple[dict, Cached]] = {}
    params = {"idLegislatura": leg.numero, "ordem": "ASC", "ordenarPor": "id"}
    for d, pagina in api.paginate(fetcher, "/deputados", params):
        vistos.setdefault(d["id"], (d, pagina))
    return list(vistos.values())


def _ultimo(historico: list[dict], leg: Legislatura, *, com_situacao: bool = False) -> dict:
    """Registro mais recente do histórico na legislatura (troca de partido também é registro)."""
    da_leg = [
        h
        for h in historico
        if h["idLegislatura"] == leg.numero and (h.get("situacao") or not com_situacao)
    ]
    return max(da_leg, key=lambda h: h["dataHora"], default={})


def gravar(
    fetcher: Fetcher, legislatura: int, destino: Path, log=print, tse: Cruzamento | None = None
) -> tuple[list[IndiceItem], int]:
    """Grava as cartas e devolve o índice e quantos deputados têm pendência de coleta.

    Com `tse`, cada carta ganha as candidaturas, cruzadas pelo CPF do cadastro do deputado.
    """
    leg = LEGISLATURAS[legislatura]
    lote = Lote(fetcher, leg.anos())
    # Os dados vão até a última coleta, não até hoje; o build não depende do relógio.
    coletado_em = max(a.fetched_at for a in lote.arquivos("votacoes"))
    ate = datetime.fromisoformat(coletado_em).date()

    lista = deputados(fetcher, leg)
    # Nome, partido e UF atuais saem do histórico, que é também a fonte do perfil na carta.
    historicos = {}
    for d, _ in lista:
        # Sem histórico não há período de exercício: o deputado fica pendente.
        with suppress(SemCache):
            historicos[str(d["id"])] = api.get(fetcher, f"/deputados/{d['id']}/historico")
    sem_historico = len(lista) - len(historicos)
    lista = [(d, p) for d, p in lista if str(d["id"]) in historicos]
    periodos = {dep: periodos_exercicio(h.body["dados"], leg, ate) for dep, h in historicos.items()}
    periodos_df = pl.DataFrame(
        [
            {"dep": dep, "inicio": p.inicio, "fim": p.fim}
            for dep, ps in periodos.items()
            for p in ps
        ],
        schema={"dep": pl.String, "inicio": pl.Date, "fim": pl.Date},
    )

    props = proposicoes(lote, leg)
    fontes_props = _Fontes(lote.arquivos("proposicoes") + lote.arquivos("proposicoesAutores"))
    tabela, votos, votos_ano = votacoes(lote, periodos_df)
    pres = presenca(lote, periodos_df)
    cota = gastos(fetcher, leg)
    votos_ano_por_dep = votos_ano.partition_by("dep", as_dict=True, include_key=False)

    indice: list[IndiceItem] = []
    sem_exercicio = 0
    sem_discursos = 0
    sem_cadastro = 0
    sem_candidatura: list[str] = []
    for d, _ in lista:
        dep = str(d["id"])
        if not periodos[dep]:
            sem_exercicio += 1
            continue
        historico = historicos[dep]
        status = _ultimo(historico.body["dados"], leg, com_situacao=True)
        atual = _ultimo(historico.body["dados"], leg)
        card_id = f"camara-{dep}"
        anos_votos = votos_ano_por_dep.get((dep,))
        try:
            falas = discursos(fetcher, dep, leg)
        except SemCache:  # a coleta falhou para este deputado
            falas = None
            sem_discursos += 1
        uf = atual.get("siglaUf") or d["siglaUf"]
        candidaturas = None
        if tse is not None:
            try:
                cad = api.get(fetcher, f"/deputados/{dep}").body["dados"]
            except SemCache:
                sem_cadastro += 1
            else:
                nascimento = cad.get("dataNascimento")
                pessoa = Pessoa(
                    nome_civil=cad.get("nomeCivil") or d["nome"],
                    nascimento=date.fromisoformat(nascimento) if nascimento else None,
                    uf=uf,
                    cpf=cad.get("cpf"),
                )
                candidaturas = tse.candidaturas("camara", pessoa)
                if not candidaturas:
                    sem_candidatura.append(f"{d['nome']} ({dep})")
        card = Card(
            id=card_id,
            casa="camara",
            id_oficial=dep,
            nome=d["nome"],  # o histórico traz o nome em maiúsculas
            partido=atual.get("siglaPartido") or d["siglaPartido"],
            uf=uf,
            foto_url=d.get("urlFoto"),
            perfil=Fonte(source_url=historico.url, fetched_at=historico.fetched_at),
            mandato=Mandato(
                legislatura=legislatura,
                inicio=leg.inicio,
                fim=leg.fim,
                situacao=status.get("situacao"),
                condicao_eleitoral=status.get("condicaoEleitoral"),
                periodos_exercicio=periodos[dep],
            ),
            proposicoes=resumo_proposicoes(props.get(dep, ProposicoesDep())),
            votacoes=[]
            if anos_votos is None
            else [VotacoesAno(**r) for r in anos_votos.sort("ano").iter_rows(named=True)],
            presenca=sorted(pres.get(dep, []), key=lambda p: p.ano),
            discursos=None if falas is None else len(falas),
            gastos=sorted(cota.get(dep, []), key=lambda g: g.ano),
            candidaturas=candidaturas,
            metodologia_versao=METODOLOGIA_VERSAO,
            atualizado_em=coletado_em,
        )
        gravar_json(destino / f"{card_id}.json", card)
        gravar_json(
            destino / "detalhe" / f"{card_id}.json",
            Detalhe(
                id=card_id,
                fetched_at=fontes_props.fetched_at,
                proposicao_url=URL_PROPOSICAO,
                proposicoes=props.get(dep, ProposicoesDep()).normas,
                outras_proposicoes=props.get(dep, ProposicoesDep()).outras,
                outras_proposicoes_fontes=fontes_props.urls,
                votos=votos.get(dep, []),
                discursos=falas,
            ),
        )
        indice.append(
            IndiceItem(
                id=card_id,
                casa="camara",
                nome=card.nome,
                partido=card.partido,
                uf=card.uf,
                foto_url=card.foto_url,
                em_exercicio=status.get("situacao") == "Exercício",
            )
        )

    gravar_json(destino / "votacoes-camara.json", tabela)
    log(
        f"câmara: {len(indice)} cartas; {sem_exercicio} sem período de exercício; "
        f"{sem_historico} sem histórico e {sem_discursos} sem discursos coletados"
    )
    if tse is not None:
        log(
            f"câmara × TSE: {len(indice) - sem_cadastro - len(sem_candidatura)} cruzados; "
            f"{sem_cadastro} sem cadastro coletado; {len(sem_candidatura)} sem candidatura "
            f"encontrada{': ' + ', '.join(sem_candidatura) if sem_candidatura else ''}"
        )
    return indice, sem_historico + sem_discursos + sem_cadastro
