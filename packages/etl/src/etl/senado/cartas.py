"""Cartas do Senado a partir de `data/raw/` (sem rede), para todos os senadores da legislatura.

Diferenças em relação à Câmara (ver SOURCES.md):
- cada votação lista os 81 em exercício, com o motivo da ausência: não é preciso derivar falta;
- não há lista de presença por sessão: a presença é a das sessões com votação nominal;
- proposições vêm por senador autor; o autor principal é o primeiro nome do campo `autoria`.
"""

import re
import unicodedata
from collections import defaultdict
from datetime import date
from pathlib import Path

import polars as pl

from etl.config import LEGISLATURAS, Legislatura
from etl.http import Fetcher, SemCache
from etl.models import (
    Candidatura,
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
from etl.senado import api
from etl.senado.coleta import params_discursos, params_processos, senadores
from etl.tse.cruzamento import Cruzamento, Pessoa

METODOLOGIA_VERSAO = "0.4-etapa4"
# Propostas de norma no Senado: a resolução é PRS (na Câmara, PRC).
TIPOS_NORMA = {"PEC", "PLP", "PL", "PDL", "PRS"}
URL_PROCESSO = f"{api.BASE}/processo/{{id}}"

# Votou de fato. "Votou" aparece em votação secreta; o presidente da sessão não vota (art. 51
# do RISF), mas está conduzindo a votação e conta como participação.
VOTOU = {"Sim", "Não", "Abstenção", "Votou", "Presidente (art. 51 RISF)"}
# Presente na sessão, mesmo sem registrar voto.
PRESENTE = VOTOU | {"P-NRV"}


def _sem_acento(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c))


def periodos_exercicio(mandatos: list[dict], leg: Legislatura, ate: date) -> list[Periodo]:
    """Exercícios (titular ou suplente em exercício) que caem dentro da legislatura."""
    fim_leg = min(leg.fim, ate)
    periodos = []
    for m in mandatos:
        legs = {
            m.get("PrimeiraLegislaturaDoMandato", {}).get("NumeroLegislatura"),
            m.get("SegundaLegislaturaDoMandato", {}).get("NumeroLegislatura"),
        }
        if str(leg.numero) not in legs:
            continue
        for e in api.lista((m.get("Exercicios") or {}).get("Exercicio")):
            inicio = max(date.fromisoformat(e["DataInicio"]), leg.inicio)
            fim = min(date.fromisoformat(e["DataFim"]) if e.get("DataFim") else fim_leg, fim_leg)
            if inicio < fim:
                periodos.append(Periodo(inicio=inicio, fim=fim))
    # Dois mandatos podem cobrir a mesma legislatura (eleito em 2018 e reeleito em 2022).
    periodos.sort(key=lambda p: p.inicio)
    unidos: list[Periodo] = []
    for p in periodos:
        if unidos and p.inicio <= unidos[-1].fim:
            ultimo = unidos.pop()
            p = Periodo(inicio=ultimo.inicio, fim=max(ultimo.fim, p.fim))
        unidos.append(p)
    return unidos


def uf_do_mandato(mandatos: list[dict], leg: Legislatura) -> str | None:
    """UF do mandato que cobre a legislatura. O cadastro só traz a UF de quem está no cargo."""
    for m in mandatos:
        legs = {
            m.get("PrimeiraLegislaturaDoMandato", {}).get("NumeroLegislatura"),
            m.get("SegundaLegislaturaDoMandato", {}).get("NumeroLegislatura"),
        }
        if str(leg.numero) in legs and m.get("UfParlamentar"):
            return m["UfParlamentar"]
    return None


