import { Link } from 'react-router'
import { CardBack } from '../components/CardBack.tsx'

export function NotFound() {
  return (
    <div className="grid justify-items-center gap-4 py-8 text-center">
      <div className="w-48 -rotate-6">
        <CardBack label="404" />
      </div>
      <h1 className="font-display text-3xl">Essa carta não está no baralho</h1>
      <p className="font-semibold text-muted">O endereço não corresponde a nenhum parlamentar ou página.</p>
      <Link to="/" className="btn bg-sun text-edge text-lg">
        Voltar para a mesa
      </Link>
    </div>
  )
}
