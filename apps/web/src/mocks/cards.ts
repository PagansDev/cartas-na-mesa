// Dados FICTÍCIOS para a prova de conceito do frontend. Nomes, partidos e números são inventados.
// Partidos reais não são usados de propósito: número falso ao lado de sigla real pode ser lido
// como dado verdadeiro. Gerado de forma determinística (seed fixa) para a UI não mudar a cada reload.

import { AREAS, SUBINDICADORES } from '../lib/areas.ts'
import type { Area, AreaKey, Card, Casa, Condenacao, Evento, SubindicadorKey } from '../types.ts'

const FETCHED_AT = '2026-11-01T06:00:00Z'
const MOCK_SOURCE = 'https://example.org/mock'

function mulberry32(seed: number) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

const rand = mulberry32(20261101)
const int = (min: number, max: number) => Math.floor(rand() * (max - min + 1)) + min
const pick = <T,>(items: readonly T[]): T => items[Math.floor(rand() * items.length)]

const FIRST = ['Ana', 'Bruno', 'Carla', 'Diego', 'Elisa', 'Fábio', 'Gabriela', 'Heitor', 'Isadora', 'Joaquim', 'Laís', 'Márcio', 'Nádia', 'Otávio', 'Priscila', 'Rogério', 'Sílvia', 'Tadeu', 'Úrsula', 'Valter', 'Wanda', 'Yuri', 'Zélia', 'Caio']
const LAST = ['Quaresma', 'Valadão', 'Brandino', 'Fontoura', 'Arantes', 'Toledo', 'Mesquita', 'Carvalhal', 'Prado', 'Junqueira', 'Bittencourt', 'Lacerda']
const PARTIDOS = ['ALFA', 'BETA', 'GAMA', 'DELTA', 'SIGMA', 'ÔMEGA']
const UFS = ['AC', 'AL', 'AM', 'AP', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 'MG', 'MS', 'MT', 'PA', 'PB', 'PE', 'PI', 'PR', 'RJ', 'RN', 'RO', 'RR', 'RS', 'SC', 'SE', 'SP', 'TO']

const TOPICOS: Record<AreaKey, string[]> = {
  educacao: ['ensino técnico', 'merenda escolar', 'formação de professores'],
  saude: ['atenção básica', 'saúde mental', 'medicamentos de alto custo'],
  seguranca: ['sistema prisional', 'guardas municipais', 'violência doméstica'],
  economia: ['simplificação tributária', 'microempresas', 'crédito rural'],
  meio_ambiente: ['saneamento', 'resíduos sólidos', 'recursos hídricos'],
  direitos_sociais: ['previdência', 'assistência social', 'pessoas com deficiência'],
  infraestrutura: ['rodovias federais', 'mobilidade urbana', 'energia elétrica'],
  transparencia: ['acesso à informação', 'compras públicas', 'controle interno'],
}

/** Data entre fev/2023 (início da legislatura 57) e out/2026, nunca depois da coleta. */
function date(): string {
  const year = int(2023, 2026)
  const month = int(year === 2023 ? 2 : 1, year === 2026 ? 10 : 12)
  return `${year}-${String(month).padStart(2, '0')}-${String(int(1, 28)).padStart(2, '0')}`
}

function eventos(chave: SubindicadorKey, area: AreaKey, casaSigla: string): Evento[] {
  return Array.from({ length: int(2, 4) }, () => {
    const topico = pick(TOPICOS[area])
    const data = date()
    // Proposição apresentada no mesmo ano do evento ou antes.
    const num = `${int(100, 5999)}/${int(2023, Number(data.slice(0, 4)))}`
    const descricao = {
      producao: `PL ${num}: dispõe sobre ${topico}`,
      avanco: `PL ${num} (${topico}) aprovado em comissão`,
      participacao: `Votação nominal em plenário sobre ${topico}: votou`,
      coerencia: `Discurso em plenário (${casaSigla}) classificado em ${topico}`,
    }[chave]
    return {
      data,
      descricao,
      source_url: `${MOCK_SOURCE}/${chave}/${num.replace('/', '-')}`,
      fetched_at: FETCHED_AT,
    }
  }).sort((a, b) => b.data.localeCompare(a.data))
}