def votacoes(fetcher: Fetcher, leg: Legislatura) -> tuple[Votacoes, pl.DataFrame, dict[int, Fonte]]:
    """Votações nominais do plenário, uma linha por (senador, votação) e a fonte de cada ano."""
    itens: dict[str, Votacao] = {}
    linhas = []
    fontes: dict[int, Fonte] = {}
    for inicio, fim in api.janelas(leg):
        pagina = api.get(fetcher, "/votacao", {"dataInicio": inicio, "dataFim": fim})
        fontes[inicio.year] = Fonte(source_url=pagina.url, fetched_at=pagina.fetched_at)
        for v in pagina.body:
            vid = str(v["codigoSessaoVotacao"])
            itens[vid] = Votacao(
                data=date.fromisoformat(v["dataSessao"]),
                descricao=" · ".join(
                    x for x in (v.get("identificacao"), v.get("descricaoVotacao")) if x
                ),
                source_url=f"{api.BASE}/votacao?codigoSessao={v['codigoSessao']}",
            )
            for voto in v["votos"]:
                linhas.append(
                    {
                        "sen": str(voto["codigoParlamentar"]),
                        "id": vid,
                        "sessao": str(v["codigoSessao"]),
                        "data": date.fromisoformat(v["dataSessao"]),
                        "voto": voto["siglaVotoParlamentar"],
                        "partido": voto["siglaPartidoParlamentar"],
                    }
                )
    tabela = Votacoes(
        source_url=f"{api.BASE}/votacao?codigoSessao={{codigo_sessao}}",
        fetched_at=max(f.fetched_at for f in fontes.values()),
        itens=dict(sorted(itens.items(), key=lambda kv: (kv[1].data, kv[0]))),
    )
    schema = {
        "sen": pl.String,
        "id": pl.String,
        "sessao": pl.String,
        "data": pl.Date,
        "voto": pl.String,
        "partido": pl.String,
    }
    return tabela, pl.DataFrame(linhas, schema=schema), fontes


def _https(url: str | None) -> str | None:
    """A API ainda manda as fotos em http; o mesmo endereço em https redireciona para a foto."""
    return url.replace("http://", "https://", 1) if url and url.startswith("http://") else url


def presenca(votos: pl.DataFrame, fontes: dict[int, Fonte]) -> dict[str, list[PresencaAno]]:
    """Presença nas sessões que tiveram votação nominal (o Senado não publica lista por sessão).

    Em exercício na sessão = aparece em alguma votação dela; presente = algum código de presença.
    A fonte de cada ano é a consulta de votações daquele ano.
    """
    por_sessao = votos.group_by("sen", "sessao").agg(
        pl.col("data").first(), pl.col("voto").is_in(list(PRESENTE)).any().alias("presente")
    )
    agg = (
        por_sessao.group_by("sen", pl.col("data").dt.year().alias("ano"))
        .agg(
            pl.len().alias("sessoes"),
            pl.col("presente").sum().alias("presentes"),
            pl.col("data").n_unique().alias("dias_com_sessao"),
            pl.col("data").filter("presente").n_unique().alias("dias_presente"),
        )
        .sort("sen", "ano")
    )
    por_sen: dict[str, list[PresencaAno]] = defaultdict(list)
    for r in agg.iter_rows(named=True):
        por_sen[r.pop("sen")].append(
            PresencaAno(
                **r,
                sessoes_sem_lista=0,
                base="votacoes_nominais",
                **fontes[r["ano"]].model_dump(),
            )
        )
    return por_sen


def proposicoes(
    fetcher: Fetcher, codigo: str, nome: str, leg: Legislatura
) -> tuple[list[Proposicao], list[OutrasProposicoes], str]:
    normas: list[Proposicao] = []
    outras: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    descricao: dict[str, str] = {}
    fetched = []
    alvo = _sem_acento(nome).lower()
    vistos = set()
    for inicio, fim in api.janelas(leg):
        pagina = api.get(fetcher, "/processo", params_processos(codigo, inicio, fim))
        fetched.append(pagina.fetched_at)
        for p in pagina.body:
            if p["id"] in vistos:
                continue
            vistos.add(p["id"])
            sigla, _, numero_ano = p["identificacao"].partition(" ")
            numero, _, ano = numero_ano.partition("/")
            # `autoria` é texto livre: "Senador Fulano (PT/RS), Senadora Beltrana (...)".
            primeiro = re.sub(r"^Senadora? ", "", (p.get("autoria") or "").split(",")[0])
            principal = _sem_acento(primeiro.split(" (")[0]).strip().lower() == alvo
            if sigla in TIPOS_NORMA:
                normas.append(
                    Proposicao(
                        id_oficial=str(p["id"]),
                        sigla_tipo=sigla,
                        numero=numero,
                        ano=ano,
                        ementa=(p.get("ementa") or "").strip(),
                        data_apresentacao=date.fromisoformat(p["dataApresentacao"]),
                        autor_principal=principal,
                        temas=[],  # o tema está só em /processo/{id}; entra na Etapa 5
                        situacao=p.get("siglaTipoDeliberacao")
                        or ("Tramitando" if p.get("tramitando") == "Sim" else None),
                    )
                )
            else:
                outras[sigla][0 if principal else 1] += 1
                descricao[sigla] = p.get("tipoDocumento") or sigla
    normas.sort(key=lambda p: (p.data_apresentacao, p.id_oficial), reverse=True)
    lista_outras = sorted(
        (
            OutrasProposicoes(
                sigla_tipo=s, descricao=descricao[s], autoria_principal=a, coautoria=c
            )
            for s, (a, c) in outras.items()
        ),
        key=lambda o: (-o.autoria_principal, o.sigla_tipo),
    )
    return normas, lista_outras, max(fetched)


