import { useRef } from 'react'
import type { PointerEvent, ReactNode } from 'react'

/**
 * Inclinação 3D + reflexo que acompanha o mouse. Só reage a mouse (no toque
 * atrapalharia a rolagem) e o CSS desliga tudo com prefers-reduced-motion.
 */
export function HoloFrame({ children, className = '' }: { children: ReactNode; className?: string }) {
  const ref = useRef<HTMLDivElement>(null)

  const onMove = (e: PointerEvent<HTMLDivElement>) => {
    const el = ref.current
    if (!el || e.pointerType !== 'mouse') return
    const r = el.getBoundingClientRect()
    const x = (e.clientX - r.left) / r.width
    const y = (e.clientY - r.top) / r.height
    el.style.setProperty('--mx', `${x * 100}%`)
    el.style.setProperty('--my', `${y * 100}%`)
    el.style.setProperty('--rx', `${(0.5 - y) * 12}deg`)
    el.style.setProperty('--ry', `${(x - 0.5) * 14}deg`)
    el.dataset.active = 'true'
  }

  const onLeave = () => {
    const el = ref.current
    if (!el) return
    el.style.setProperty('--rx', '0deg')
    el.style.setProperty('--ry', '0deg')
    el.dataset.active = 'false'
  }

  return (
    <div ref={ref} onPointerMove={onMove} onPointerLeave={onLeave} className={`holo ${className}`}>
      {children}
      <div aria-hidden="true" className="holo-shine" />
    </div>
  )
}
