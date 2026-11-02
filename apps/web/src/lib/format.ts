const brl = new Intl.NumberFormat('pt-BR', {
  style: 'currency',
  currency: 'BRL',
  maximumFractionDigits: 0,
})
const pct = new Intl.NumberFormat('pt-BR', { style: 'percent', maximumFractionDigits: 0 })
const date = new Intl.DateTimeFormat('pt-BR', { timeZone: 'UTC' })

const num = new Intl.NumberFormat('pt-BR')

export const formatBRL = (value: number) => brl.format(value)
export const formatNumber = (value: number) => num.format(value)
export const formatPercent = (ratio: number) => pct.format(ratio)

/** Datas chegam como 'AAAA-MM-DD' (ou ISO completo) e são exibidas como dd/mm/aaaa. */
export const formatDate = (iso: string) => date.format(new Date(iso.slice(0, 10)))

export function hostOf(url: string): string {
  try {
    return new URL(url).host
  } catch {
    return url
  }
}

export function initials(name: string): string {
  const parts = name.split(/\s+/).filter(Boolean)
  return ((parts[0]?.[0] ?? '') + (parts.at(-1)?.[0] ?? '')).toUpperCase()
}

/** Troca `{id}` (ou qualquer `{campo}`) de um modelo de URL oficial pelo valor. */
export const fillUrl = (modelo: string, valor: string) => modelo.replace(/\{[a-z_]+\}/, encodeURIComponent(valor))
