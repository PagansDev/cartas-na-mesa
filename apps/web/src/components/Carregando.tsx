import { Component, Suspense } from 'react'
import type { ReactNode } from 'react'
import { CardBack } from './CardBack.tsx'

/** Verso da carta enquanto o JSON chega. */
export function Embaralhando({ texto = 'Embaralhando as cartas…' }: { texto?: string }) {
  return (
    <div role="status" className="grid justify-items-center gap-3 py-10 text-center">
      <div className="w-40 -rotate-3">
        <CardBack label="carregando" />
      </div>
      <p className="font-display text-xl">{texto}</p>
    </div>
  )
}

interface ErroState {
  erro: Error | null
}

/** Falha de rede ao buscar os dados: mostra o erro e deixa tentar de novo. */
class LimiteDeErro extends Component<{ children: ReactNode }, ErroState> {
  state: ErroState = { erro: null }

  static getDerivedStateFromError(erro: Error): ErroState {
    return { erro }
  }

  render() {
    if (!this.state.erro) return this.props.children
    return (
      <div role="alert" className="toy mx-auto max-w-lg space-y-3 rounded-2xl bg-card p-6 text-center">
        <p className="font-display text-2xl">As cartas caíram da mesa</p>
        <p className="text-sm font-semibold text-muted">{this.state.erro.message}</p>
        <button type="button" onClick={() => this.setState({ erro: null })} className="btn bg-sun text-edge">
          Tentar de novo
        </button>
      </div>
    )
  }
}

export function Carregando({ children, fallback }: { children: ReactNode; fallback?: ReactNode }) {
  return (
    <LimiteDeErro>
      <Suspense fallback={fallback ?? <Embaralhando />}>{children}</Suspense>
    </LimiteDeErro>
  )
}
