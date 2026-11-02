import { AREAS, SUBINDICADORES } from '../lib/areas.ts'
import { IS_MOCK } from '../lib/data.ts'
import { formatPercent } from '../lib/format.ts'

export function Methodology() {
  return (
    <article className="max-w-3xl space-y-6 leading-relaxed">
      <header className="space-y-2">
        <h1 className="font-display text-4xl">Metodologia: as regras do jogo</h1>
        <p className="font-semibold text-muted">
          {IS_MOCK
            ? 'Prova de conceito: os números são fictícios. Esta página descreve a metodologia planejada.'
            : 'Os fatos das cartas (mandato, propostas, votações, presença, discursos e gastos) já vêm das fontes oficiais. As notas por área descritas abaixo ainda estão em cálculo.'}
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
        <h2 className="font-display text-2xl">Os fatos da carta</h2>
        <ul className="list-disc space-y-1 pl-5">
          <li>Tudo é contado só nos períodos em que o parlamentar estava no exercício do mandato.</li>
          <li>
            Propostas de lei são PEC, projetos de lei complementar e ordinária e projetos de decreto
            legislativo ou de resolução. Requerimentos, emendas e pareceres aparecem à parte.
          </li>
          <li>
            Votações: votações nominais do plenário. Mede participação, nunca o lado do voto. Votação
            secreta conta como voto registrado.
          </li>
          <li>
            Presença: na Câmara, sessões deliberativas com lista de presença publicada. O Senado não
            publica lista por sessão, então usamos as sessões que tiveram votação nominal.
          </li>
          <li>Gastos: valor da cota parlamentar por ano, comparado com a mediana da casa.</li>
          <li>
            Eleição: candidaturas no TSE que deram o mandato, com os bens declarados no registro (valor
            informado pelo candidato, não de mercado). Deputados são ligados ao TSE pelo CPF, que
            nunca é publicado; senadores, por nome, data de nascimento e UF, e na dúvida não há
            ligação. A situação do registro não é lida como inelegibilidade.
          </li>
          <li>Nenhum desses fatos entra sozinho no score.</li>
        </ul>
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
          <li>
            0.3-etapa3 (02/11/2026): cartas reais da 57ª legislatura, Câmara e Senado, só com fatos; notas
            por área ainda não calculadas.
          </li>
          <li>0.4-etapa4 (02/11/2026): candidaturas e bens declarados ao TSE em todas as cartas.</li>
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
