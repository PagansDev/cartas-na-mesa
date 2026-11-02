import { useState } from 'react'
import type { ReactNode } from 'react'
import { Swords } from 'lucide-react'
import { Link, useParams } from 'react-router'
import { AreaIcon } from '../components/AreaIcon.tsx'
import { SourceLink } from '../components/SourceLink.tsx'
import { TrumpCard } from '../components/TrumpCard.tsx'
import { WeightsPanel } from '../components/WeightsPanel.tsx'
import { AREA_COR, AREA_LABEL, SUBINDICADOR_LABEL } from '../lib/areas.ts'
import { getCard } from '../lib/data.ts'
import { formatBRL, formatDate, formatPercent } from '../lib/format.ts'
import type { Area, AreaKey, Card } from '../types.ts'
import { NotFound } from './NotFound.tsx'

const REPO_ISSUES = 'https://github.com/PagansDev/cartas-na-mesa/issues/new'

export function CardPage() {
  const { id = '' } = useParams()
  const card = getCard(id)
  // Chave inclui o id: ao trocar de parlamentar, nada fica aberto por engano.
  const [open, setOpen] = useState<Record<string, boolean>>({})
  if (!card) return <NotFound />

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
        <TrumpCard card={card} onAreaClick={reveal} />
        <div className="flex flex-wrap gap-2 text-sm">
          <Link to={`/comparar?a=${card.id}`} className="btn bg-sun text-edge">
            <Swords aria-hidden="true" className="size-4" />
            Desafiar para um duelo
          </Link>
          <ReportError card={card} />
        </div>
      </div>

      <div className="min-w-0 space-y-6">
        <WeightsPanel />

        <section aria-labelledby="titulo-areas" className="space-y-2">
          <h2 id="titulo-areas" className="font-display text-2xl">
            De onde vem cada nota
          </h2>
          <p className="text-sm font-semibold text-muted">
            Clique numa área (aqui ou na carta) para ver os subindicadores e os eventos que os compõem,
            cada um com link para a fonte oficial.
          </p>
          <div className="space-y-2">
            {card.areas.map((a) => (
              <AreaDetails key={a.area} area={a} open={isOpen(a.area)} onToggle={(v) => toggle(a.area, v)} />
            ))}
          </div>
        </section>

        <Gastos card={card} />
        <Presenca card={card} />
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
    <section aria-labelledby={id} className="toy space-y-2 rounded-2xl bg-card p-4">
      <h2 id={id} className="font-display text-xl">
        {title}
      </h2>
      {children}
    </section>
  )
}

function Gastos({ card }: { card: Card }) {
  const g = card.gastos
  return (
    <Section id="titulo-gastos" title="Gastos da cota parlamentar">
      {g ? (
        <>
          <p>
            <span className="text-2xl font-black tabular-nums">{formatBRL(g.total)}</span> em {g.ano}
          </p>
          <p className="text-sm font-semibold text-muted">
            Mediana da casa: {formatBRL(g.mediana_casa)} ({formatPercent(g.total / g.mediana_casa)} da
            mediana). Não entra no score.
          </p>
          <SourceLink fonte={g} />
        </>
      ) : (
        <p className="text-sm text-muted">Sem dados de gastos para este período.</p>
      )}
    </Section>
  )
}

function Presenca({ card }: { card: Card }) {
  const p = card.presenca
  return (
    <Section id="titulo-presenca" title="Presença em sessões">
      {p ? (
        <>
          <p>
            <span className="text-2xl font-black tabular-nums">{formatPercent(p.presentes / p.sessoes)}</span>{' '}
            ({p.presentes} de {p.sessoes} sessões)
          </p>
          <p className="text-sm font-semibold text-muted">Presença geral, fora das áreas. Não entra no score.</p>
          <SourceLink fonte={p} />
        </>
      ) : (
        <p className="hatch rounded-lg border-2 border-dashed border-muted/60 p-3 text-sm font-semibold text-muted">
          Dados insuficientes de presença para este mandato.
        </p>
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
      {card.condenacoes.length === 0 ? (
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
