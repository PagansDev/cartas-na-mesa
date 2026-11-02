import { formatDate, hostOf } from '../lib/format.ts'
import type { Fonte } from '../types.ts'

/** Link para a fonte oficial + data de coleta. Nenhum número aparece sem isso (princípio 1). */
export function SourceLink({ fonte, label = 'Fonte' }: { fonte: Fonte; label?: string }) {
  return (
    <span className="text-xs text-muted">
      <a href={fonte.source_url} target="_blank" rel="noreferrer" className="font-medium text-accent underline underline-offset-2">
        {label}: {hostOf(fonte.source_url)}
        <span className="sr-only"> (abre em nova aba)</span>
      </a>{' '}
      · coletado em {formatDate(fonte.fetched_at)}
    </span>
  )
}
