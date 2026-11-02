import { SlidersHorizontal } from 'lucide-react'
import { AREAS } from '../lib/areas.ts'
import { useWeights } from '../lib/weights.tsx'
import { AreaIcon } from './AreaIcon.tsx'

export function WeightsPanel() {
  const { weights, isDefault, setWeight, reset } = useWeights()

  return (
    <details className="toy rounded-2xl bg-card">
      <summary className="flex cursor-pointer select-none items-center gap-2 px-4 py-3 font-display text-lg">
        <SlidersHorizontal aria-hidden="true" className="size-5" />
        Suas regras: quanto vale cada área?
        {!isDefault && (
          <span className="toy-sm rotate-3 rounded-md bg-sun text-edge px-1.5 py-0.5 font-sans text-xs font-black">
            personalizado
          </span>
        )}
      </summary>
      <div className="border-t-2 border-dashed border-line px-4 py-3">
        <p className="mb-3 text-sm text-muted">
          Por padrão todas as áreas valem o mesmo. Peso 0 tira a área do score. As notas de cada área
          não mudam, só a média.
        </p>
        <div className="grid gap-x-6 gap-y-3 sm:grid-cols-2">
          {AREAS.map(({ key, label, cor }) => (
            <label key={key} className="grid grid-cols-[1fr_auto] items-center gap-x-3 text-sm">
              <span className="flex items-center gap-2 font-bold">
                <span className="grid size-6 place-items-center rounded-full border-2 border-edge text-edge" style={{ backgroundColor: cor }}>
                  <AreaIcon area={key} className="size-3.5" />
                </span>
                {label}
              </span>
              <output className="toy-sm grid size-7 place-items-center rounded-lg bg-sun text-edge font-display tabular-nums">
                {weights[key]}
              </output>
              <input
                type="range"
                min={0}
                max={5}
                step={1}
                value={weights[key]}
                onChange={(e) => setWeight(key, Number(e.target.value))}
                className="col-span-2 mt-1 accent-accent"
              />
            </label>
          ))}
        </div>
        <button
          type="button"
          onClick={reset}
          disabled={isDefault}
          className="btn mt-4 bg-card text-sm"
        >
          Restaurar pesos iguais
        </button>
      </div>
    </details>
  )
}
