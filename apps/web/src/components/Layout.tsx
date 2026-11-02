import { NavLink, Outlet, useLocation } from 'react-router'
import { IS_MOCK, LEGISLATURA } from '../lib/data.ts'
import { Carregando } from './Carregando.tsx'

const NAV = [
  { to: '/', label: 'Início', end: true },
  { to: '/comparar', label: 'Comparar', end: false },
  { to: '/metodologia', label: 'Metodologia', end: false },
]

export function Layout() {
  const { pathname } = useLocation()
  return (
    <div className="flex min-h-dvh flex-col">
      <a
        href="#conteudo"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:rounded focus:bg-card focus:px-3 focus:py-2"
      >
        Pular para o conteúdo
      </a>

      {IS_MOCK ? (
        <p className="border-b-2 border-edge bg-sun text-edge px-4 py-2 text-center text-sm font-bold">
          <span className="mr-2 inline-block -rotate-3 rounded-md bg-edge px-2 py-0.5 font-display text-xs tracking-wider text-sun">
            DE MENTIRINHA
          </span>
          Prova de conceito: todos os parlamentares, partidos e números desta página são fictícios, e os rostos foram gerados por IA.
        </p>
      ) : (
        <p className="border-b-2 border-edge bg-accent-soft px-4 py-2 text-center text-sm font-bold">
          <span className="mr-2 inline-block -rotate-3 rounded-md bg-accent px-2 py-0.5 font-display text-xs tracking-wider text-edge">
            EM CONSTRUÇÃO
          </span>
          Dados reais da {LEGISLATURA}ª legislatura. As notas por área ainda estão em cálculo: por enquanto as
          cartas mostram só os fatos coletados, cada um com link para a fonte oficial.
        </p>
      )}

      <header>
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-4">
          <NavLink to="/" className="group flex items-center gap-2 font-display text-2xl">
            <span aria-hidden="true" className="relative h-9 w-8">
              <span className="toy-sm absolute inset-0 -rotate-12 rounded-md bg-sun text-edge" />
              <span className="toy-sm absolute inset-0 rotate-6 rounded-md bg-grape transition-transform group-hover:rotate-12" />
            </span>
            Cartas na Mesa
          </NavLink>
          <nav aria-label="Principal">
            <ul className="flex flex-wrap gap-2 text-sm">
              {NAV.map(({ to, label, end }) => (
                <li key={to}>
                  <NavLink
                    to={to}
                    end={end}
                    className={({ isActive }) =>
                      `btn ${isActive ? 'bg-accent text-edge' : 'bg-card'}`
                    }
                  >
                    {label}
                  </NavLink>
                </li>
              ))}
            </ul>
          </nav>
        </div>
      </header>

      <main id="conteudo" className="mx-auto w-full max-w-6xl flex-1 px-4 py-6">
        {/* A key zera o erro e o carregamento ao trocar de página. */}
        <Carregando key={pathname}>
          <Outlet />
        </Carregando>
      </main>

      <footer className="border-t-[3px] border-dashed border-white/15 px-4 py-5 text-center text-xs font-semibold text-muted">
        Dados de fontes oficiais (Câmara, Senado e TSE), cada número com link para a origem.
        Metodologia e código abertos.
      </footer>
    </div>
  )
}
