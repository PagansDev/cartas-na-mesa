// Formato do JSON por parlamentar em data/cards/. Espelha o modelo de dados do HANDSOFF.

export type Casa = 'camara' | 'senado'

export type AreaKey =
  | 'educacao'
  | 'saude'
  | 'seguranca'
  | 'economia'
  | 'meio_ambiente'
  | 'direitos_sociais'
  | 'infraestrutura'
  | 'transparencia'

export type SubindicadorKey = 'producao' | 'avanco' | 'participacao' | 'coerencia'

/** Todo dado exibido carrega fonte e data de coleta (princípio 1). */
export interface Fonte {
  source_url: string
  fetched_at: string
}

export interface Evento extends Fonte {
  data: string
  descricao: string
}

export interface Subindicador {
  chave: SubindicadorKey
  valor: number
  peso: number
  eventos: Evento[]
}

export interface Area {
  area: AreaKey
  /** null quando não há dados suficientes (princípio 6): nunca 0. */
  valor: number | null
  suficiencia_dados: boolean
  motivo_insuficiencia: string | null
  subindicadores: Subindicador[]
}

export interface Gastos extends Fonte {
  ano: number
  total: number
  mediana_casa: number
}

export interface Presenca extends Fonte {
  sessoes: number
  presentes: number
}

/** Só condenações com trânsito em julgado ou inelegibilidade registrada (princípio 2). */
export interface Condenacao {
  tribunal: string
  numero_processo: string
  data_transito: string
  resumo: string
  url_decisao: string
}

export interface Card {
  id: string
  casa: Casa
  id_oficial: string
  nome: string
  partido: string
  uf: string
  foto_url: string | null
  legislatura: number
  areas: Area[]
  gastos: Gastos | null
  presenca: Presenca | null
  condenacoes: Condenacao[]
  metodologia_versao: string
  atualizado_em: string
}
