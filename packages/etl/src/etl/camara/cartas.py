"""Construção da carta de um deputado a partir de `data/raw/` (sem rede).

Etapa 1: só fatos coletados, cada um com fonte. As notas por área (Etapa 5) dependem da casa
inteira, porque são percentis dentro da mesma casa e legislatura.
"""

import json
from datetime import date, datetime
from pathlib import Path

import polars as pl

from etl.camara import api, arquivos
from etl.config import CARDS_DIR, LEGISLATURAS, Legislatura
from etl.http import Fetcher
from etl.models import (
    Card,
    Discurso,
    GastoAno,
    Mandato,
    Periodo,
    PresencaAno,
    Proposicao,
    ResumoProposicoes,
    ResumoVotacoes,
    Voto,
)

METODOLOGIA_VERSAO = "0.1-etapa1"
URL_VOTACAO = f"{api.BASE}/votacoes/{{id}}"


def _data(s: str | None) -> date | None:
    return date.fromisoformat(s[:10]) if s else None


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
            periodos.append(Periodo(inicio=inicio, fim=dia))
            inicio = None
    if inicio is not None and inicio <= fim_leg:
        periodos.append(Periodo(inicio=inicio, fim=fim_leg))
    return periodos


def _num(col: str) -> pl.Expr:
    return pl.col(col).cast(pl.Float64, strict=False).fill_null(0)


def _no_exercicio(col: str, periodos: list[Periodo]) -> pl.Expr:
    dia = pl.col(col).str.slice(0, 10).str.to_date()
    expr = pl.lit(False)
    for p in periodos:
        expr = expr | dia.is_between(p.inicio, p.fim)
    return expr


class Lote:
    """Arquivos em lote de vários anos, lidos sob demanda e com URL/`fetched_at` por ano."""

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


def proposicoes(lote: Lote, dep: str, leg: Legislatura) -> ResumoProposicoes:
    autoria = (
        lote.ler("proposicoesAutores")
        .filter(pl.col("idDeputadoAutor") == dep)
        .select(
            "idProposicao",
            # Autor principal é quem assina primeiro; `proponente` vale 1 também para coautores.
            (pl.col("ordemAssinatura") == "1").alias("principal"),
        )
        .unique("idProposicao")
    )
    temas = (
        lote.ler("proposicoesTemas")
        .with_columns(pl.col("uriProposicao").str.extract(r"/(\d+)$").alias("idProposicao"))
        .group_by("idProposicao")
        .agg(pl.col("tema").unique().sort())
    )
    df = (
        lote.ler("proposicoes")
        .rename({"id": "idProposicao"})
        .join(autoria, on="idProposicao")
        .join(temas, on="idProposicao", how="left")
        .filter(
            pl.col("dataApresentacao")
            .str.slice(0, 10)
            .str.to_date()
            .is_between(leg.inicio, leg.fim)
        )
        .unique("idProposicao")
        .sort("dataApresentacao", "idProposicao", descending=True)
        .collect()
    )
    itens = [
        Proposicao(
            id_oficial=r["idProposicao"],
            sigla_tipo=r["siglaTipo"],
            numero=r["numero"],
            ano=r["ano"],
            ementa=(r["ementa"] or "").strip(),
            data_apresentacao=_data(r["dataApresentacao"]),
            autor_principal=r["principal"],
            temas=r["tema"] or [],
            situacao=r["ultimoStatus_descricaoSituacao"],
            source_url=r["uri"],
            fetched_at=r["_fetched_at"],
        )
        for r in df.iter_rows(named=True)
    ]
    principais = [p for p in itens if p.autor_principal]
    por_tipo: dict[str, int] = {}
    for p in principais:
        por_tipo[p.sigla_tipo] = por_tipo.get(p.sigla_tipo, 0) + 1
    return ResumoProposicoes(
        autoria_principal=len(principais),
        coautoria=len(itens) - len(principais),
        por_tipo_principal=dict(sorted(por_tipo.items(), key=lambda kv: -kv[1])),
        itens=itens,
    )


def votacoes(lote: Lote, dep: str, periodos: list[Periodo]) -> ResumoVotacoes:
    votos = lote.ler("votacoesVotos")
    # Nominal = tem voto individual registrado. Simbólicas não entram em participação.
    nominais = (
        lote.ler("votacoes")
        .filter(pl.col("siglaOrgao") == "PLEN", _no_exercicio("data", periodos))
        .join(votos.select("idVotacao").unique(), left_on="id", right_on="idVotacao")
        .select("id", "data", "descricao", "_fetched_at")
    )
    do_dep = votos.filter(pl.col("deputado_id") == dep).select("idVotacao", "voto")
    df = (
        nominais.join(do_dep, left_on="id", right_on="idVotacao", how="left")
        .unique("id")
        .sort("data", "id", descending=True)
        .collect()
    )
    itens = [
        Voto(
            id_votacao=r["id"],
            data=_data(r["data"]),
            descricao=(r["descricao"] or "").strip(),
            # Câmara lista só quem votou: quem estava em exercício e não aparece, não votou.
            voto=r["voto"] or "Não votou",
            source_url=URL_VOTACAO.format(id=r["id"]),
            fetched_at=r["_fetched_at"],
        )
        for r in df.iter_rows(named=True)
    ]
    votou = sum(1 for v in itens if v.voto != "Não votou")
    return ResumoVotacoes(
        nominais_em_exercicio=len(itens), votou=votou, nao_votou=len(itens) - votou, itens=itens
    )