def discursos(fetcher: Fetcher, codigo: str, leg: Legislatura) -> list[Discurso]:
    itens = []
    for inicio, fim in api.janelas(leg):
        pagina = api.get(fetcher, f"/senador/{codigo}/discursos", params_discursos(inicio, fim))
        parlamentar = pagina.body["DiscursosParlamentar"].get("Parlamentar") or {}
        for d in api.lista((parlamentar.get("Pronunciamentos") or {}).get("Pronunciamento")):
            texto = " ".join((d.get("TextoResumo") or "").split())
            itens.append(
                Discurso(
                    data=date.fromisoformat(d["DataPronunciamento"]),
                    tipo=(d.get("TipoUsoPalavra") or {}).get("Descricao"),
                    fase=None,
                    trecho=texto[:280] + ("…" if len(texto) > 280 else ""),
                    source_url=d.get("UrlTexto") or pagina.url,
                    fetched_at=pagina.fetched_at,
                )
            )
    return sorted(itens, key=lambda d: (d.data, d.trecho), reverse=True)


def gastos(fetcher: Fetcher, leg: Legislatura) -> dict[str, list[GastoAno]]:
    """CEAPS por ano: soma de `valorReembolsado`. Não há link por despesa, só o do conjunto."""
    por_sen: dict[str, list[GastoAno]] = defaultdict(list)
    for ano in leg.anos():
        pagina = fetcher.get_json(api.CEAPS.format(ano=ano))
        totais: dict[str, float] = defaultdict(float)
        for d in pagina.body:
            totais[str(d["codSenador"])] += d.get("valorReembolsado") or 0
        if not totais:
            continue
        mediana = round(float(pl.Series(list(totais.values())).median()), 2)
        for sen, total in sorted(totais.items()):
            por_sen[sen].append(
                GastoAno(
                    ano=ano,
                    total=round(total, 2),
                    mediana_casa=mediana,
                    parlamentares_na_mediana=len(totais),
                    source_url=pagina.url,
                    fetched_at=pagina.fetched_at,
                )
            )
    return por_sen


def gravar(
    fetcher: Fetcher, legislatura: int, destino: Path, log=print, tse: Cruzamento | None = None
) -> tuple[list[IndiceItem], int]:
    """Grava as cartas e devolve o índice e quantos senadores ficaram pendentes (sem cache).

    Com `tse`, cada carta ganha as candidaturas, cruzadas por nascimento, UF e nome civil.
    """
    leg = LEGISLATURAS[legislatura]
    tabela, votos, fontes = votacoes(fetcher, leg)
    coletado_em = tabela.fetched_at
    ate = date.fromisoformat(coletado_em[:10])
    pres = presenca(votos, fontes)
    cota = gastos(fetcher, leg)
    votos_por_sen = votos.partition_by("sen", as_dict=True, include_key=False)

    indice: list[IndiceItem] = []
    sem_exercicio = pendentes = 0
    sem_candidatura: list[str] = []
    for codigo in senadores(fetcher, leg):
        try:
            item = _carta(
                fetcher,
                codigo,
                leg,
                destino,
                ate,
                coletado_em,
                votos_por_sen.get((codigo,), pl.DataFrame(schema=votos.schema)),
                pres.get(codigo, []),
                cota.get(codigo, []),
                tse,
            )
        except SemCache:
            pendentes += 1
            continue
        if item is None:
            sem_exercicio += 1
            continue
        item, candidaturas = item
        indice.append(item)
        if candidaturas == []:
            sem_candidatura.append(f"{item.nome} ({codigo})")

    gravar_json(destino / "votacoes-senado.json", tabela)
    log(
        f"senado: {len(indice)} cartas; {sem_exercicio} sem exercício na legislatura; "
        f"{pendentes} pendentes de coleta"
    )
    if tse is not None:
        log(
            f"senado × TSE: {len(indice) - len(sem_candidatura)} cruzados; "
            f"{len(sem_candidatura)} sem candidatura encontrada"
            f"{': ' + ', '.join(sem_candidatura) if sem_candidatura else ''}"
        )
    return indice, pendentes


