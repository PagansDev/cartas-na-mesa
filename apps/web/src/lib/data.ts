// Única porta de entrada dos dados. Na prova de conceito vem do mock; depois passa a ler
// os JSONs gerados pelo ETL em data/cards/ sem mudar quem consome.

import { MOCK_CARDS } from '../mocks/cards.ts'
import type { Card } from '../types.ts'

export const IS_MOCK = true

export function getCards(): Card[] {
  return MOCK_CARDS
}

export function getCard(id: string): Card | undefined {
  return MOCK_CARDS.find((c) => c.id === id)
}