function area(key: AreaKey, casaSigla: string, insuficiente: boolean): Area {
  if (insuficiente) {
    const props = int(0, 2)
    const vots = int(0, 4)
    return {
      area: key,
      valor: null,
      suficiencia_dados: false,
      motivo_insuficiencia: `${props} proposição(ões) e ${vots} votação(ões) na área. Mínimo: 3 proposições e 5 votações.`,
      subindicadores: [],
    }
  }
  const subindicadores = SUBINDICADORES.map((s) => ({
    chave: s.key,
    valor: int(5, 98),
    peso: s.peso,
    eventos: eventos(s.key, key, casaSigla),
  }))
  const valor = Math.round(subindicadores.reduce((acc, s) => acc + s.valor * s.peso, 0))
  return { area: key, valor, suficiencia_dados: true, motivo_insuficiencia: null, subindicadores }
}

const CONDENACAO_FICTICIA: Condenacao = {
  tribunal: 'Tribunal Fictício Regional',
  numero_processo: '0000000-00.0000.0.00.0000',
  data_transito: '2024-06-14',
  resumo: 'Exemplo fictício de condenação com trânsito em julgado, para testar a seção na interface.',
  url_decisao: `${MOCK_SOURCE}/decisao/0000000`,
}

function card(i: number): Card {
  const casa: Casa = i < 18 ? 'camara' : 'senado'
  const casaSigla = casa === 'camara' ? 'CD' : 'SF'
  const id_oficial = String(casa === 'camara' ? 900000 + i * 37 : 9000 + i * 11)
  // Perfis especiais para exercitar a UI: um sem nenhuma área suficiente, um com condenação.
  const semDados = i === 7
  const insuficientes = semDados ? 8 : int(0, 3)
  const insuf = new Set(
    AREAS.map((a) => a.key)
      .sort(() => rand() - 0.5)
      .slice(0, insuficientes),
  )
  const mediana = casa === 'camara' ? 412000 : 298000
  const sessoes = int(110, 180)

  return {
    id: `${casa}-${id_oficial}`,
    casa,
    id_oficial,
    nome: `${FIRST[i]} ${pick(LAST)}`,
    partido: pick(PARTIDOS),
    uf: pick(UFS),
    // Rostos gerados por IA (pessoas que não existem); Heitor fica sem foto para exercitar o fallback.
    foto_url: semDados ? null : `${import.meta.env.BASE_URL}mock/rostos/${String(i).padStart(2, '0')}.webp`,
    legislatura: 57,
    areas: AREAS.map((a) => area(a.key, casaSigla, insuf.has(a.key))),
    gastos: {
      ano: 2025,
      total: Math.round(mediana * (0.55 + rand() * 0.8)),
      mediana_casa: mediana,
      source_url: `${MOCK_SOURCE}/gastos/${id_oficial}`,
      fetched_at: FETCHED_AT,
    },
    presenca: semDados
      ? null
      : {
          sessoes,
          presentes: Math.round(sessoes * (0.68 + rand() * 0.31)),
          source_url: `${MOCK_SOURCE}/presenca/${id_oficial}`,
          fetched_at: FETCHED_AT,
        },
    condenacoes: i === 11 ? [CONDENACAO_FICTICIA] : [],
    metodologia_versao: '0.0-mock',
    atualizado_em: FETCHED_AT,
  }
}

export const MOCK_CARDS: Card[] = Array.from({ length: 24 }, (_, i) => card(i)).sort((a, b) =>
  a.nome.localeCompare(b.nome, 'pt-BR'),
)