def _carta(
    fetcher: Fetcher,
    codigo: str,
    leg: Legislatura,
    destino: Path,
    ate: date,
    coletado_em: str,
    meus: pl.DataFrame,
    presenca_sen: list[PresencaAno],
    gastos_sen: list[GastoAno],
    tse: Cruzamento | None,
) -> tuple[IndiceItem, list[Candidatura] | None] | None:
    """Grava carta e detalhe de um senador e devolve o item do índice e as candidaturas.

    `None` se ele não teve exercício na legislatura.
    """
    cadastro = api.get(fetcher, f"/senador/{codigo}")
    ident = cadastro.body["DetalheParlamentar"]["Parlamentar"]["IdentificacaoParlamentar"]
    mandatos = api.lista(
        api.get(fetcher, f"/senador/{codigo}/mandatos").body["MandatoParlamentar"]["Parlamentar"][
            "Mandatos"
        ]["Mandato"]
    )
    periodos = periodos_exercicio(mandatos, leg, ate)
    if not periodos:
        return None
    uf = ident.get("UfParlamentar") or uf_do_mandato(mandatos, leg) or ""

    meus = meus.sort("data", "id", descending=True)
    por_ano = (
        meus.group_by(pl.col("data").dt.year().alias("ano"))
        .agg(
            pl.len().alias("nominais_em_exercicio"),
            pl.col("voto").is_in(list(VOTOU)).sum().alias("votou"),
        )
        .sort("ano")
    )
    normas, outras, props_em = proposicoes(fetcher, codigo, ident["NomeParlamentar"], leg)
    falas = discursos(fetcher, codigo, leg)
    em_exercicio = periodos[-1].fim >= ate
    card_id = f"senado-{codigo}"
    principais = [p for p in normas if p.autor_principal]
    por_tipo: dict[str, int] = defaultdict(int)
    for p in principais:
        por_tipo[p.sigla_tipo] += 1

    candidaturas = None
    if tse is not None:
        basicos = cadastro.body["DetalheParlamentar"]["Parlamentar"].get(
            "DadosBasicosParlamentar", {}
        )
        nascimento = basicos.get("DataNascimento")
        pessoa = Pessoa(
            nome_civil=ident.get("NomeCompletoParlamentar") or ident["NomeParlamentar"],
            nascimento=date.fromisoformat(nascimento) if nascimento else None,
            uf=uf,
        )
        candidaturas = tse.candidaturas("senado", pessoa)

    card = Card(
        id=card_id,
        casa="senado",
        id_oficial=codigo,
        nome=ident["NomeParlamentar"],
        partido=ident.get("SiglaPartidoParlamentar") or "Sem partido",
        uf=uf,
        foto_url=_https(ident.get("UrlFotoParlamentar")),
        perfil=Fonte(source_url=cadastro.url, fetched_at=cadastro.fetched_at),
        mandato=Mandato(
            legislatura=leg.numero,
            inicio=leg.inicio,
            fim=leg.fim,
            situacao="Exercício" if em_exercicio else "Fora de exercício",
            condicao_eleitoral=None,
            periodos_exercicio=periodos,
        ),
        proposicoes=ResumoProposicoes(
            autoria_principal=len(principais),
            coautoria=len(normas) - len(principais),
            por_tipo_principal=dict(sorted(por_tipo.items(), key=lambda kv: (-kv[1], kv[0]))),
            outras_autoria_principal=sum(o.autoria_principal for o in outras),
            outras_coautoria=sum(o.coautoria for o in outras),
        ),
        votacoes=[VotacoesAno(**r) for r in por_ano.iter_rows(named=True)],
        presenca=presenca_sen,
        discursos=len(falas),
        gastos=gastos_sen,
        candidaturas=candidaturas,
        metodologia_versao=METODOLOGIA_VERSAO,
        atualizado_em=coletado_em,
    )
    gravar_json(destino / f"{card_id}.json", card)
    gravar_json(
        destino / "detalhe" / f"{card_id}.json",
        Detalhe(
            id=card_id,
            fetched_at=props_em,
            proposicao_url=URL_PROCESSO,
            proposicoes=normas,
            outras_proposicoes=outras,
            outras_proposicoes_fontes=[
                f"{api.BASE}/processo?codigoParlamentarAutor={codigo}"
                f"&dataInicioApresentacao={i}&dataFimApresentacao={f}"
                for i, f in api.janelas(leg)
            ],
            votos=list(meus.select("id", "voto").iter_rows()),
            discursos=falas,
        ),
    )
    item = IndiceItem(
        id=card_id,
        casa="senado",
        nome=card.nome,
        partido=card.partido,
        uf=card.uf,
        foto_url=card.foto_url,
        em_exercicio=em_exercicio,
    )
    return item, candidaturas
