import type { ReactNode } from 'react'

interface AreaBarProps {
  label: string
  valor: number | null
  /** Cor fixa da área (identifica a área, não a qualidade da nota). */
  cor: string
  icon?: ReactNode
  /** Marca a área com valor maior na comparação. */
  destaque?: boolean
  /** Quando presente, a linha vira botão que abre o detalhamento da área. */
  onClick?: () => void
  /** Texto quando não há nota: "dados insuficientes" ou, antes da Etapa 5, "em cálculo". */
  vazio?: string
}

const ROW =
  'grid w-full grid-cols-[1.75rem_minmax(0,5.75rem)_1fr_2.4rem] items-center gap-2 text-left text-sm'

export function AreaBar({ label, valor, cor, icon, destaque = false, onClick, vazio = 'dados insuficientes' }: AreaBarProps) {
  const content =
    valor === null ? (
      <>
        <span className="grid size-7 place-items-center rounded-full border-2 border-dashed border-muted/60 bg-card text-muted">
          {icon}
        </span>
        <span className="truncate font-semibold text-muted">{label}</span>
        <span className="hatch flex h-5 items-center overflow-hidden whitespace-nowrap rounded-full border-2 border-dashed border-muted/60 px-2 text-[0.65rem] font-extrabold text-muted">
          {vazio}
        </span>
        <span className="text-center font-display text-muted" aria-hidden="true">
          –
        </span>
      </>
    ) : (
      <>
        <span
          className={`grid size-7 place-items-center rounded-full border-2 border-edge text-edge ${destaque ? 'animate-wobble' : ''}`}
          style={{ backgroundColor: cor }}
        >
          {icon}
        </span>
        <span className={`truncate ${destaque ? 'font-black' : 'font-bold'}`}>{label}</span>
        <div
          role="meter"
          aria-label={label}
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={valor}
          className="h-5 overflow-hidden rounded-full border-2 border-edge bg-track"
        >
          <div
            className="h-full rounded-full border-r-2 border-edge"
            style={{ width: `${valor}%`, backgroundColor: cor }}
          />
        </div>
        <span
          className={`text-center font-display text-base tabular-nums ${destaque ? 'toy-sm rounded-lg bg-sun text-edge' : ''}`}
        >
          {valor}
        </span>
      </>
    )

  if (!onClick) return <div className={ROW}>{content}</div>
  return (
    <button
      type="button"
      onClick={onClick}
      aria-label={`${label}: ${valor ?? vazio}. Ver de onde vem`}
      className={`${ROW} cursor-pointer rounded-xl px-1 py-0.5 transition-transform hover:scale-[1.03] hover:bg-accent-soft`}
    >
      {content}
    </button>
  )
}
