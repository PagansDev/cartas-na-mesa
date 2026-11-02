import { use, useState } from 'react'
import type { ReactNode } from 'react'
import { Swords } from 'lucide-react'
import { Link, useParams } from 'react-router'
import { AreaIcon } from '../components/AreaIcon.tsx'
import { Carregando } from '../components/Carregando.tsx'
import { SourceLink } from '../components/SourceLink.tsx'
import { TrumpCard } from '../components/TrumpCard.tsx'
import { WeightsPanel } from '../components/WeightsPanel.tsx'
import { AREA_COR, AREA_LABEL, CASA_LABEL, SUBINDICADOR_LABEL } from '../lib/areas.ts'
import { carregarCarta, carregarDetalhe, carregarVotacoes, IS_MOCK } from '../lib/data.ts'
import { fillUrl, formatBRL, formatDate, formatNumber, formatPercent, hostOf } from '../lib/format.ts'
import { notasPendentes } from '../lib/score.ts'
import type { Area, AreaKey, Candidatura, Card } from '../types.ts'
import { NotFound } from './NotFound.tsx'

const REPO_ISSUES = 'https://github.com/PagansDev/cartas-na-mesa/issues/new'

export function CardPage() {
  const { id = '' } = useParams()
  const card = use(carregarCarta(id))
  // Chave inclui o id: ao trocar de parlamentar, nada fica aberto por engano.
  const [open, setOpen] = useState<Record<string, boolean>>({})
  if (!card) return <NotFound />

  const pendente = notasPendentes(card)
  const isOpen = (area: AreaKey) => open[`${card.id}:${area}`] ?? false
  const toggle = (area: AreaKey, value: boolean) =>
    setOpen((o) => ({ ...o, [`${card.id}:${area}`]: value }))
  const reveal = (area: AreaKey) => {
    toggle(area, true)
    requestAnimationFrame(() => {
      const summary = document.querySelector<HTMLElement>(`#area-${area} summary`)
      summary?.scrollIntoView({ behavior: 'smooth', block: 'start' })
      summary?.focus({ preventScroll: true })
    })
  }

  return (
    <div className="grid items-start gap-6 lg:grid-cols-[24rem_1fr]">
      <div className="space-y-4 pt-3 lg:sticky lg:top-4">
        <TrumpCard card={card} onAreaClick={pendente ? undefined : reveal} />
        <div className="flex flex-wrap gap-2 text-sm">
          <Link to={`/comparar?a=${card.id}`} className="btn bg-sun text-edge">
            <Swords aria-hidden="true" className="size-4" />
            Desafiar para um duelo
          </Link>
          <ReportError card={card} />
        </div>
      </div>

      <div className="min-w-0 space-y-6">
        {pendente ? (
          <section aria-labelledby="titulo-areas" className="hatch space-y-2 rounded-2xl border-2 border-dashed border-muted/60 p-4">
            <h2 id="titulo-areas" className="font-display text-xl">
              Notas por área: em cálculo
            </h2>
            <p className="text-sm font-semibold text-muted">
              As notas de 0 a 100 dependem de classificar proposições e discursos por área, o que ainda
              está sendo feito. Isso não é nota baixa nem falta de dados do parlamentar. Enquanto isso, os
              fatos abaixo já vêm das fontes oficiais.
            </p>
          </section>
        ) : (
          <>
            <WeightsPanel />
            <section aria-labelledby="titulo-areas" className="space-y-2">
              <h2 id="titulo-areas" className="font-display text-2xl">
                De onde vem cada nota
              </h2>
              <p className="text-sm font-semibold text-muted">
                Clique numa área (aqui ou na carta) para ver os subindicadores e os eventos que os
                compõem, cada um com link para a fonte oficial.
              </p>
              <div className="space-y-2">
                {card.areas.map((a) => (
                  <AreaDetails key={a.area} area={a} open={isOpen(a.area)} onToggle={(v) => toggle(a.area, v)} />
                ))}
              </div>
            </section>
          </>
        )}

        <MandatoInfo card={card} />
        <Eleicao card={card} />
        <Proposicoes card={card} />
        <Votacoes card={card} />
        <Presenca card={card} />
        <Discursos card={card} />
        <Gastos card={card} />
        <Condenacoes card={card} />

        <p className="text-xs text-muted">
          Última atualização: {formatDate(card.atualizado_em)} · Metodologia versão{' '}
          {card.metodologia_versao} · <Link to="/metodologia" className="underline">como calculamos</Link>
        </p>
      </div>
    </div>
  )
}

