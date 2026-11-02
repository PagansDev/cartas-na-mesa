// Única porta de entrada dos dados. Lê os JSONs do ETL publicados em /dados/; num clone sem
// coleta (nenhuma legislatura gerada) cai nos mocks, e o aviso "de mentirinha" aparece.

import { MOCK_CARDS, MOCK_RESUMOS } from '../mocks/cards.ts'
import type { Card, Casa, Detalhe, Resumo, Votacoes } from '../types.ts'

export const LEGISLATURAS: number[] = __LEGISLATURAS__
export const IS_MOCK = LEGISLATURAS.length === 0
export const LEGISLATURA = LEGISLATURAS.at(-1) ?? 57

const BASE = `${import.meta.env.BASE_URL}dados/${LEGISLATURA}/`
const ID_VALIDO = /^(camara|senado)-\d+$/

// Uma promessa por arquivo: o `use()` do React exige a mesma promessa a cada render.
const cache = new Map<string, Promise<unknown>>()

function carregar<T>(chave: string, criar: () => Promise<T>): Promise<T> {
  let p = cache.get(chave) as Promise<T> | undefined
  if (!p) {
    p = criar()
    // Falha de rede não fica em cache: tentar de novo busca outra vez.
    p.catch(() => cache.delete(chave))
    cache.set(chave, p)
  }
  return p
}

async function json<T>(arquivo: string): Promise<T | null> {
  const r = await fetch(BASE + arquivo)
  if (r.status === 404) return null
  if (!r.ok) throw new Error(`Falha ao carregar ${arquivo}: HTTP ${r.status}`)
  // Hospedagens de SPA costumam responder arquivo inexistente com o index.html e status 200.
  if (!r.headers.get('content-type')?.includes('json')) return null
  return (await r.json()) as T
}

type ItemIndice = Omit<Resumo, 'areas'> & Partial<Pick<Resumo, 'areas'>>

export function carregarIndice(): Promise<Resumo[]> {
  if (IS_MOCK) return carregar('mock:indice', async () => MOCK_RESUMOS)
  // O ETL ordena por código de caractere (maiúsculas antes); aqui vale a ordem do português.
  return carregar('index.json', async () =>
    ((await json<ItemIndice[]>('index.json')) ?? [])
      .map((i) => ({ ...i, areas: i.areas ?? [] }))
      .sort((x, y) => x.nome.localeCompare(y.nome, 'pt-BR')),
  )
}

export function carregarCarta(id: string): Promise<Card | null> {
  if (IS_MOCK) return carregar(`mock:${id}`, async () => MOCK_CARDS.find((c) => c.id === id) ?? null)
  if (!ID_VALIDO.test(id)) return carregar('invalido', async () => null)
  return carregar(`${id}.json`, () => json<Card>(`${id}.json`))
}

/** Proposições, votos e discursos. Nos mocks não existe: as listas ficam escondidas. */
export function carregarDetalhe(id: string): Promise<Detalhe | null> {
  if (IS_MOCK || !ID_VALIDO.test(id)) return carregar('invalido', async () => null)
  return carregar(`detalhe/${id}.json`, () => json<Detalhe>(`detalhe/${id}.json`))
}

export function carregarVotacoes(casa: Casa): Promise<Votacoes | null> {
  if (IS_MOCK) return carregar('invalido', async () => null)
  return carregar(`votacoes-${casa}.json`, () => json<Votacoes>(`votacoes-${casa}.json`))
}
