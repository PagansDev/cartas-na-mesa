import { Dices, Swords } from 'lucide-react'
import { use, useState } from 'react'
import { useSearchParams } from 'react-router'
import { AreaIcon } from '../components/AreaIcon.tsx'
import { CardBack } from '../components/CardBack.tsx'
import { Carregando } from '../components/Carregando.tsx'
import { TrumpCard } from '../components/TrumpCard.tsx'
import { WeightsPanel } from '../components/WeightsPanel.tsx'
import { AREA_LABEL, AREAS, CASA_LABEL } from '../lib/areas.ts'
import { carregarCarta, carregarIndice } from '../lib/data.ts'
import { formatBRL, formatNumber, formatPercent } from '../lib/format.ts'
import { notasPendentes, overallScore } from '../lib/score.ts'
import { useWeights } from '../lib/weights.tsx'
import type { AreaKey, Card } from '../types.ts'

export function Compare() {
  const [params, setParams] = useSearchParams()
  const idA = params.get('a') ?? ''
  const idB = params.get('b') ?? ''

  const choose = (slot: 'a' | 'b', id: string) => {
    const next = new URLSearchParams(params)
    if (id) next.set(slot, id)
    else next.delete(slot)
    setParams(next, { replace: true })
  }

  return (
    <div className="space-y-6">
      <header className="space-y-1">
        <h1 className="flex items-center gap-2 font-display text-4xl">
          <Swords aria-hidden="true" className="size-8" />
          Duelo de cartas
        </h1>
        <p className="font-semibold text-muted">
          Escolha duas cartas, depois um atributo: vence a rodada quem tiver a maior nota naquela área.
        </p>
      </header>

      <div className="grid gap-3 sm:grid-cols-2">
        <Picker label="Primeira carta" value={idA} onChange={(id) => choose('a', id)} />
        <Picker label="Segunda carta" value={idB} onChange={(id) => choose('b', id)} />
      </div>

      {/* Trocar de carta só recarrega o duelo, não os seletores. */}
      <Carregando fallback={<Duelo destaquesA={new Set()} destaquesB={new Set()} />}>
        <Duelando idA={idA} idB={idB} />
      </Carregando>
    </div>
  )
}

function Picker({ label, value, onChange }: { label: string; value: string; onChange: (id: string) => void }) {
  const cards = use(carregarIndice())
  return (
    <label className="grid gap-1 text-sm font-extrabold">
      {label}
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="toy-sm rounded-xl bg-card px-3 py-2 font-semibold"
      >
        <option value="">Escolha um parlamentar</option>
        {(['camara', 'senado'] as const).map((casa) => (
          <optgroup key={casa} label={CASA_LABEL[casa]}>
            {cards
              .filter((c) => c.casa === casa)
              .map((c) => (
                <option key={c.id} value={c.id}>
                  {c.nome} ({c.partido}-{c.uf}){!c.em_exercicio && ' · fora do mandato'}
                </option>
              ))}
          </optgroup>
        ))}
      </select>
    </label>
  )
}

const valor = (card: Card, key: AreaKey) => card.areas.find((x) => x.area === key)?.valor ?? null

function Duelando({ idA, idB }: { idA: string; idB: string }) {
  // As duas buscas começam juntas; `use` só espera.
  const pa = idA ? carregarCarta(idA) : null
  const pb = idB ? carregarCarta(idB) : null
  const a = pa ? (use(pa) ?? undefined) : undefined
  const b = pb ? (use(pb) ?? undefined) : undefined
  const temNotas = (a && !notasPendentes(a)) || (b && !notasPendentes(b))
  return (
    <>
      {temNotas && <WeightsPanel />}
      {temNotas || !a || !b ? (
        <Comparison a={a} b={b} />
      ) : (
        <>
          <p className="hatch rounded-2xl border-2 border-dashed border-muted/60 p-4 text-sm font-semibold text-muted">
            As rodadas por área começam quando as notas forem calculadas. Por enquanto, compare os fatos
            coletados, lado a lado.
          </p>
          <Duelo a={a} b={b} destaquesA={new Set()} destaquesB={new Set()} />
        </>
      )}
      {a && b && <Fatos a={a} b={b} />}
    </>
  )
}

function Duelo({ a, b, destaquesA, destaquesB }: { a?: Card; b?: Card; destaquesA: Set<AreaKey>; destaquesB: Set<AreaKey> }) {
  return (
    <div className="grid items-center justify-items-center gap-4 md:grid-cols-[1fr_auto_1fr]">
      <Slot card={a} destaques={destaquesA} label="Escolha a primeira carta" />
      <VsBadge />
      <Slot card={b} destaques={destaquesB} label="Escolha a segunda carta" />
    </div>
  )
}

const soma = <T,>(itens: T[], f: (x: T) => number) => itens.reduce((acc, x) => acc + f(x), 0)

