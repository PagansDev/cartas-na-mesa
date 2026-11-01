# Super Trunfo Político — Handoff Técnico

Nov 1, 2026 · @Paulo Gabriel Neves Santos

## Contexto e objetivo

Construir uma página web que mostra cada parlamentar federal como uma carta de super trunfo, com dimensões por área de atuação (educação, saúde, segurança pública etc.) calculadas só a partir de dados oficiais, cada número com link para a fonte.

O foco é **coerência entre discurso e prática**: o que o parlamentar fala em plenário versus o que propõe e como vota em cada área. O projeto não diz quem está "certo" politicamente; mostra o que cada um fez.

Todo o pipeline de coleta deve ser automatizado e reproduzível, com atualização periódica.

## Princípios não negociáveis

Estas regras valem acima de qualquer decisão de implementação. Se algo no código entrar em conflito com elas, a regra vence.

1. **Toda informação exibida tem fonte oficial e link.** Nenhum dado sem `source_url` e data de coleta é mostrado na interface.
2. **Processo não é condenação.** Processos em andamento não entram no score e não são exibidos como ponto negativo. Só entram condenações com status claro (trânsito em julgado ou inelegibilidade registrada no TSE), sempre com link para a decisão.
3. **Métricas medem atuação e coerência, não ideologia.** Nenhuma dimensão premia votar "a favor" ou "contra" uma pauta. Mede-se volume, relevância e consistência entre discurso, proposta e voto.
4. **Metodologia pública.** Fórmulas, pesos e código ficam documentados numa página "Metodologia" e, de preferência, em repositório aberto.
5. **Pesos ajustáveis pelo usuário.** O score geral tem pesos padrão neutros (iguais), e o usuário pode mudá-los na interface.
6. **Ausência de dado ≠ zero.** Quando não há dado suficiente, a dimensão aparece como "dados insuficientes", nunca como nota baixa.
7. **Revisão jurídica antes do lançamento**, especialmente sobre exibição de condenações e publicação em período eleitoral.

## Escopo do MVP

O MVP cobre os 513 deputados federais e 81 senadores em exercício, a partir da legislatura 2023–2027 (com histórico de legislaturas anteriores quando a API oferecer).

**Dentro:**

- Perfil (nome, partido, UF, foto oficial, mandatos)
- Proposições de autoria, classificadas por tema
- Votos nominais em plenário
- Discursos em plenário, classificados por tema
- Despesas da cota parlamentar
- Presença em sessões
- Dados de candidatura do TSE (bens declarados, situação, inelegibilidade)
- Página com busca, filtros (partido, UF, casa) e carta por parlamentar
- Comparação lado a lado de duas cartas

**Fora (fases futuras):**

- Governadores, prefeitos, deputados estaduais, vereadores
- Coleta automática de processos judiciais (só curadoria manual de condenações no MVP)
- Redes sociais e entrevistas

## Fontes de dados e endpoints

Os endpoints abaixo são o ponto de partida. **Primeira tarefa no Claude Code: validar cada um contra a documentação atual**, porque as APIs mudam (o Senado, em especial, vem migrando versões).