def presenca(lote: Lote, dep: str, periodos: list[Periodo]) -> list[PresencaAno]:
    """Presença nas sessões deliberativas do plenário, por ano.

    Algumas sessões não têm lista de presença publicada (nem no lote nem na API). Elas ficam
    fora da conta em vez de virar falta: ausência de dado não é ausência do deputado.
    """
    resultado = []
    pares = zip(lote.arquivos("eventos"), lote.arquivos("eventosPresencaDeputados"), strict=True)
    for ev, pres in pares:
        presencas = arquivos.ler(pres).select(pl.col("idEvento").alias("id"), "idDeputado")
        com_registro = presencas.select("id").unique().collect()
        sessoes = (
            arquivos.ler(ev)
            .filter(
                pl.col("descricaoTipo") == "Sessão Deliberativa",
                pl.col("localCamara.nome") == "Plenário da Câmara dos Deputados",
                pl.col("situacao").str.starts_with("Encerrada"),
                _no_exercicio("dataHoraInicio", periodos),
            )
            .select("id", pl.col("dataHoraInicio").str.slice(0, 10).alias("dia"))
            .collect()
        )
        if sessoes.height == 0:
            continue
        com_lista = sessoes.join(com_registro, on="id", how="semi")
        do_dep = presencas.filter(pl.col("idDeputado") == dep).select("id").collect()
        presente = com_lista.join(do_dep, on="id", how="semi")
        resultado.append(
            PresencaAno(
                ano=int(sessoes["dia"][0][:4]),
                sessoes=com_lista.height,
                sessoes_sem_lista=sessoes.height - com_lista.height,
                presentes=presente.height,
                dias_com_sessao=com_lista["dia"].n_unique(),
                dias_presente=presente["dia"].n_unique(),
                source_url=pres.url,
                fetched_at=pres.fetched_at,
            )
        )
    return resultado


def gastos(fetcher: Fetcher, dep: str, leg: Legislatura) -> list[GastoAno]:
    """Cota parlamentar por ano de competência, com a regra da página oficial do deputado.

    A página soma `vlrDocumento - vlrGlosa` por `numAno`/`numMes`. O `vlrLiquido` não serve: as
    linhas de "complementação do auxílio-moradia" vêm com valor líquido negativo.
    """
    valor = _num("vlrDocumento") - _num("vlrGlosa")
    resultado = []
    for ano in leg.anos():
        cota = arquivos.baixar_cota(fetcher, ano)
        por_dep = (
            arquivos.ler(cota)
            .filter(
                pl.col("ideCadastro").is_not_null(),  # sem ID = liderança, não deputado
                pl.col("codLegislatura") == str(leg.numero),
                pl.col("numAno") == str(ano),
            )
            .group_by("ideCadastro")
            .agg(valor.sum().alias("total"))
            .collect()
        )
        meu = por_dep.filter(pl.col("ideCadastro") == dep)
        if meu.height == 0:
            continue
        resultado.append(
            GastoAno(
                ano=ano,
                total=round(meu["total"][0], 2),
                mediana_casa=round(por_dep["total"].median(), 2),
                deputados_na_mediana=por_dep.height,
                source_url=cota.url,
                fetched_at=cota.fetched_at,
            )
        )
    return resultado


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
    return sorted(itens, key=lambda d: d.data, reverse=True)


def construir(fetcher: Fetcher, deputado_id: int, legislatura: int) -> Card:
    leg = LEGISLATURAS[legislatura]
    dep = str(deputado_id)
    perfil = api.get(fetcher, f"/deputados/{dep}")
    status = perfil.body["dados"]["ultimoStatus"]
    historico = api.get(fetcher, f"/deputados/{dep}/historico").body["dados"]

    lote = Lote(fetcher, leg.anos())
    # Os dados vão até a última coleta, não até hoje; o build não depende do relógio.
    coletado_em = max(a.fetched_at for a in lote.arquivos("votacoes"))
    ate = datetime.fromisoformat(coletado_em).date()
    periodos = periodos_exercicio(historico, leg, ate)

    return Card(
        id=f"camara-{dep}",
        casa="camara",
        id_oficial=dep,
        nome=status["nomeEleitoral"] or status["nome"],
        partido=status["siglaPartido"],
        uf=status["siglaUf"],
        foto_url=status.get("urlFoto"),
        perfil={"source_url": perfil.url, "fetched_at": perfil.fetched_at},
        mandato=Mandato(
            legislatura=legislatura,
            inicio=leg.inicio,
            fim=leg.fim,
            situacao_atual=status.get("situacao"),
            condicao_eleitoral=status.get("condicaoEleitoral"),
            periodos_exercicio=periodos,
        ),
        proposicoes=proposicoes(lote, dep, leg),
        votacoes=votacoes(lote, dep, periodos),
        presenca=presenca(lote, dep, periodos),
        discursos=discursos(fetcher, dep, leg),
        gastos=gastos(fetcher, dep, leg),
        metodologia_versao=METODOLOGIA_VERSAO,
        atualizado_em=coletado_em,
    )


def gravar(fetcher: Fetcher, deputado_id: int, legislatura: int) -> Path:
    card = construir(fetcher, deputado_id, legislatura)
    path = CARDS_DIR / str(legislatura) / f"{card.id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    data = card.model_dump(mode="json")
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return path