/** Fatos sem vencedor: aqui ninguém "ganha" por gastar menos ou propor mais. */
function Fatos({ a, b }: { a: Card; b: Card }) {
  const anoGasto = Number(a.atualizado_em.slice(0, 4)) - 1
  const linhas: { rotulo: string; f: (c: Card) => string | null }[] = [
    {
      rotulo: 'Presença em plenário',
      f: (c) => {
        const s = soma(c.presenca, (p) => p.sessoes)
        return s > 0 ? formatPercent(soma(c.presenca, (p) => p.presentes) / s) : null
      },
    },
    {
      rotulo: 'Participação em votações nominais',
      f: (c) => {
        const n = soma(c.votacoes, (v) => v.nominais_em_exercicio)
        return n > 0 ? formatPercent(soma(c.votacoes, (v) => v.votou) / n) : null
      },
    },
    { rotulo: 'Propostas como autor(a) principal', f: (c) => formatNumber(c.proposicoes.autoria_principal) },
    { rotulo: 'Propostas como coautor(a)', f: (c) => formatNumber(c.proposicoes.coautoria) },
    { rotulo: 'Discursos em plenário', f: (c) => (c.discursos === null ? null : formatNumber(c.discursos)) },
    {
      rotulo: 'Bens declarados ao TSE',
      f: (c) => {
        const cand = c.candidaturas?.at(-1)
        if (cand?.bens) return `${formatBRL(cand.bens.total)} (${cand.eleicao})`
        return cand?.declarou_bens === false ? `declarou não ter (${cand.eleicao})` : null
      },
    },
    {
      rotulo: `Cota parlamentar em ${anoGasto}`,
      f: (c) => {
        const g = c.gastos.find((x) => x.ano === anoGasto)
        return g ? formatBRL(g.total) : null
      },
    },
  ]
  return (
    <section aria-labelledby="titulo-fatos" className="toy overflow-x-auto rounded-2xl bg-card">
      <h2 id="titulo-fatos" className="px-4 pt-4 font-display text-xl">
        Fatos lado a lado
      </h2>
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b-2 border-edge text-left text-muted">
            <th scope="col" className="px-3 py-2 font-medium sm:px-4">Fato</th>
            <th scope="col" className="px-2 py-2 text-right font-medium">{a.nome}</th>
            <th scope="col" className="px-3 py-2 text-right font-medium sm:px-4">{b.nome}</th>
          </tr>
        </thead>
        <tbody>
          {linhas.map(({ rotulo, f }) => (
            <tr key={rotulo} className="border-b border-line last:border-0">
              <th scope="row" className="px-3 py-2 text-left font-medium sm:px-4">{rotulo}</th>
              {[a, b].map((c, i) => {
                const v = f(c)
                return (
                  <td key={c.id} className={`py-2 text-right tabular-nums ${i ? 'px-3 sm:px-4' : 'px-2'}`}>
                    {v ?? (
                      <span className="hatch inline-block whitespace-nowrap rounded-full border-2 border-dashed border-muted/60 px-2 py-0.5 text-xs font-bold text-muted">
                        s/ dados
                      </span>
                    )}
                  </td>
                )
              })}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="px-4 pb-4 pt-2 text-xs text-muted">
        Nenhuma linha decide o duelo e nenhuma entra no score. Contagens só nos períodos em exercício; cada
        número tem a fonte na página da carta.
        {a.casa !== b.casa && ' Câmara e Senado medem presença de formas diferentes (veja na página da carta).'}
      </p>
    </section>
  )
}

function Comparison({ a, b }: { a?: Card; b?: Card }) {
  const { weights } = useWeights()
  // A rodada vale para o par atual de cartas; trocar uma carta zera a rodada.
  const pair = `${a?.id}:${b?.id}`
  const [rodada, setRodada] = useState<{ pair: string; area: AreaKey } | null>(null)
  const area = rodada?.pair === pair ? rodada.area : null

  const destaquesA = new Set<AreaKey>()
  const destaquesB = new Set<AreaKey>()
  if (a && b) {
    for (const { key } of AREAS) {
      if (area && key !== area) continue
      const va = valor(a, key)
      const vb = valor(b, key)
      if (va === null || vb === null || va === vb) continue
      ;(va > vb ? destaquesA : destaquesB).add(key)
    }
  }

  const duel = <Duelo a={a} b={b} destaquesA={destaquesA} destaquesB={destaquesB} />
  if (!a || !b) return duel

  const sortear = () => {
    const outras = AREAS.filter(({ key }) => key !== area)
    setRodada({ pair, area: outras[Math.floor(Math.random() * outras.length)].key })
  }

  const rows = [
    ...AREAS.map(({ key, label }) => ({ key, label, va: valor(a, key), vb: valor(b, key) })),
    { key: 'geral', label: 'Score geral', va: overallScore(a, weights), vb: overallScore(b, weights) },
  ]

  return (
    <>
      <section aria-labelledby="titulo-rodada" className="toy space-y-3 rounded-2xl bg-card p-4">
        <h2 id="titulo-rodada" className="font-display text-xl">
          Escolha um atributo
        </h2>
        <div className="flex flex-wrap gap-2">
          {AREAS.map(({ key, short, cor }) => (
            <button
              key={key}
              type="button"
              aria-pressed={area === key}
              onClick={() => setRodada({ pair, area: key })}
              className={`btn py-1.5 text-sm text-edge ${area === key ? '-translate-y-0.5 ring-4 ring-white/40' : ''}`}
              style={{ backgroundColor: cor }}
            >
              <AreaIcon area={key} />
              {short}
            </button>
          ))}
          <button type="button" onClick={sortear} className="btn bg-grape py-1.5 text-sm text-white">
            <Dices aria-hidden="true" className="size-4" />
            Sortear
          </button>
        </div>
        <div aria-live="polite">{area && <RoundResult key={area} a={a} b={b} area={area} />}</div>
      </section>

      {duel}

      <section aria-labelledby="titulo-diferencas" className="toy overflow-x-auto rounded-2xl bg-card">
        <h2 id="titulo-diferencas" className="px-4 pt-4 font-display text-xl">
          Todas as áreas lado a lado
        </h2>
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b-2 border-edge text-left text-muted">
              <th scope="col" className="px-3 py-2 sm:px-4 font-medium">Área</th>
              <th scope="col" className="px-2 py-2 text-right font-medium">{a.nome}</th>
              <th scope="col" className="px-2 py-2 text-right font-medium">{b.nome}</th>
              <th scope="col" className="px-3 py-2 sm:px-4 text-right font-medium">Diferença</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(({ key, label, va, vb }) => (
              <tr key={key} className={`border-b border-line last:border-0 ${key === 'geral' ? 'font-bold' : ''}`}>
                <th scope="row" className="px-3 py-2 sm:px-4 text-left font-medium">{label}</th>
                <Cell v={va} bigger={va !== null && vb !== null && va > vb} />
                <Cell v={vb} bigger={va !== null && vb !== null && vb > va} />
                <td className="px-3 py-2 sm:px-4 text-right tabular-nums">
                  {va === null || vb === null ? (
                    <span className="text-xs text-muted">não comparável</span>
                  ) : (
                    Math.abs(va - vb)
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="px-4 pb-4 pt-2 text-xs text-muted">
          Áreas com dados insuficientes em qualquer um dos lados não são comparadas.
        </p>
      </section>
    </>
  )
}

function Cell({ v, bigger }: { v: number | null; bigger: boolean }) {
  if (v === null) {
    return (
      <td className="px-2 py-2 text-right">
        <span className="hatch inline-block whitespace-nowrap rounded-full border-2 border-dashed border-muted/60 px-2 py-0.5 text-xs font-bold text-muted">
          s/ dados
        </span>
      </td>
    )
  }
  return (
    <td className={`px-2 py-2 text-right tabular-nums ${bigger ? 'font-black' : ''}`}>
      {bigger && <span aria-hidden="true">★ </span>}
      {v}
      {bigger && <span className="sr-only"> (maior)</span>}
    </td>
  )
}

/** Carta escolhida vira de frente (a key reinicia a animação ao trocar); vazio mostra o verso. */
function Slot({ card, destaques, label }: { card?: Card; destaques: Set<AreaKey>; label: string }) {
  if (!card) return <CardBack label={label} />
  return (
    <div key={card.id} className="w-full max-w-sm animate-flip-in">
      <TrumpCard card={card} destaques={destaques} />
    </div>
  )
}

function VsBadge() {
  return (
    <div
      aria-hidden="true"
      className="toy grid size-20 animate-wobble place-items-center rounded-full bg-sun text-edge font-display text-3xl"
    >
      VS
    </div>
  )
}

/** Resultado de uma rodada. Área sem dados suficientes em um dos lados não tem vencedor. */
function RoundResult({ a, b, area }: { a: Card; b: Card; area: AreaKey }) {
  const va = valor(a, area)
  const vb = valor(b, area)
  const nome = AREA_LABEL[area]

  let mensagem: string
  if (va === null || vb === null) {
    const semDados = [va === null && a.nome, vb === null && b.nome].filter(Boolean).join(' e ')
    mensagem = `Rodada sem vencedor: ${semDados} não ${va === null && vb === null ? 'têm' : 'tem'} dados suficientes em ${nome}.`
  } else if (va === vb) {
    mensagem = `Empate em ${nome}!`
  } else {
    mensagem = `${va > vb ? a.nome : b.nome} leva a rodada de ${nome}!`
  }

  return (
    <div className="animate-pop rounded-xl border-2 border-dashed border-edge bg-paper p-3 text-center">
      <p className="font-display text-3xl tabular-nums">
        <Placar v={va} /> <span className="text-muted">x</span> <Placar v={vb} />
      </p>
      <p className="mt-1 font-extrabold">{mensagem}</p>
    </div>
  )
}

function Placar({ v }: { v: number | null }) {
  if (v === null) {
    return (
      <span className="hatch inline-block whitespace-nowrap rounded-lg border-2 border-dashed border-muted/60 px-2 text-base text-muted">
        s/ dados
      </span>
    )
  }
  return <span>{v}</span>
}
