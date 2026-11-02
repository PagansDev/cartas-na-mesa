import { AREAS, SUBINDICADORES } from '../lib/areas.ts'
import { formatPercent } from '../lib/format.ts'

export function Methodology() {
  return (
    <article className="max-w-3xl space-y-6 leading-relaxed">
      <header className="space-y-2">
        <h1 className="font-display text-4xl">Metodologia: as regras do jogo</h1>
        <p className="font-semibold text-muted">
          Versão <strong>0.0-mock</strong>. Esta página descreve a metodologia planejada; na prova de
          conceito os números são fictícios.
        </p>
      </header>

      <section className="space-y-2">
        <h2 className="font-display text-2xl">O que medimos</h2>
        <p>
          Atuação e coerência entre discurso e prática, área por área. Nenhuma métrica premia votar a
          favor ou contra uma pauta: medimos volume, relevância e consistência entre o que o parlamentar
          fala em plenário, o que propõe e como participa das votações.
        </p>
        <p>Áreas: {AREAS.map((a) => a.label).join(', ')}.</p>
      </section>

      <section className="space-y-2">
        <h2 className="font-display text-2xl">Como cada área é calculada</h2>
        <p>
          Cada área vai de 0 a 100 e é composta por subindicadores normalizados por percentil dentro da
          mesma casa e legislatura.
        </p>
        <div className="toy overflow-x-auto rounded-2xl bg-card">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b-2 border-edge text-left text-muted">
                <th scope="col" className="px-4 py-2 font-medium">Subindicador</th>
                <th scope="col" className="px-4 py-2 text-right font-medium">Peso</th>
              </tr>
            </thead>
            <tbody>
              {SUBINDICADORES.map((s) => (
                <tr key={s.key} className="border-b border-line last:border-0">
                  <th scope="row" className="px-4 py-2 text-left font-medium">{s.label}</th>
                  <td className="px-4 py-2 text-right tabular-nums">{formatPercent(s.peso)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="space-y-2">
        <h2 className="font-display text-2xl">Score geral e pesos</h2>
        <p>
          Média ponderada das áreas com dados suficientes. Os pesos padrão são iguais e você pode mudá-los
          em "Suas regras: quanto vale cada área?"; a escolha fica salva só no seu navegador.
        </p>
      </section>

      <section className="space-y-2">
        <h2 className="font-display text-2xl">Dados insuficientes não é nota baixa</h2>
        <p>
          Com menos de 3 proposições e 5 votações na área, ela aparece como "dados insuficientes" (com
          fundo listrado) e fica fora do score geral, em vez de contar como zero.
        </p>
      </section>

      <section className="space-y-2">
        <h2 className="font-display text-2xl">Condenações</h2>
        <p>
          Processo não é condenação. Só exibimos condenações com trânsito em julgado ou inelegibilidade
          registrada no TSE, com link para a decisão, e elas não entram no score.
        </p>
      </section>

      <section className="space-y-2">
        <h2 className="font-display text-2xl">Limitações conhecidas e changelog</h2>
        <ul className="list-disc space-y-1 pl-5">
          <li>0.0-mock (01/11/2026): prova de conceito da interface com dados fictícios.</li>
        </ul>
      </section>

      <section className="space-y-2">
        <h2 className="font-display text-2xl">Encontrou um erro?</h2>
        <p>
          Use o botão "Reportar erro" na carta do parlamentar, informando a fonte oficial que mostra o
          valor correto.
        </p>
      </section>
    </article>
  )
}
