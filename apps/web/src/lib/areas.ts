import type { AreaKey, Casa, SubindicadorKey } from '../types.ts'

/**
 * `short` é usado na carta, onde o espaço é pequeno. `cor` identifica a área (como o "tipo" de
 * um card game) e é fixa: não muda com a nota e evita vermelho/azul puros, ligados a partidos.
 */
export const AREAS: { key: AreaKey; label: string; short: string; cor: string }[] = [
  { key: 'educacao', label: 'Educação', short: 'Educação', cor: '#ffc93c' },
  { key: 'saude', label: 'Saúde', short: 'Saúde', cor: '#ff9ebb' },
  { key: 'seguranca', label: 'Segurança Pública', short: 'Segurança', cor: '#b9a2ff' },
  { key: 'economia', label: 'Economia e Tributação', short: 'Economia', cor: '#ffa45c' },
  { key: 'meio_ambiente', label: 'Meio Ambiente', short: 'Ambiente', cor: '#6fdc9f' },
  { key: 'direitos_sociais', label: 'Direitos Sociais', short: 'Dir. Sociais', cor: '#f39ae6' },
  { key: 'infraestrutura', label: 'Infraestrutura', short: 'Infraestrutura', cor: '#d9b48a' },
  { key: 'transparencia', label: 'Transparência e Gestão', short: 'Transparência', cor: '#5fd8cc' },
]

export const AREA_LABEL = Object.fromEntries(AREAS.map((a) => [a.key, a.label])) as Record<
  AreaKey,
  string
>

export const AREA_COR = Object.fromEntries(AREAS.map((a) => [a.key, a.cor])) as Record<AreaKey, string>

export const SUBINDICADORES: { key: SubindicadorKey; label: string; peso: number }[] = [
  { key: 'producao', label: 'Produção relevante', peso: 0.25 },
  { key: 'avanco', label: 'Avanço', peso: 0.2 },
  { key: 'participacao', label: 'Participação em votações', peso: 0.2 },
  { key: 'coerencia', label: 'Coerência discurso × prática', peso: 0.35 },
]

export const SUBINDICADOR_LABEL = Object.fromEntries(
  SUBINDICADORES.map((s) => [s.key, s.label]),
) as Record<SubindicadorKey, string>

export const CASA_LABEL: Record<Casa, string> = {
  camara: 'Câmara',
  senado: 'Senado',
}