| Fonte | Base | O que puxar | Observações |
| --- | --- | --- | --- |
| [Câmara — Dados Abertos](https://dadosabertos.camara.leg.br/swagger/api.html) | `https://dadosabertos.camara.leg.br/api/v2` | `/deputados`, `/deputados/{id}`, `/deputados/{id}/despesas`, `/deputados/{id}/discursos`, `/proposicoes?idDeputadoAutor={id}`, `/proposicoes/{id}/temas`, `/votacoes`, `/votacoes/{id}/votos`, `/referencias/proposicoes/codTema` | JSON, paginado (`pagina`, `itens`). Também há arquivos em lote por ano, mais eficientes para a carga inicial. |
| [Senado — Dados Abertos](https://www12.senado.leg.br/dados-abertos) | `https://legis.senado.leg.br/dadosabertos` | `/senador/lista/atual`, `/senador/{codigo}`, `/senador/{codigo}/autorias`, `/senador/{codigo}/votacoes`, `/senador/{codigo}/discursos` | Retorna XML por padrão; pedir JSON via header `Accept` ou sufixo `.json`. Validar a versão atual da API. |
| [TSE — Dados Abertos](https://dadosabertos.tse.jus.br) | Portal CKAN | Candidatos, bens de candidatos, prestação de contas, situação de candidatura por eleição | Arquivos CSV por eleição (latin-1, separador `;`). Cruzar com Câmara/Senado por CPF ou nome + UF. |
| [DivulgaCandContas](https://divulgacandcontas.tse.jus.br) | Web | Link de referência por candidato | Usar só como link de fonte na carta, não como origem de dados. |
| Condenações | Curadoria manual | Decisões transitadas em julgado e inelegibilidades | No MVP, uma tabela mantida à mão, cada linha com link para a decisão. |

**Boas práticas de coleta:** respeitar rate limits, cache local das respostas brutas, retries com backoff, e guardar `source_url` + `fetched_at` em cada registro.

## Arquitetura e stack

Pipeline em lote que gera dados estáticos, servidos por um site estático. Sem backend em tempo real no MVP, o que mantém custo e superfície de ataque baixos.

1. **Coleta (ETL):** scripts Python agendados (GitHub Actions, diário ou semanal) que baixam dados das APIs e guardam as respostas brutas.
2. **Normalização:** transforma o bruto em tabelas no modelo de dados abaixo.
3. **Classificação temática:** proposições usam os temas oficiais da Câmara/Senado; discursos são classificados por LLM com prompt fixo e versionado, guardando a justificativa.
4. **Cálculo das dimensões:** script que gera as métricas por parlamentar e grava JSON por perfil.
5. **Publicação:** o site estático lê os JSONs e é publicado (Vercel, Netlify ou GitHub Pages).

**Stack sugerida:**

- Python 3.12, `httpx`, `pandas` ou `polars`, `pydantic` para validação
- Banco: SQLite ou DuckDB (versionável, sem servidor)
- Frontend: Next.js (export estático) ou Astro, Tailwind
- Busca: Fuse.js no cliente (594 perfis cabem no navegador)
- Testes: `pytest`, com fixtures de respostas reais das APIs

## Modelo de dados

Todas as tabelas têm `source_url` e `fetched_at`. IDs oficiais de cada casa são preservados.

| Tabela | Campos principais |
| --- | --- |
| `politicians` | id, casa (camara/senado), id\_oficial, nome, nome\_civil, partido, uf, foto\_url, cpf\_hash, ativo |
| `mandates` | politician\_id, casa, legislatura, inicio, fim |
| `propositions` | id\_oficial, tipo (PL, PEC, REQ…), numero, ano, ementa, situacao, aprovada (bool), data\_apresentacao |
| `proposition_authors` | proposition\_id, politician\_id, proponente\_principal (bool) |
| `proposition_themes` | proposition\_id, tema\_oficial, area (mapeada para as dimensões) |
| `votings` | id\_oficial, data, proposicao\_id, descricao, relevante (bool), area |
| `votes` | voting\_id, politician\_id, voto (sim/não/abstenção/obstrução/ausente) |
| `speeches` | politician\_id, data, resumo, url\_texto, area\_classificada, classificador\_versao, justificativa |
| `expenses` | politician\_id, ano, mes, categoria, valor, fornecedor |
| `attendance` | politician\_id, sessao\_id, presente (bool) |
| `tse_candidacies` | politician\_id, eleicao, cargo, situacao, total\_bens, inelegivel (bool) |
| `convictions` | politician\_id, tribunal, numero\_processo, data\_transito, resumo, url\_decisao, revisado\_por, revisado\_em |
| `scores` | politician\_id, dimensao, valor, subindicadores (json), suficiencia\_dados, metodologia\_versao, calculado\_em |

`cpf_hash`: guardar só o hash do CPF, usado para cruzar com o TSE, nunca exibido (LGPD).

## Metodologia das dimensões e score

Cada área (dimensão) recebe uma nota de 0 a 100 composta por subindicadores normalizados por percentil dentro da mesma casa e legislatura. Nada mede a direção ideológica do voto.

**Áreas iniciais:** Educação, Saúde, Segurança Pública, Economia e Tributação, Meio Ambiente, Direitos Sociais, Infraestrutura, Transparência e Gestão. Mapear os temas oficiais da Câmara/Senado para essas áreas numa tabela versionada (`theme_map.yaml`).

**Subindicadores por área:**

| Subindicador | Como calcular | Peso padrão |
| --- | --- | --- |
| Produção relevante | Proposições de autoria principal na área, ponderadas por tipo (PEC e PL > requerimento; homenagens e datas comemorativas = 0) | 25% |
| Avanço | Proposições da área que passaram de etapa (aprovada em comissão, em plenário, virou lei) | 20% |
| Participação em votações | % de presença nas votações nominais classificadas na área | 20% |
| Coerência discurso × prática | Peso que a área tem nos discursos versus peso na produção e na participação. Grande diferença = baixa coerência. | 35% |

**Fora das áreas, na própria carta (não somam no score):**

- Gastos da cota parlamentar, comparados à mediana da casa
- Presença geral em sessões
- Condenações (seção separada, com links), seguindo o princípio 2

**Score geral:** média ponderada das áreas com dados suficientes; pesos iguais por padrão, ajustáveis pelo usuário.

**Suficiência de dados:** se o parlamentar tem menos de N eventos na área (ex.: menos de 3 proposições e 5 votações), a área mostra "dados insuficientes" e fica fora do score.

**Versionamento:** toda mudança de fórmula gera nova `metodologia_versao` e entrada num changelog público.

## Frontend

Um site estático, mobile first, com quatro páginas.

1. **Home:** busca por nome, filtros (casa, partido, UF), grade de cartas dos parlamentares em destaque (critério objetivo e explicado, ex.: mais votados).
2. **Carta do parlamentar:** formato super trunfo (foto, nome, partido/UF, barras de 0–100 por área, score geral). Cada número clica e abre os eventos que o compõem, cada um com link para a fonte oficial. Seções abaixo: gastos, presença, condenações, "data da última atualização".
3. **Comparar:** duas cartas lado a lado, destacando a diferença por área.
4. **Metodologia:** fórmulas, pesos, mapeamento de temas, limitações conhecidas, changelog e como reportar erro.

**Requisitos:**

- Controle de pesos (sliders) que recalcula o score no cliente
- Rótulo "dados insuficientes" visualmente distinto de nota baixa
- Cores neutras, sem associar vermelho/azul a partidos
- Botão "reportar erro" em cada carta
- Acessibilidade: contraste AA, navegação por teclado, textos alternativos

## Etapas de implementação

Cada etapa termina com algo verificável antes de passar para a próxima.

- [ ] **Etapa 0 — Validação das fontes:** testar cada endpoint, documentar formato real, paginação e limites num `SOURCES.md`.
- [ ] **Etapa 1 — Protótipo de 1 deputado:** coletar tudo de um deputado da Câmara e gerar um JSON + uma carta HTML simples. Verificar à mão 10 números contra o site oficial.
- [ ] **Etapa 2 — Coleta completa da Câmara:** ETL dos 513 deputados com cache, retries e testes.
- [ ] **Etapa 3 — Senado:** mesmo pipeline para os 81 senadores.
- [ ] **Etapa 4 — TSE:** cruzamento de candidaturas, bens e inelegibilidade.
- [ ] **Etapa 5 — Classificação e scores:** `theme_map.yaml`, classificação de discursos por LLM, cálculo das dimensões, regra de suficiência de dados.
- [ ] **Etapa 6 — Frontend:** home, carta, comparação, metodologia.
- [ ] **Etapa 7 — Automação:** GitHub Actions para atualização periódica e publicação.
- [ ] **Etapa 8 — Auditoria:** amostra aleatória de 30 parlamentares verificada contra as fontes; revisão jurídica; página de metodologia final.

## Riscos e pontos em aberto

| Risco | Mitigação |
| --- | --- |
| Ação por danos morais ou difamação | Princípio 2; só fatos com fonte; revisão jurídica; canal de correção |
| Questionamento na Justiça Eleitoral em período de campanha | Consultar advogado eleitoral; avaliar congelar rankings perto das eleições |
| Acusação de viés político | Métricas sem direção ideológica; pesos ajustáveis; metodologia e código abertos |
| Classificação errada de discursos pelo LLM | Prompt versionado, justificativa guardada, amostra revisada à mão, botão de reportar erro |
| Mudança ou instabilidade nas APIs | Cache do bruto, testes com fixtures, alertas quando a coleta falhar |
| Contar quantidade em vez de qualidade | Peso por tipo de proposição; homenagens = 0; foco em avanço e coerência |

**Pontos em aberto:**

- Quais votações contam como "relevantes" em cada área? Critério objetivo (ex.: PECs e votações nominais com encaminhamento de bancada) ou curadoria documentada?
- Como tratar suplentes e quem mudou de partido no meio do mandato?
- Nome do projeto e domínio.
- Licença do código e dos dados derivados.
