# Cartas na Mesa

Site estático que mostra cada parlamentar federal como uma carta de super trunfo, com notas por
área de atuação calculadas só a partir de dados oficiais. O foco é a coerência entre discurso e
prática, não a ideologia.

`HANDSOFF.md` é a especificação do projeto (escopo, fontes, modelo de dados, metodologia, etapas).
Leia antes de qualquer tarefa que não seja trivial. Se este arquivo e o HANDSOFF divergirem, vale o
HANDSOFF.

## Princípios não negociáveis

Valem acima de qualquer decisão de implementação. Se um pedido ou trecho de código entrar em
conflito com eles, pare e aponte o conflito em vez de seguir.

1. **Todo dado exibido tem fonte oficial.** Todo registro carrega `source_url` e `fetched_at`
   desde a coleta. Dado sem esses campos não chega à interface.
2. **Processo não é condenação.** Processos em andamento não entram no score nem aparecem como
   ponto negativo. Só condenações com trânsito em julgado ou inelegibilidade registrada no TSE,
   sempre com link para a decisão. No MVP, condenações são só curadoria manual.
3. **Métricas medem atuação e coerência, nunca ideologia.** Nenhuma métrica premia votar "sim" ou
   "não" em uma pauta. Mede-se volume, relevância e consistência entre discurso, proposta e voto.
4. **Metodologia pública.** Fórmulas, pesos e mapeamentos ficam versionados e documentados.
   Mudou a fórmula, sobe a `metodologia_versao` e entra no changelog.
5. **Pesos ajustáveis.** O score geral usa pesos iguais por padrão, recalculados no cliente.
6. **Ausência de dado ≠ zero.** Abaixo do limite de suficiência, a área é "dados insuficientes" e
   fica fora do score. Nunca preencha com 0 nem com média.
7. **Revisão jurídica antes do lançamento**, principalmente para condenações e período eleitoral.

## Dados pessoais (LGPD)

- CPF nunca é gravado em claro: guarde só `cpf_hash`, usado para cruzar com o TSE. Nunca exiba.
- A API da Câmara devolve `cpf` em `/deputados/{id}`. Faça o hash na ingestão. O JSON bruto em
  `data/raw/` fica fora do git, mas não copie o CPF para nenhum artefato versionado ou publicado.
- Fixtures de teste com dados reais também passam por isso: remova ou mascare o CPF.

## Estrutura

```
apps/web/        React + Vite + TypeScript, site estático que lê data/cards
packages/etl/    Python 3.12 gerenciado com uv; package.json é só casca para o Turbo
data/raw/        Respostas brutas das APIs (cache local, ignorado pelo git)
data/cards/      JSON por parlamentar gerado pelo ETL (entrada do site)
```

Stack do ETL: `httpx`, `pydantic`, `polars`, DuckDB, `pytest`, Ruff.
Fontes e formatos reais das APIs: `SOURCES.md`.

## Comandos

```sh
pnpm install && (cd packages/etl && uv sync)   # setup
pnpm collect  # coleta (Turbo nunca faz cache; `pnpm fetch` é comando nativo do pnpm)
pnpm build    # ETL (data/raw → data/cards) e depois o site
pnpm test     # testes de todos os pacotes
pnpm lint     # Ruff check + format --check no ETL
```

Dentro de `packages/etl`: `uv run pytest`, `uv run ruff check .`, `uv run ruff format .`.
Dependências Python só via `uv add` (nunca pip). Dependências JS só via pnpm.

## Regras do ETL

- Respeite rate limits, use retries com backoff e faça cache das respostas brutas em `data/raw/`
  antes de qualquer transformação. Reprocessar não pode exigir baixar de novo.
- Preserve os IDs oficiais de cada casa.
- Testes usam fixtures de respostas reais em `packages/etl/tests/fixtures/`, nunca rede.
- A classificação de discursos por LLM tem prompt fixo e versionado, e grava a justificativa e o
  `classificador_versao`.

## Frontend

Mobile first. Cores neutras, sem associar vermelho/azul a partidos. "Dados insuficientes" tem que
ser visualmente distinto de nota baixa. Acessibilidade: contraste AA, teclado, textos alternativos.

## Fluxo de trabalho

- Siga as etapas do HANDSOFF em ordem. Cada etapa termina com algo verificável antes da próxima.
- Mantenha `SOURCES.md` atualizado quando descobrir algo novo sobre uma API.
- Documentação e textos do projeto em português. Código, identificadores e mensagens de commit em
  inglês, no formato Conventional Commits (`feat:`, `fix:`, `chore:`, `docs:`...).
- Não adicione assinatura do Claude no repositório: sem `Co-Authored-By`, sem "Generated with
  Claude Code" em commits, PRs ou arquivos.
- Não faça push sem pedido explícito.
