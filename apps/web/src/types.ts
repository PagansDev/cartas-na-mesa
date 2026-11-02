// Formato dos JSONs em data/cards/{legislatura}/. Espelha packages/etl/src/etl/models.py.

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

export interface Periodo {
  inicio: string
  fim: string
}

export interface Mandato {
  legislatura: number
  inicio: string
  fim: string
  situacao: string | null
  condicao_eleitoral: string | null
  periodos_exercicio: Periodo[]
}

/** Propostas de norma (PEC, PLP, PL, PDL, PRC/PRS) e, à parte, os demais tipos. */
export interface ResumoProposicoes {
  autoria_principal: number
  coautoria: number
  por_tipo_principal: Record<string, number>
  outras_autoria_principal: number
  outras_coautoria: number
}

/** Votações nominais em plenário no ano, durante os períodos em exercício. */
export interface VotacoesAno {
  ano: number
  nominais_em_exercicio: number
  votou: number
}

export interface PresencaAno extends Fonte {
  /** Câmara: lista de presença das sessões. Senado: sessões com votação nominal. */
  base: 'lista_presenca' | 'votacoes_nominais'
  ano: number
  sessoes: number
  sessoes_sem_lista: number
  presentes: number
  dias_com_sessao: number
  dias_presente: number
}

export interface GastoAno extends Fonte {
  ano: number
  total: number
  mediana_casa: number
  parlamentares_na_mediana: number
}

/** Bens declarados ao TSE no registro da candidatura: valor declarado, não de mercado. */
export interface BensDeclarados extends Fonte {
  total: number
  quantidade: number
  por_tipo: Record<string, number>
}

export interface Candidatura extends Fonte {
  eleicao: number
  descricao_eleicao: string
  cargo: string
  uf: string
  numero: string
  nome_urna: string
  partido: string
  /** Detalhe do registro (DEFERIDO, INDEFERIDO...). Não é lido como inelegibilidade. */
  situacao: string | null
  resultado: string | null
  cruzamento: 'cpf' | 'nome_nascimento'
  /** Resposta do candidato no registro: false = declarou não ter bens. null = não informado. */
  declarou_bens: boolean | null
  /** null: nenhum bem na base do TSE para esta candidatura (não quer dizer patrimônio zero). */
  bens: BensDeclarados | null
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
  perfil: Fonte
  mandato: Mandato
  proposicoes: ResumoProposicoes
  votacoes: VotacoesAno[]
  presenca: PresencaAno[]
  /** null = não coletado (a API falhou), diferente de 0 discursos. */
  discursos: number | null
  gastos: GastoAno[]
  /** null/ausente: TSE não cruzado neste build. Vazio: cruzado, nenhuma candidatura encontrada. */
  candidaturas?: Candidatura[] | null
  /** Vazio = notas ainda não calculadas (Etapa 5), diferente de "dados insuficientes". */
  areas: Area[]
  /** Curadoria manual. Ausente = curadoria ainda não feita, não "nenhuma condenação". */
  condenacoes?: Condenacao[]
  metodologia_versao: string
  atualizado_em: string
}

/** Item de `index.json`, mais as notas por área quando existirem. */
export interface Resumo {
  id: string
  casa: Casa
  nome: string
  partido: string
  uf: string
  foto_url: string | null
  em_exercicio: boolean
  areas: Area[]
}

export interface Proposicao {
  id_oficial: string
  sigla_tipo: string
  numero: string
  ano: string
  ementa: string
  data_apresentacao: string | null
  autor_principal: boolean
  temas: string[]
  situacao: string | null
}

export interface OutrasProposicoes {
  sigla_tipo: string
  descricao: string
  autoria_principal: number
  coautoria: number
}

export interface Discurso extends Fonte {
  data: string
  tipo: string | null
  fase: string | null
  trecho: string
}

/** Listas longas, carregadas só quando o leitor abre a seção. */
export interface Detalhe {
  id: string
  fetched_at: string
  /** Modelo da URL oficial de cada proposição: troque `{id}` pelo `id_oficial`. */
  proposicao_url: string
  proposicoes: Proposicao[]
  outras_proposicoes: OutrasProposicoes[]
  outras_proposicoes_fontes: string[]
  /** [id da votação, voto]. Descrição e fonte ficam em `votacoes-{casa}.json`. */
  votos: [string, string][]
  discursos: Discurso[] | null
}

export interface Votacao {
  data: string
  descricao: string
  source_url: string | null
}

export interface Votacoes extends Fonte {
  /** `source_url` é o modelo da URL de cada votação (`{id}`), a menos que o item traga a sua. */
  itens: Record<string, Votacao>
}
