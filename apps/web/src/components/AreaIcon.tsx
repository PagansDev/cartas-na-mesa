import { BookOpen, Coins, Construction, Eye, HandHeart, HeartPulse, Leaf, Shield } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import type { AreaKey } from '../types.ts'

const ICONS: Record<AreaKey, LucideIcon> = {
  educacao: BookOpen,
  saude: HeartPulse,
  seguranca: Shield,
  economia: Coins,
  meio_ambiente: Leaf,
  direitos_sociais: HandHeart,
  infraestrutura: Construction,
  transparencia: Eye,
}

export function AreaIcon({ area, className = 'size-4' }: { area: AreaKey; className?: string }) {
  const Icon = ICONS[area]
  return <Icon aria-hidden="true" className={className} strokeWidth={2} />
}