interface AreaDetailsProps {
  area: Area
  open: boolean
  onToggle: (open: boolean) => void
}

function AreaDetails({ area, open, onToggle }: AreaDetailsProps) {
  return (
    <details
      id={`area-${area.area}`}
      open={open}
      onToggle={(e) => onToggle(e.currentTarget.open)}
      className="toy-sm group scroll-mt-4 rounded-xl bg-card"
    >
      <summary className="flex cursor-pointer list-none items-center justify-between gap-3 px-4 py-3 [&::-webkit-details-marker]:hidden">
        <span className="flex items-center gap-2 font-extrabold">
          <span aria-hidden="true" className="text-xs text-muted transition-transform group-open:rotate-90">
            ▶
          </span>
          <span
            className={`grid size-7 place-items-center rounded-full border-2 ${
              area.suficiencia_dados ? 'border-edge text-edge' : 'border-dashed border-muted/60 text-muted'
            }`}
            style={area.suficiencia_dados ? { backgroundColor: AREA_COR[area.area] } : undefined}
          >
            <AreaIcon area={area.area} />
          </span>
          {AREA_LABEL[area.area]}
        </span>
        {area.valor === null ? (
          <span className="hatch shrink-0 whitespace-nowrap rounded-full border-2 border-dashed border-muted/60 px-2 py-0.5 text-xs font-bold text-muted">
            dados insuficientes
          </span>
        ) : (
          <span className="toy-sm rounded-lg bg-sun text-edge px-2 font-display text-lg tabular-nums">{area.valor}</span>
        )}
      </summary>
      <div className="border-t-2 border-dashed border-line px-4 py-3">
        {area.suficiencia_dados ? (
          <ul className="space-y-4">
            {area.subindicadores.map((s) => (
              <li key={s.chave}>
                <p className="flex justify-between gap-3 text-sm">
                  <span className="font-medium">
                    {SUBINDICADOR_LABEL[s.chave]}{' '}
                    <span className="text-muted">(peso {formatPercent(s.peso)})</span>
                  </span>
                  <span className="font-bold tabular-nums">{s.valor}</span>
                </p>
                <ul className="mt-1 space-y-1 border-l-4 pl-3" style={{ borderColor: AREA_COR[area.area] }}>
                  {s.eventos.map((e) => (
                    <li key={e.source_url + e.data} className="text-sm">
                      <span className="tabular-nums text-muted">{formatDate(e.data)}</span> · {e.descricao}
                      <br />
                      <SourceLink fonte={e} />
                    </li>
                  ))}
                </ul>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-sm font-semibold text-muted">
            Esta área fica fora do score geral e não conta como nota baixa. {area.motivo_insuficiencia}
          </p>
        )}
      </div>
    </details>
  )
}

function Section({ id, title, children }: { id: string; title: string; children: ReactNode }) {
  return (
    <section aria-labelledby={id} className="toy space-y-3 rounded-2xl bg-card p-4">
      <h2 id={id} className="font-display text-xl">
        {title}
      </h2>
      {children}
    </section>
  )
}

/** Caixa listrada de "sem dado": nunca vira zero (princípio 6). */
function SemDado({ children }: { children: ReactNode }) {
  return (
    <p className="hatch rounded-lg border-2 border-dashed border-muted/60 p-3 text-sm font-semibold text-muted">
      {children}
    </p>
  )
}

function Numero({ valor, rotulo }: { valor: ReactNode; rotulo: ReactNode }) {
  return (
    <div className="rounded-xl border-2 border-edge bg-paper px-3 py-2">
      <p className="font-display text-2xl tabular-nums">{valor}</p>
      <p className="text-xs font-bold text-muted">{rotulo}</p>
    </div>
  )
}

const TH = 'px-2 py-1.5 font-medium first:pl-0 last:pr-0'
const TD = 'px-2 py-1.5 tabular-nums first:pl-0 last:pr-0'

/** O ano da coleta ainda não acabou: o número vai crescer. */
const parcial = (card: Card, ano: number) => ano === Number(card.atualizado_em.slice(0, 4))

function Ano({ card, ano }: { card: Card; ano: number }) {
  return (
    <th scope="row" className={`${TH} text-left`}>
      {ano}
      {parcial(card, ano) && <span className="ml-1 text-xs font-semibold text-muted">(parcial)</span>}
    </th>
  )
}

function MandatoInfo({ card }: { card: Card }) {
  const m = card.mandato
  const coleta = card.atualizado_em.slice(0, 10)
  return (
    <Section id="titulo-mandato" title="Mandato">
      <p className="text-sm">
        {CASA_LABEL[card.casa]}, {m.legislatura}ª legislatura ({formatDate(m.inicio)} a {formatDate(m.fim)})
        {m.condicao_eleitoral && ` · ${m.condicao_eleitoral}`}
        {m.situacao && ` · situação atual: ${m.situacao}`}
      </p>
      {m.periodos_exercicio.length > 0 ? (
        <p className="text-sm">
          Em exercício:{' '}
          {m.periodos_exercicio
            .map((p) => `${formatDate(p.inicio)} a ${p.fim === coleta ? 'hoje' : formatDate(p.fim)}`)
            .join('; ')}
          . As contagens abaixo só consideram esses períodos.
        </p>
      ) : (
        <SemDado>Nenhum período em exercício nesta legislatura.</SemDado>
      )}
      <SourceLink fonte={card.perfil} />
    </Section>
  )
}

function Eleicao({ card }: { card: Card }) {
  const cs = card.candidaturas
  return (
    <Section id="titulo-eleicao" title="Eleição (TSE)">
      {cs == null ? (
        <SemDado>O cruzamento com os dados do TSE ainda não foi feito para esta carta.</SemDado>
      ) : cs.length === 0 ? (
        <SemDado>
          Não encontramos a candidatura nos dados do TSE. O cruzamento usa o CPF (deputados) ou nome,
          data de nascimento e UF (senadores) e, na dúvida, prefere não ligar. Este caso pede revisão
          manual.
        </SemDado>
      ) : (
        <ul className="space-y-4">
          {cs.map((c) => (
            <CandidaturaInfo key={`${c.eleicao}-${c.numero}-${c.cargo}`} c={c} />
          ))}
        </ul>
      )}
      <p className="text-sm font-semibold text-muted">
        A situação do registro não é lida como inelegibilidade: "indeferido" vai de documento faltando a
        decisão judicial. Nada desta seção entra no score.
      </p>
    </Section>
  )
}

function CandidaturaInfo({ c }: { c: Candidatura }) {
  const tipos = c.bens ? Object.entries(c.bens.por_tipo).slice(0, 5) : []
  const outros = c.bens ? Object.keys(c.bens.por_tipo).length - tipos.length : 0
  return (
    <li className="space-y-2">
      <p className="text-sm">
        <strong>{c.descricao_eleicao}</strong>: {c.cargo.toLowerCase()} por {c.uf}, {c.partido}, número{' '}
        {c.numero} (na urna: {c.nome_urna})
      </p>
      <p className="flex flex-wrap gap-2 text-xs font-extrabold">
        {c.resultado && <span className="rounded-full border-2 border-edge bg-paper px-2">{c.resultado}</span>}
        {c.situacao && <span className="rounded-full border-2 border-line px-2">registro: {c.situacao.toLowerCase()}</span>}
        <span className="rounded-full border-2 border-dashed border-line px-2 text-muted">
          ligada por {c.cruzamento === 'cpf' ? 'CPF' : 'nome, nascimento e UF'}
        </span>
      </p>
      <SourceLink fonte={c} label="Candidatura" />
      {c.bens ? (
        <div className="space-y-2 rounded-xl border-2 border-edge bg-paper p-3">
          <p>
            <span className="font-display text-2xl tabular-nums">{formatBRL(c.bens.total)}</span>{' '}
            <span className="text-sm font-bold text-muted">
              em {c.bens.quantidade} {c.bens.quantidade === 1 ? 'bem declarado' : 'bens declarados'}
            </span>
          </p>
          <ul className="space-y-0.5 text-sm">
            {tipos.map(([tipo, valor]) => (
              <li key={tipo} className="flex justify-between gap-3">
                <span className="min-w-0">{tipo}</span>
                <span className="shrink-0 tabular-nums">{formatBRL(valor)}</span>
              </li>
            ))}
            {outros > 0 && <li className="text-muted">e mais {outros} {outros === 1 ? 'tipo' : 'tipos'}</li>}
          </ul>
          <p className="text-xs font-semibold text-muted">
            Valores informados pelo próprio candidato no registro, não de mercado.
          </p>
          <SourceLink fonte={c.bens} label="Bens" />
        </div>
      ) : c.declarou_bens === false ? (
        <p className="text-sm">Declarou ao TSE não possuir bens.</p>
      ) : (
        <SemDado>Nenhum bem desta candidatura na base do TSE (o que não quer dizer patrimônio zero).</SemDado>
      )}
    </li>
  )
}

function Proposicoes({ card }: { card: Card }) {
  const p = card.proposicoes
  const tipos = Object.entries(p.por_tipo_principal).sort((a, b) => b[1] - a[1])
  return (
    <Section id="titulo-proposicoes" title="Propostas de lei">
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
        <Numero valor={formatNumber(p.autoria_principal)} rotulo="como autor(a) principal" />
        <Numero valor={formatNumber(p.coautoria)} rotulo="como coautor(a)" />
      </div>
      {tipos.length > 0 && (
        <p className="text-sm">
          Como autor(a) principal: {tipos.map(([tipo, n]) => `${n} ${tipo}`).join(', ')}.
        </p>
      )}
      <p className="text-sm font-semibold text-muted">
        Contam só propostas de norma (PEC, projetos de lei e de decreto ou resolução). Requerimentos,
        emendas e pareceres ficam à parte: {formatNumber(p.outras_autoria_principal)} como autor(a)
        principal e {formatNumber(p.outras_coautoria)} como coautor(a). Volume não é qualidade e não
        entra sozinho em nota nenhuma.
      </p>
      <Expandir titulo="Ver as propostas, uma a uma">
        <ListaProposicoes id={card.id} />
      </Expandir>
    </Section>
  )
}

function ListaProposicoes({ id }: { id: string }) {
  const detalhe = use(carregarDetalhe(id))
  const [soPrincipal, setSoPrincipal] = useState(true)
  if (!detalhe) return <SemDado>Lista indisponível.</SemDado>

  const itens = detalhe.proposicoes
    .filter((p) => !soPrincipal || p.autor_principal)
    .sort((a, b) => (b.data_apresentacao ?? '').localeCompare(a.data_apresentacao ?? ''))
  return (
    <div className="space-y-3">
      <label className="flex items-center gap-2 text-sm font-bold">
        <input
          type="checkbox"
          checked={soPrincipal}
          onChange={(e) => setSoPrincipal(e.target.checked)}
          className="size-4 accent-[var(--color-accent)]"
        />
        Só como autor(a) principal
      </label>
      <Limitada
        itens={itens}
        vazio="Nenhuma proposta nesta lista."
        render={(p) => (
          <li key={p.id_oficial} className="space-y-0.5 text-sm">
            <p className="font-extrabold">
              {p.sigla_tipo} {p.numero}/{p.ano}
              {!p.autor_principal && <span className="ml-2 text-xs font-bold text-muted">coautoria</span>}
            </p>
            <p className="line-clamp-3">{p.ementa}</p>
            <p className="text-xs text-muted">
              {p.data_apresentacao && `Apresentada em ${formatDate(p.data_apresentacao)}`}
              {p.situacao && ` · ${p.situacao}`}
            </p>
            <SourceLink fonte={{ source_url: fillUrl(detalhe.proposicao_url, p.id_oficial), fetched_at: detalhe.fetched_at }} />
          </li>
        )}
      />
      {detalhe.outras_proposicoes.length > 0 && (
        <details className="text-sm">
          <summary className="cursor-pointer font-bold">Requerimentos, emendas e outros tipos</summary>
          <table className="mt-2 w-full">
            <thead>
              <tr className="border-b-2 border-edge text-left text-muted">
                <th scope="col" className={TH}>Tipo</th>
                <th scope="col" className={`${TH} text-right`}>Autor(a) principal</th>
                <th scope="col" className={`${TH} text-right`}>Coautoria</th>
              </tr>
            </thead>
            <tbody>
              {detalhe.outras_proposicoes.map((o) => (
                <tr key={o.sigla_tipo} className="border-b border-line last:border-0">
                  <th scope="row" className={`${TH} text-left`}>
                    {o.descricao} <span className="text-muted">({o.sigla_tipo})</span>
                  </th>
                  <td className={`${TD} text-right`}>{o.autoria_principal}</td>
                  <td className={`${TD} text-right`}>{o.coautoria}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mt-2 text-xs text-muted">
            Fontes:{' '}
            {detalhe.outras_proposicoes_fontes.map((url, i) => (
              <span key={url}>
                {i > 0 && ', '}
                <a href={url} target="_blank" rel="noreferrer" className="font-medium text-accent underline">
                  {url.match(/(20\d\d)/)?.[1] ?? hostOf(url)}
                </a>
              </span>
            ))}{' '}
            · coletado em {formatDate(detalhe.fetched_at)}
          </p>
        </details>
      )}
    </div>
  )
}

function Votacoes({ card }: { card: Card }) {
  const anos = card.votacoes
  const total = anos.reduce((acc, a) => acc + a.nominais_em_exercicio, 0)
  const votou = anos.reduce((acc, a) => acc + a.votou, 0)
  return (
    <Section id="titulo-votacoes" title="Votações nominais em plenário">
      {total === 0 ? (
        <SemDado>Nenhuma votação nominal durante os períodos em exercício.</SemDado>
      ) : (
        <>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
            <Numero valor={formatPercent(votou / total)} rotulo={`votou em ${formatNumber(votou)} de ${formatNumber(total)}`} />
          </div>
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b-2 border-edge text-left text-muted">
                <th scope="col" className={TH}>Ano</th>
                <th scope="col" className={`${TH} text-right`}>Votou</th>
                <th scope="col" className={`${TH} text-right`}>Votações</th>
                <th scope="col" className={`${TH} text-right`}>%</th>
              </tr>
            </thead>
            <tbody>
              {anos.map((a) => (
                <tr key={a.ano} className="border-b border-line last:border-0">
                  <Ano card={card} ano={a.ano} />
                  <td className={`${TD} text-right`}>{formatNumber(a.votou)}</td>
                  <td className={`${TD} text-right`}>{formatNumber(a.nominais_em_exercicio)}</td>
                  <td className={`${TD} text-right`}>
                    {a.nominais_em_exercicio > 0 ? formatPercent(a.votou / a.nominais_em_exercicio) : '–'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="text-sm font-semibold text-muted">
            Mede participação, não o lado do voto: votar sim ou não pesa igual. Não entra no score.
          </p>
        </>
      )}
      <Expandir titulo="Ver cada voto, com link para a votação">
        <ListaVotos card={card} />
      </Expandir>
    </Section>
  )
}

function ListaVotos({ card }: { card: Card }) {
  // As duas buscas começam juntas; `use` só espera.
  const pDetalhe = carregarDetalhe(card.id)
  const pVotacoes = carregarVotacoes(card.casa)
  const detalhe = use(pDetalhe)
  const votacoes = use(pVotacoes)
  if (!detalhe || !votacoes) return <SemDado>Lista indisponível.</SemDado>

  const itens = detalhe.votos
    .map(([vid, voto]) => ({ vid, voto, v: votacoes.itens[vid] }))
    .filter((x) => x.v)
    .sort((a, b) => b.v.data.localeCompare(a.v.data) || b.vid.localeCompare(a.vid))
  return (
    <Limitada
      itens={itens}
      vazio="Nenhum voto registrado."
      render={({ vid, voto, v }) => (
        <li key={vid} className="space-y-0.5 text-sm">
          <p className="flex flex-wrap items-center gap-2">
            <span className="tabular-nums text-muted">{formatDate(v.data)}</span>
            <span
              className={`rounded-full border-2 px-2 text-xs font-extrabold ${
                voto === 'Não votou' ? 'border-dashed border-muted/60 text-muted' : 'border-edge bg-paper'
              }`}
            >
              {voto}
            </span>
          </p>
          <p className="line-clamp-2">{v.descricao}</p>
          <SourceLink fonte={{ source_url: v.source_url ?? fillUrl(votacoes.source_url, vid), fetched_at: votacoes.fetched_at }} />
        </li>
      )}
    />
  )
}

function Presenca({ card }: { card: Card }) {
  const anos = card.presenca
  const sessoes = anos.reduce((acc, a) => acc + a.sessoes, 0)
  const presentes = anos.reduce((acc, a) => acc + a.presentes, 0)
  const semLista = anos.reduce((acc, a) => acc + a.sessoes_sem_lista, 0)
  const senado = anos[0]?.base === 'votacoes_nominais'
  return (
    <Section id="titulo-presenca" title="Presença em plenário">
      {sessoes === 0 ? (
        <SemDado>Sem dados de presença para os períodos em exercício.</SemDado>
      ) : (
        <>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
            <Numero valor={formatPercent(presentes / sessoes)} rotulo={`presente em ${formatNumber(presentes)} de ${formatNumber(sessoes)} sessões`} />
          </div>
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b-2 border-edge text-left text-muted">
                <th scope="col" className={TH}>Ano</th>
                <th scope="col" className={`${TH} text-right`}>Presente</th>
                <th scope="col" className={`${TH} text-right`}>Sessões</th>
                <th scope="col" className={`${TH} text-right`}>Fonte</th>
              </tr>
            </thead>
            <tbody>
              {anos.map((a) => (
                <tr key={a.ano} className="border-b border-line last:border-0">
                  <Ano card={card} ano={a.ano} />
                  <td className={`${TD} text-right`}>{formatNumber(a.presentes)}</td>
                  <td className={`${TD} text-right`}>{formatNumber(a.sessoes)}</td>
                  <td className={`${TD} text-right`}>
                    <a href={a.source_url} target="_blank" rel="noreferrer" className="text-xs font-medium text-accent underline">
                      {hostOf(a.source_url)}
                      <span className="sr-only"> (dados de {a.ano}, abre em nova aba)</span>
                    </a>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="text-sm font-semibold text-muted">
            {senado
              ? 'O Senado não publica lista de presença por sessão. Contamos as sessões que tiveram votação nominal: presente é quem votou ou registrou presença nelas.'
              : `Sessões deliberativas do plenário com lista de presença publicada.${
                  semLista > 0 ? ` ${semLista} sessões sem lista ficaram fora da conta.` : ''
                }`}{' '}
            Não entra no score.
          </p>
          <p className="text-xs text-muted">Coletado em {formatDate(anos.at(-1)!.fetched_at)}.</p>
        </>
      )}
    </Section>
  )
}

function Discursos({ card }: { card: Card }) {
  return (
    <Section id="titulo-discursos" title="Discursos em plenário">
      {card.discursos === null ? (
        <SemDado>Os discursos não puderam ser coletados nesta atualização (a API da casa falhou).</SemDado>
      ) : (
        <>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
            <Numero valor={formatNumber(card.discursos)} rotulo="discursos na legislatura" />
          </div>
          <p className="text-sm font-semibold text-muted">
            Na próxima etapa, os discursos são classificados por área para medir a coerência entre o que
            se fala e o que se propõe e vota.
          </p>
          {card.discursos > 0 && (
            <Expandir titulo="Ler os discursos">
              <ListaDiscursos id={card.id} />
            </Expandir>
          )}
        </>
      )}
    </Section>
  )
}

function ListaDiscursos({ id }: { id: string }) {
  const detalhe = use(carregarDetalhe(id))
  if (!detalhe?.discursos) return <SemDado>Lista indisponível.</SemDado>
  const itens = [...detalhe.discursos].sort((a, b) => b.data.localeCompare(a.data))
  return (
    <Limitada
      itens={itens}
      vazio="Nenhum discurso."
      render={(d, i) => (
        <li key={`${d.data}-${i}`} className="space-y-0.5 text-sm">
          <p className="text-xs font-bold text-muted">
            {formatDate(d.data)}
            {(d.fase ?? d.tipo) && ` · ${d.fase ?? d.tipo}`}
          </p>
          <p className="line-clamp-4 whitespace-pre-line">{d.trecho}</p>
          <SourceLink fonte={d} />
        </li>
      )}
    />
  )
}

function Gastos({ card }: { card: Card }) {
  const anos = card.gastos
  return (
    <Section id="titulo-gastos" title="Gastos da cota parlamentar">
      {anos.length === 0 ? (
        <SemDado>Nenhuma despesa da cota encontrada nos dados da casa para este mandato.</SemDado>
      ) : (
        <>
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b-2 border-edge text-left text-muted">
                <th scope="col" className={TH}>Ano</th>
                <th scope="col" className={`${TH} text-right`}>Total</th>
                <th scope="col" className={`${TH} text-right`}>Mediana da casa</th>
                <th scope="col" className={`${TH} text-right`}>Fonte</th>
              </tr>
            </thead>
            <tbody>
              {anos.map((g) => (
                <tr key={g.ano} className="border-b border-line last:border-0">
                  <Ano card={card} ano={g.ano} />
                  <td className={`${TD} text-right font-bold`}>{formatBRL(g.total)}</td>
                  <td className={`${TD} text-right`}>
                    {formatBRL(g.mediana_casa)}
                    <span className="block text-xs text-muted">{formatPercent(g.total / g.mediana_casa)} da mediana</span>
                  </td>
                  <td className={`${TD} text-right`}>
                    <a href={g.source_url} target="_blank" rel="noreferrer" className="text-xs font-medium text-accent underline">
                      {hostOf(g.source_url)}
                      <span className="sr-only"> (despesas de {g.ano}, abre em nova aba)</span>
                    </a>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="text-sm font-semibold text-muted">
            Valor reembolsado pela cota, por ano. A mediana compara com quem teve despesas no mesmo ano
            na mesma casa. Gastar mais ou menos não entra no score.
          </p>
          <p className="text-xs text-muted">Coletado em {formatDate(anos.at(-1)!.fetched_at)}.</p>
        </>
      )}
    </Section>
  )
}

function Condenacoes({ card }: { card: Card }) {
  return (
    <Section id="titulo-condenacoes" title="Condenações">
      <p className="text-sm text-muted">
        Só aparecem condenações com trânsito em julgado ou inelegibilidade registrada no TSE, sempre com
        link para a decisão. Processos em andamento não são exibidos. Não entra no score.
      </p>
      {card.condenacoes === undefined ? (
        <SemDado>A curadoria de condenações ainda não foi feita para esta carta.</SemDado>
      ) : card.condenacoes.length === 0 ? (
        <p className="text-sm">Nenhuma condenação com trânsito em julgado registrada.</p>
      ) : (
        <ul className="space-y-2">
          {card.condenacoes.map((c) => (
            <li key={c.numero_processo} className="rounded-lg border-2 border-edge p-3 text-sm">
              <p className="font-medium">
                {c.tribunal} · processo {c.numero_processo}
              </p>
              <p>{c.resumo}</p>
              <p className="text-muted">
                Trânsito em julgado em {formatDate(c.data_transito)} ·{' '}
                <a href={c.url_decisao} target="_blank" rel="noreferrer" className="font-medium text-accent underline">
                  ver decisão<span className="sr-only"> (abre em nova aba)</span>
                </a>
              </p>
            </li>
          ))}
        </ul>
      )}
    </Section>
  )
}

/** Seção recolhida que só busca o detalhe (~100 KB) quando o leitor abre. */
function Expandir({ titulo, children }: { titulo: string; children: ReactNode }) {
  const [aberto, setAberto] = useState(false)
  // Nos mocks não há detalhe: melhor esconder do que abrir uma lista vazia.
  if (IS_MOCK) return null
  return (
    <details onToggle={(e) => setAberto(e.currentTarget.open)} className="group rounded-xl border-2 border-dashed border-line">
      <summary className="flex cursor-pointer list-none items-center gap-2 px-3 py-2 text-sm font-extrabold [&::-webkit-details-marker]:hidden">
        <span aria-hidden="true" className="text-xs text-muted transition-transform group-open:rotate-90">
          ▶
        </span>
        {titulo}
      </summary>
      {aberto && (
        <div className="border-t-2 border-dashed border-line px-3 py-3">
          <Carregando fallback={<p role="status" className="text-sm font-bold text-muted">Buscando a lista…</p>}>
            {children}
          </Carregando>
        </div>
      )}
    </details>
  )
}

const PASSO = 20

function Limitada<T>({ itens, render, vazio }: { itens: T[]; render: (item: T, i: number) => ReactNode; vazio: string }) {
  const [n, setN] = useState(PASSO)
  if (itens.length === 0) return <p className="text-sm text-muted">{vazio}</p>
  return (
    <div className="space-y-3">
      <ul className="space-y-3">{itens.slice(0, n).map(render)}</ul>
      {itens.length > n && (
        <button type="button" onClick={() => setN((x) => x + PASSO * 2)} className="btn bg-card text-sm">
          Mostrar mais ({formatNumber(n)} de {formatNumber(itens.length)})
        </button>
      )}
    </div>
  )
}

function ReportError({ card }: { card: Card }) {
  const title = `Erro na carta: ${card.nome} (${card.id})`
  const body = `Carta: ${card.nome} (${card.id})\nMetodologia: ${card.metodologia_versao}\n\nO que está errado:\n\nFonte que mostra o valor correto:\n`
  const href = `${REPO_ISSUES}?${new URLSearchParams({ title, body })}`
  return (
    <a href={href} target="_blank" rel="noreferrer" className="btn bg-card">
      Reportar erro<span className="sr-only"> (abre em nova aba)</span>
    </a>
  )
}
