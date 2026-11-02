/** Verso da carta: ocupa o lugar de uma carta ainda não escolhida. */
export function CardBack({ label }: { label: string }) {
  return (
    <div className="card-frame toy w-full max-w-sm rounded-[1.4rem] p-2">
      <div className="card-back grid aspect-[63/88] place-items-center rounded-[1rem] border-2 border-edge p-6 text-center">
        <div className="space-y-3">
          <div className="toy mx-auto grid size-24 animate-wobble place-items-center rounded-full bg-sun text-edge font-display text-5xl">
            ?
          </div>
          <p className="font-display text-2xl text-white [text-shadow:2px_2px_0_var(--color-edge)]">
            Cartas na Mesa
          </p>
          <p className="toy-sm inline-block rounded-full bg-card px-3 py-1 text-sm font-bold">{label}</p>
        </div>
      </div>
    </div>
  )
}
