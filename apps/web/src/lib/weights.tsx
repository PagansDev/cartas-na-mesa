import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import type { AreaKey } from '../types.ts'
import { DEFAULT_WEIGHTS, isDefaultWeights } from './score.ts'
import type { Weights } from './score.ts'

const STORAGE_KEY = 'cartas-na-mesa:pesos'

interface WeightsContextValue {
  weights: Weights
  isDefault: boolean
  setWeight: (area: AreaKey, value: number) => void
  reset: () => void
}

const WeightsContext = createContext<WeightsContextValue | null>(null)

function loadWeights(): Weights {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return DEFAULT_WEIGHTS
    return { ...DEFAULT_WEIGHTS, ...(JSON.parse(raw) as Partial<Weights>) }
  } catch {
    return DEFAULT_WEIGHTS
  }
}

export function WeightsProvider({ children }: { children: ReactNode }) {
  const [weights, setWeights] = useState<Weights>(loadWeights)

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(weights))
    } catch {
      // Sem storage (aba privada, bloqueio): os pesos só não persistem.
    }
  }, [weights])

  const setWeight = useCallback((area: AreaKey, value: number) => {
    setWeights((w) => ({ ...w, [area]: value }))
  }, [])
  const reset = useCallback(() => setWeights(DEFAULT_WEIGHTS), [])

  const value = useMemo(
    () => ({ weights, isDefault: isDefaultWeights(weights), setWeight, reset }),
    [weights, setWeight, reset],
  )
  return <WeightsContext value={value}>{children}</WeightsContext>
}

export function useWeights(): WeightsContextValue {
  const ctx = useContext(WeightsContext)
  if (!ctx) throw new Error('useWeights must be used inside <WeightsProvider>')
  return ctx
}
