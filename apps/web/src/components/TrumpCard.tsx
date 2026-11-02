import { CASA_LABEL, AREAS } from '../lib/areas.ts'
import { formatDate, initials } from '../lib/format.ts'
import { notasPendentes, overallScore, sufficientAreaCount } from '../lib/score.ts'
import { useWeights } from '../lib/weights.tsx'
import type { AreaKey, Card } from '../types.ts'
import { AreaBar } from './AreaBar.tsx'
import { AreaIcon } from './AreaIcon.tsx'
import { HoloFrame } from './HoloFrame.tsx'
import { ScoreStar } from './ScoreStar.tsx'

interface TrumpCardProps {
  card: Card
  /** Áreas em que esta carta tem o maior valor numa comparação. */
  destaques?: Set<AreaKey>
  /** Torna cada área clicável (página da carta: abre o detalhamento). */
  onAreaClick?: (area: AreaKey) => void
}

const CARGO: Record<Card['casa'], string> = {
  camara: 'Deputado(a) Federal',
  senado: 'Senador(a)',
}

export function TrumpCard({ card, destaques, onAreaClick }: TrumpCardProps) {
  const { weights, isDefault } = useWeights()
  const score = overallScore(card, weights)
  const pendente = notasPendentes(card)
  const byKey = new Map(card.areas.map((a) => [a.area, a]))

  return (
    <HoloFrame className="w-full max-w-sm">
      <article aria-labelledby={`nome-${card.id}`} className="card-frame toy relative rounded-[1.4rem] p-2">
        <div className="absolute -right-2 -top-4 z-10 flex rotate-12 flex-col items-center">
          <ScoreStar score={score} pendente={pendente} />
          <span className="toy-sm -mt-1 rounded-full bg-card px-2 text-[0.6rem] font-black uppercase tracking-wider">
            {pendente ? 'notas' : isDefault ? 'geral' : 'seus pesos'}
          </span>
        </div>

        <div className="card-inner overflow-hidden rounded-[1rem] border-2 border-edge">
          <header className="px-4 pb-2 pr-20 pt-3">
            <h2 id={`nome-${card.id}`} className="font-display text-2xl leading-tight">
              {card.nome}
            </h2>
            <p className="mt-1 inline-block rounded-full bg-white/10 px-2.5 py-0.5 text-xs font-extrabold tracking-wide ring-1 ring-white/15">
              {card.partido} – {card.uf}
            </p>
          </header>

          <div className="card-art relative mx-3 grid aspect-[4/3] place-items-center overflow-hidden rounded-xl border-2 border-edge">
            {card.foto_url ? (
              <img src={card.foto_url} alt={`Foto de ${card.nome}`} className="absolute inset-0 size-full object-cover" />
            ) : (
              <span
                role="img"
                aria-label={`Sem foto de ${card.nome}`}
                className="toy grid size-24 place-items-center rounded-full bg-card font-display text-4xl"
              >
                {initials(card.nome)}
              </span>
            )}
            <span className="toy-sm absolute left-2 top-2 -rotate-6 rounded-md bg-sun text-edge px-2 py-0.5 text-[0.65rem] font-black uppercase tracking-wider">
              {CASA_LABEL[card.casa]}
            </span>
          </div>

          <p className="mx-3 mt-2 flex justify-between rounded-lg border-2 border-edge bg-accent-soft px-3 py-1 text-xs font-extrabold uppercase tracking-wider">
            <span>{CARGO[card.casa]}</span>
            <span>Leg. {card.mandato.legislatura}</span>
          </p>

          <div className="mx-3 my-3 space-y-1.5">
            {AREAS.map(({ key, short, cor }) => (
              <AreaBar
                key={key}
                label={short}
                cor={cor}
                icon={<AreaIcon area={key} />}
                valor={byKey.get(key)?.valor ?? null}
                destaque={destaques?.has(key)}
                vazio={pendente ? 'em cálculo' : undefined}
                onClick={onAreaClick && (() => onAreaClick(key))}
              />
            ))}
          </div>

          <footer className="flex justify-between border-t-2 border-dashed border-line/70 px-4 py-2 text-[0.65rem] font-semibold text-muted">
            <span>{pendente ? 'notas em cálculo' : `${sufficientAreaCount(card)}/8 áreas com dados`}</span>
            <span className="tabular-nums">
              {card.uf} · {card.id_oficial} · {formatDate(card.atualizado_em)}
            </span>
          </footer>
        </div>
      </article>
    </HoloFrame>
  )
}
