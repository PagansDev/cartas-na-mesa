import Fuse from 'fuse.js'
import { Dices, Search } from 'lucide-react'
import { use, useMemo, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router'
import { AreaIcon } from '../components/AreaIcon.tsx'
import { HoloFrame } from '../components/HoloFrame.tsx'
import { ScoreStar } from '../components/ScoreStar.tsx'
import { WeightsPanel } from '../components/WeightsPanel.tsx'
import { AREAS, CASA_LABEL } from '../lib/areas.ts'
import { carregarIndice } from '../lib/data.ts'
import { initials } from '../lib/format.ts'
import { notasPendentes, overallScore, sufficientAreaCount } from '../lib/score.ts'
import { useWeights } from '../lib/weights.tsx'
import type { Resumo } from '../types.ts'

/** Cartas por "mão": 750 de uma vez pesam no celular. */
const MAO = 48

const fieldClass = 'toy-sm rounded-xl bg-card px-3 py-2 font-semibold'

/** Cartas levemente tortas, como jogadas na mesa; endireitam no hover. */
const TILT = ['-rotate-2', 'rotate-1', '-rotate-1', 'rotate-2', 'rotate-0', '-rotate-1']

export function Home() {
  const cards = use(carregarIndice())
  const { fuse, partidos, ufs } = useMemo(
    () => ({
      fuse: new Fuse(cards, { keys: ['nome'], threshold: 0.35, ignoreDiacritics: true }),
      partidos: [...new Set(cards.map((c) => c.partido))].sort(),
      ufs: [...new Set(cards.map((c) => c.uf))].sort(),
    }),
    [cards],
  )
  const temNotas = cards.some((c) => !notasPendentes(c))
  // Filtros na URL: a busca pode ser compartilhada e o "voltar" do navegador funciona.
  const [params, setParams] = useSearchParams()
  const navigate = useNavigate()
  // A busca tem estado local: ligar o input direto na URL perde letras quando se digita rápido.
  const [q, setQ] = useState(() => params.get('q') ?? '')
  const casa = params.get('casa') ?? ''
  const partido = params.get('partido') ?? ''
  const uf = params.get('uf') ?? ''
  // Por padrão, só quem está no mandato; suplentes que já saíram aparecem com o filtro.
  const todos = params.get('todos') === '1'
  const [visiveis, setVisiveis] = useState(MAO)

  const setParam = (key: string, value: string) => {
    const next = new URLSearchParams(params)
    if (value) next.set(key, value)
    else next.delete(key)
    setParams(next, { replace: true })
    setVisiveis(MAO)
  }

  const results = useMemo(() => {
    const base = q.trim() ? fuse.search(q.trim()).map((r) => r.item) : cards
    return base.filter(
      (c) =>
        (todos || c.em_exercicio) &&
        (!casa || c.casa === casa) &&
        (!partido || c.partido === partido) &&
        (!uf || c.uf === uf),
    )
  }, [q, casa, partido, uf, todos, fuse, cards])

  const drawCard = () => {
    const pool = results.length > 0 ? results : cards
    navigate(`/p/${pool[Math.floor(Math.random() * pool.length)].id}`)
  }

  return (
    <div className="space-y-6">
      <section aria-labelledby="titulo-home" className="grid items-center gap-4 sm:grid-cols-[1fr_auto]">
        <div className="space-y-3">
          <h1 id="titulo-home" className="font-display text-4xl leading-tight sm:text-5xl">
            Embaralhe, compare e{' '}
            <span className="inline-block -rotate-2 rounded-xl border-2 border-edge bg-sun px-2 text-edge shadow-[0_5px_0_var(--color-edge),0_0_24px_rgb(255_210_63/0.35)]">
              confira a fonte
            </span>
          </h1>
          <p className="max-w-2xl text-lg font-semibold text-muted">
            Cada parlamentar é uma carta com notas de 0 a 100 por área, calculadas só com dados oficiais:
            o que propõe, como vota e o que fala em plenário. Nenhuma nota mede ideologia. Clique numa
            área da carta para ver de onde vem o número.
          </p>
        </div>
        <button type="button" onClick={drawCard} className="btn justify-self-start bg-grape px-5 py-3 text-xl text-white">
          <Dices aria-hidden="true" className="size-6" />
          Puxar uma carta
        </button>
      </section>

      <section aria-label="Busca e filtros" className="toy grid gap-3 rounded-2xl bg-accent-soft p-4 sm:grid-cols-[2fr_auto_1fr_1fr]">
        <label className="grid gap-1 text-sm font-extrabold">
          Buscar por nome
          <span className="relative">
            <Search aria-hidden="true" className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted" />
            <input
              type="search"
              value={q}
              onChange={(e) => {
                setQ(e.target.value)
                setParam('q', e.target.value)
              }}
              placeholder={cards[0] ? `Ex.: ${cards[0].nome.split(' ')[0]}` : undefined}
              className={`${fieldClass} w-full pl-9`}
            />
          </span>
        </label>
        <fieldset className="grid gap-1 text-sm font-extrabold">
          <legend className="mb-1">Casa</legend>
          <div className="flex gap-1.5">
            {[
              ['', 'Todas'],
              ['camara', 'Câmara'],
              ['senado', 'Senado'],
            ].map(([value, label]) => (
              <button
                key={value}
                type="button"
                aria-pressed={casa === value}
                onClick={() => setParam('casa', value)}
                className={`btn px-3 py-2 text-sm ${casa === value ? 'bg-accent text-edge' : 'bg-card'}`}
              >
                {label}
              </button>
            ))}
          </div>
        </fieldset>
        <label className="grid gap-1 text-sm font-extrabold">
          Partido
          <select value={partido} onChange={(e) => setParam('partido', e.target.value)} className={fieldClass}>
            <option value="">Todos</option>
            {partidos.map((p) => (
              <option key={p}>{p}</option>
            ))}
          </select>
        </label>
        <label className="grid gap-1 text-sm font-extrabold">
          UF
          <select value={uf} onChange={(e) => setParam('uf', e.target.value)} className={fieldClass}>
            <option value="">Todas</option>
            {ufs.map((u) => (
              <option key={u}>{u}</option>
            ))}
          </select>
        </label>
        <label className="flex items-center gap-2 text-sm font-bold sm:col-span-4">
          <input
            type="checkbox"
            checked={todos}
            onChange={(e) => setParam('todos', e.target.checked ? '1' : '')}
            className="size-4 accent-[var(--color-accent)]"
          />
          Incluir quem não está mais no mandato (suplentes que já saíram, renúncias, licenças longas)
        </label>
      </section>

      {temNotas && <WeightsPanel />}

      <section aria-labelledby="titulo-resultados" className="space-y-3">
        <h2 id="titulo-resultados" className="font-display text-xl" aria-live="polite">
          {results.length} {results.length === 1 ? 'carta' : 'cartas'} na mesa{' '}
          <span className="font-sans text-sm font-bold text-muted">(em ordem alfabética)</span>
        </h2>
        {results.length === 0 ? (
          <p className="rounded-2xl border-[3px] border-dashed border-white/20 p-8 text-center text-lg font-bold text-muted">
            Nenhuma carta com esses filtros. Tente mudar a busca!
          </p>
        ) : (
          <ul className="grid grid-cols-2 gap-x-4 gap-y-6 sm:grid-cols-3 lg:grid-cols-4">
            {results.slice(0, visiveis).map((c, i) => (
              // Efeito de "distribuir as cartas" na mesa, em sequência.
              <li key={c.id} className="animate-deal" style={{ animationDelay: `${Math.min((i % MAO) * 45, 700)}ms` }}>
                <div className={`transition-transform duration-300 hover:-translate-y-2 hover:rotate-0 ${TILT[i % TILT.length]}`}>
                  <MiniCard card={c} />
                </div>
              </li>
            ))}
          </ul>
        )}
        {results.length > visiveis && (
          <div className="flex justify-center pt-2">
            <button type="button" onClick={() => setVisiveis((v) => v + MAO)} className="btn bg-grape px-5 py-3 text-white">
              <Dices aria-hidden="true" className="size-5" />
              Mostrar mais {Math.min(MAO, results.length - visiveis)} cartas
              <span className="font-semibold opacity-80">({visiveis} de {results.length})</span>
            </button>
          </div>
        )}
      </section>
    </div>
  )
}

function MiniCard({ card }: { card: Resumo }) {
  const { weights } = useWeights()
  const score = overallScore(card, weights)
  const comDados = sufficientAreaCount(card)
  const pendente = notasPendentes(card)
  const suficiente = new Set(card.areas.filter((a) => a.suficiencia_dados).map((a) => a.area))
  const label = `${card.nome}, ${card.partido}-${card.uf}, ${CASA_LABEL[card.casa]}. Score geral: ${
    score ?? (pendente ? 'em cálculo' : 'dados insuficientes')
  }. ${pendente ? 'Notas em cálculo.' : `${comDados} de 8 áreas com dados.`}`

  return (
    <HoloFrame>
      <Link to={`/p/${card.id}`} aria-label={label} className="card-frame toy block rounded-[1.2rem] p-1.5">
        <div className="card-inner rounded-[0.85rem] border-2 border-edge p-2">
          <div className="card-art relative grid aspect-[4/3] place-items-center rounded-lg border-2 border-edge">
            {card.foto_url ? (
              <img
                src={card.foto_url}
                alt=""
                loading="lazy"
                className="absolute inset-0 size-full rounded-[0.4rem] object-cover"
              />
            ) : (
              <span className="toy-sm grid size-14 place-items-center rounded-full bg-card font-display text-2xl">
                {initials(card.nome)}
              </span>
            )}
            <span className="toy-sm absolute bottom-1.5 left-1.5 -rotate-6 rounded-md bg-sun text-edge px-1.5 py-0.5 text-[0.6rem] font-black uppercase tracking-wider">
              {CASA_LABEL[card.casa]}
            </span>
            <div className="absolute -right-2 -top-3 rotate-12">
              <ScoreStar score={score} size="sm" pendente={pendente} />
            </div>
          </div>
          <p className="mt-2 line-clamp-2 min-h-[2.5em] font-display text-lg leading-tight">{card.nome}</p>
          <p className="text-xs font-bold text-muted">
            {card.partido} – {card.uf}
            {pendente ? '' : ` · ${comDados}/8 áreas`}
            {!card.em_exercicio && ' · fora do mandato'}
          </p>
          {/* Uma bolinha por área: colorida = tem dados; tracejada e apagada = dados insuficientes. */}
          <div className="mt-2 grid grid-cols-8 gap-0.5" aria-hidden="true">
            {AREAS.map(({ key, cor }) => (
              <span
                key={key}
                style={suficiente.has(key) ? { backgroundColor: cor } : undefined}
                className={`grid aspect-square place-items-center rounded-full ${
                  suficiente.has(key)
                    ? 'border-2 border-edge text-edge'
                    : 'border-2 border-dashed border-muted/50 text-muted/50'
                }`}
              >
                <AreaIcon area={key} className="size-3" />
              </span>
            ))}
          </div>
        </div>
      </Link>
    </HoloFrame>
  )
}
