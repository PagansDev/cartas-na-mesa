import type { Area, AreaKey } from '../types.ts'
import { AREAS } from './areas.ts'

export type Weights = Record<AreaKey, number>

/** Pesos padrão neutros: todas as áreas valem o mesmo (princípio 5). */
export const DEFAULT_WEIGHTS = Object.fromEntries(AREAS.map((a) => [a.key, 1])) as Weights

/**
 * Média ponderada só das áreas com dados suficientes. Área sem dados fica de fora,
 * não entra como zero (princípio 6). Sem nenhuma área elegível, devolve null.
 */
export function overallScore(card: { areas: Area[] }, weights: Weights): number | null {
  let sum = 0
  let weightSum = 0
  for (const area of card.areas) {
    if (!area.suficiencia_dados || area.valor === null) continue
    const w = weights[area.area] ?? 0
    sum += w * area.valor
    weightSum += w
  }
  return weightSum > 0 ? Math.round(sum / weightSum) : null
}

export function sufficientAreaCount(card: { areas: Area[] }): number {
  return card.areas.filter((a) => a.suficiencia_dados).length
}

/** Lista vazia: as notas ainda não foram calculadas (Etapa 5), o que não é falta de dados. */
export function notasPendentes(card: { areas: Area[] }): boolean {
  return card.areas.length === 0
}

export function isDefaultWeights(weights: Weights): boolean {
  return AREAS.every((a) => weights[a.key] === DEFAULT_WEIGHTS[a.key])
}
