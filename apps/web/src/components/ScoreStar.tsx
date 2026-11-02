import { useId } from 'react'

/** Estrela de 12 pontas em volta do score geral, como um selo colado na carta. */
const BURST = Array.from({ length: 24 }, (_, i) => {
  const r = i % 2 === 0 ? 48 : 39
  const a = (Math.PI * i) / 12 - Math.PI / 2
  return `${(50 + r * Math.cos(a)).toFixed(1)},${(50 + r * Math.sin(a)).toFixed(1)}`
}).join(' ')

interface ScoreStarProps {
  score: number | null
  size?: 'sm' | 'md'
  /** Sem score porque as notas ainda não foram calculadas, não por falta de dados. */
  pendente?: boolean
}

export function ScoreStar({ score, size = 'md', pendente = false }: ScoreStarProps) {
  const dims = size === 'sm' ? 'size-14' : 'size-20'
  const semDados = score === null
  const hatchId = `hatch-${useId().replace(/[^a-zA-Z0-9]/g, '')}`
  return (
    <div className={`relative grid shrink-0 place-items-center ${dims}`}>
      <svg viewBox="0 0 100 100" aria-hidden="true" className={`absolute inset-0 size-full ${semDados ? 'drop-shadow-[0_3px_0_var(--color-edge)]' : '[filter:drop-shadow(0_3px_0_var(--color-edge))_drop-shadow(0_0_10px_rgb(255_210_63/0.45))]'}`}>
        {semDados && (
          <defs>
            <pattern id={hatchId} width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
              <rect width="10" height="10" fill="#1c1730" />
              <rect width="5" height="10" fill="#3a3158" />
            </pattern>
          </defs>
        )}
        <polygon
          points={BURST}
          fill={semDados ? `url(#${hatchId})` : 'var(--color-sun)'}
          stroke="var(--color-edge)"
          strokeWidth="4"
          strokeLinejoin="round"
        />
      </svg>
      {semDados ? (
        <span className="relative text-center text-[0.55rem] font-black uppercase leading-tight">
          {pendente ? 'em' : 'sem'}
          <br />
          {pendente ? 'cálculo' : 'dados'}
        </span>
      ) : (
        <span className={`relative font-display leading-none text-edge tabular-nums ${size === 'sm' ? 'text-xl' : 'text-3xl'}`}>
          {score}
        </span>
      )}
    </div>
  )
}
