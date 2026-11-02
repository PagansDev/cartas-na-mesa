# Fontes de dados

Resultado da Etapa 0: cada endpoint do HANDSOFF testado contra a API real. Validação feita em
**2026-11-01**. As respostas usadas estão em `packages/etl/tests/fixtures/` (veja o README de lá).

Parlamentares de referência, sorteados com `random.Random(20261101)` sobre a lista atual ordenada
por ID:

| Casa | Parlamentar | ID oficial |
| --- | --- | --- |
| Câmara | José Airton Félix Cirilo (PT-CE) | `141464` |
| Senado | Paulo Paim (PT-RS) | `825` |

## Divergências em relação ao HANDSOFF

1. **Senado:** `/senador/{codigo}/autorias` e `/senador/{codigo}/votacoes` estão *deprecated*
   (`Deprecation: 2025-03-18`, `Sunset: 2026-02-01`). Ainda respondem, mas o sunset já passou.
   Substitutos: `/processo?codigoParlamentarAutor=` e `/votacao?codigoParlamentar=`.
2. **Câmara, despesas:** `/deputados/{id}/despesas?ano=2025` devolve **0 registros** sem erro.
   O filtro `ano` só funciona junto com `idLegislatura` (`?idLegislatura=57&ano=2025`).
3. **Câmara, votações e proposições:** `/votacoes` e `/proposicoes` não aceitam intervalo de datas
   maior que **3 meses** (HTTP 400).
4. **Senado, despesas:** a cota parlamentar (CEAPS) não está na API legislativa, e sim na API
   administrativa, em `adm.senado.gov.br`.
5. **Ausência em votação não tem o mesmo formato nas duas casas** (ver "Impacto no modelo de dados").
6. **TSE:** já existem os dados das eleições de **2026**, e o mandato atual termina em
   31/01/2027 (ver "Pontos em aberto").

## Câmara dos Deputados

- **Base:** `https://dadosabertos.camara.leg.br/api/v2`, JSON com `Accept: application/json`.
- **Envelope:** `{"dados": ..., "links": [...]}`. Listas trazem `x-total-count` e `Link`
  (`self`, `next`, `first`, `last`).
- **Paginação:** `pagina` + `itens`. O máximo efetivo de `itens` **varia por endpoint**:
  `/votacoes` corta em 100 sem avisar; `/deputados` aceitou 1000 e devolveu os 513. Siga sempre o
  `rel="next"` em vez de calcular páginas.
- **Limites e estabilidade:** não há cabeçalho de rate limit, mas toda resposta traz
  `retry-after: 30`. Consultas pesadas sem cache levam de 10 a 15s, e o upstream corta em ~15s com
  **HTTP 504** `upstream request timeout`. Aconteceu duas vezes seguidas em
  `/deputados/{id}/discursos?idLegislatura=57`, e a terceira tentativa respondeu em 1s. Retry com
  backoff é obrigatório.
- **Cache HTTP:** `cache-control: public, max-age` de 360 a 3600s, conforme o endpoint.

| Endpoint | Status | Observações |
| --- | --- | --- |
| `/deputados` | ✅ | 513 em exercício. Com `idLegislatura=57` lista **todos que tomaram posse** (648 pessoas, inclusive suplentes), mas em **882 linhas**: uma por partido em que o deputado passou. Deduplicar por `id` e tirar partido/UF atuais do `/historico`. Campos: `id`, `nome`, `siglaPartido`, `siglaUf`, `idLegislatura` (57), `urlFoto`, `email`. |
| `/deputados/{id}` | ✅ | Inclui **`cpf` em claro**: fazer hash na ingestão. `ultimoStatus` traz partido/UF atuais, `situacao`, `condicaoEleitoral`. |
| `/deputados/{id}/historico` | ✅ | **Recusa `itens`** (HTTP 400), assim como `/eventos/{id}/deputados`. Mudanças de status, partido e mandato (16 registros para o deputado de referência). Útil para quem trocou de partido. |
| `/deputados/{id}/despesas` | ⚠️ | Use `idLegislatura` (+ `ano`/`mes` opcionais). Sem `idLegislatura` volta vazio. Cada item tem `urlDocumento` (PDF da nota), que serve de `source_url`. `cnpjCpfFornecedor` pode ser CPF de pessoa física. |
| `/deputados/{id}/discursos` | ✅ | Filtro por `dataInicio`/`dataFim` ou `idLegislatura`. Sem filtro, só os mais recentes. Vem com `transcricao` completa; `sumario`, `keywords` e `urlTexto` vêm `null`. 46 discursos do deputado de referência na legislatura 57. |
| `/deputados/{id}/eventos` | ✅ | Eventos (sessões, reuniões) dos quais o deputado participou. |
| `/deputados/{id}/orgaos` | ✅ | Comissões e cargos, com `dataInicio`/`dataFim`. |
| `/proposicoes?idDeputadoAutor={id}` | ✅ | Inclui coautoria. Filtros: `siglaTipo`, `ano`, `dataApresentacaoInicio`. 1229 no total (desde 2007), 355 desde 2023-02-01. |
| `/proposicoes/{id}` | ✅ | `statusProposicao` traz a situação e a tramitação atuais. |
| `/proposicoes/{id}/autores` | ✅ | `ordemAssinatura` + `proponente`. **`proponente=1` também para coautores**: o autor principal é `ordemAssinatura == 1`. |
| `/proposicoes/{id}/temas` | ⚠️ | Funciona, mas proposições recentes ainda **não têm tema** (lista vazia). `relevancia` veio sempre 0. Ex.: tema 72 = "Homenagens e Datas Comemorativas" (peso 0 no HANDSOFF). |
| `/proposicoes/{id}/tramitacoes` | ✅ | Histórico de etapas, para calcular "Avanço". |
| `/referencias/proposicoes/codTema` | ✅ | 32 temas oficiais (`cod`, `sigla`, `nome`, `descricao`): base do `theme_map.yaml`. |
| `/votacoes` | ⚠️ | Máximo de 3 meses por consulta, 100 itens por página. Mistura plenário e comissões (`siglaOrgao`). `proposicaoObjeto` costuma vir `null`; a proposição está em `/votacoes/{id}` → `proposicoesAfetadas`. |
| `/votacoes/{id}/votos` | ✅ | **Só existe em votação nominal.** Simbólicas devolvem lista vazia. Lista **só quem votou**, não os ausentes. |
| `/votacoes/{id}/orientacoes` | ✅ | Orientação por partido/bloco. Vazia em votação simbólica. |
| `/eventos/{id}/deputados` | ✅ | Deputados presentes no evento: base para presença em sessões. |

**Arquivos em lote** (todos testados, HTTP 200, CSV em UTF-8 com BOM, separador `;`). Base:
`https://dadosabertos.camara.leg.br/arquivos/{conjunto}/{formato}/{conjunto}-{ano}.{formato}`,
com formatos `csv` e `json`.

| Conjunto | 2025 | Uso |
| --- | --- | --- |
| `votacoesVotos` | 58 MB | Todos os votos nominais do ano |
| `votacoes`, `votacoesProposicoes`, `votacoesOrientacoes` | 16 MB (json), 5 MB, 1 MB | Votações e o que foi votado |
| `proposicoes`, `proposicoesAutores`, `proposicoesTemas` | 90 MB, 39 MB, 5 MB | Proposições, autoria e temas |
| `eventos`, `eventosPresencaDeputados` | 2 MB, 17 MB | Sessões e presença |
| Cota parlamentar: `https://www.camara.leg.br/cotas/Ano-{ano}.csv.zip` | 7 MB | Despesas de todos os deputados |

Recomendação: carga inicial pelos arquivos em lote, e API só para detalhes e atualizações
incrementais. Para 513 deputados isso reduz milhares de requisições a poucos downloads por ano.

## Senado Federal

- **Base:** `https://legis.senado.leg.br/dadosabertos`. A especificação OpenAPI 3.1 está em
  `/dadosabertos/v3/api-docs` e marca o que é *deprecated*.
- **Formato:** JSON por `Accept: application/json` ou sufixo `.json`. Os dois funcionam.
- **Limite documentado:** mais de **10 req/s** gera HTTP 429; sob demanda alta, HTTP 503. A doc
  pede para evitar horários redondos (00:00, 01:15...) no agendamento.
- **Endpoints obsoletos** respondem com cabeçalhos `Deprecation`, `Sunset` e
  `Link: <...>; rel="successor"`. O coletor deve registrar alerta quando vir `Sunset`.
- **Dois estilos de resposta:** os serviços antigos (`/senador/...`) vêm em envelope XML
  convertido (`{"DetalheParlamentar": {"Metadados": ..., "Parlamentar": ...}}`, números como
  string). Os novos (`/processo`, `/votacao`) devolvem **lista JSON pura, sem paginação**, com
  tipos nativos.
- **Datas:** `/senador/{codigo}/discursos` usa `AAAAMMDD`; `/processo` e `/votacao` usam
  `AAAA-MM-DD`.

| Endpoint | Status | Observações |
| --- | --- | --- |
| `/senador/lista/atual` | ✅ | 81 senadores. `IdentificacaoParlamentar.CodigoParlamentar` é o ID oficial. |
| `/senador/{codigo}` | ✅ | Dados básicos, foto, partido/UF. Sem CPF. |
| `/senador/{codigo}/mandatos` | ✅ | Mandatos e legislaturas, com suplentes. |
| `/senador/{codigo}/autorias` | ❌ deprecated | Usar `/processo?codigoParlamentarAutor=`. |
| `/senador/{codigo}/votacoes` | ❌ deprecated | Usar `/votacao?codigoParlamentar=`. |
| `/senador/{codigo}/discursos` | ✅ | **No máximo 1 ano por consulta**; sem datas, últimos 30 dias. Traz `TextoResumo`, `Indexacao`, `UrlTexto` e `TipoUsoPalavra`. 135 pronunciamentos do senador de referência em 2025. |
| `/discurso/texto-integral/{codigoPronunciamento}` | não testado | Texto completo em txt, para a classificação por LLM. |
| `/processo?codigoParlamentarAutor={c}` | ✅ | Exige pelo menos um filtro (ver doc); `dataInicioApresentacao`/`dataFim...` com no máximo 1 ano. Com `tramitouLegislaturaAtual=S`: 1141 processos (1,2 MB, 3,5s). `autoria` é texto livre e inclui coautoria (Paim é o primeiro autor em 588 dos 1141). `siglaTipoDeliberacao` serve para "Avanço" (`APROVADA_NO_PLENARIO`, `APROVADA_EM_COMISSAO_TERMINATIVA`...). |
| `/processo/{id}` | ✅ | `autoriaIniciativa[]` com `ordem` e `codigoParlamentar`: o autor principal é `ordem == 1`. `classificacoes[]` traz o tema hierárquico (ex.: "Política Social / Proteção Social / Idosos"). |
| `/processo/assuntos` | ✅ | 65 assuntos (geral/específico): base do mapeamento de temas do Senado. |
| `/votacao?codigoParlamentar={c}` | ✅ | Filtros: `dataInicio`/`dataFim`, `codigoSessao`, `idProcesso`. Lista **todos os 81** na votação, com motivo da ausência. Votação secreta só traz totais. |
| `/plenario/lista/tiposComparecimento` | não testado | Tabela dos códigos de comparecimento (`AP`, `LS`, `P-NRV`...). |

Códigos de voto vistos numa sessão: `Sim`, `Abstenção`, `AP` (Atividade parlamentar),
`LS` (Licença saúde), `P-NRV` (Presente – Não registrou voto), `Presidente (art. 51 RISF)`.

**Cota parlamentar (CEAPS):** `https://adm.senado.gov.br/adm-dadosabertos/api/v1/senadores/despesas_ceaps/{ano}`.
Lista JSON com todos os senadores do ano (23.850 registros, ~10 MB em 2025). Liga pelo
`codSenador`. `cpfCnpj` pode ser CPF de pessoa física. Não há link de documento por despesa: o
`source_url` é a URL do conjunto.

## TSE

- **Portal:** CKAN em `https://dadosabertos.tse.jus.br/api/3/action/package_show?id=candidatos-{ano}`.
- **Arquivos:** `https://cdn.tse.jus.br/estatistica/sead/odsele/{conjunto}/{conjunto}_{ano}.zip`,
  com um CSV por UF + `BRASIL` e um `leiame.pdf`. O ZIP é **regerado com frequência** (o de 2022
  tinha `Last-Modified` de hoje): guarde o `Last-Modified` junto do `fetched_at`.
- **Formato confirmado:** latin-1 (ISO-8859-1), separador `;`, todos os campos entre aspas, CRLF,
  decimal com vírgula (`5658,38`). Valor ausente vem como `#NULO` ou `#NE`.

| Conjunto | Status | Observações |
| --- | --- | --- |
| `consulta_cand` | ✅ | 50 colunas. `SQ_CANDIDATO` é a chave dentro da eleição. **`NR_CPF_CANDIDATO` vem em claro** em 2022 e 2026. Também vêm `NR_TITULO_ELEITORAL_CANDIDATO` e `DS_EMAIL`, que não devem ser guardados. |
| `consulta_cand_complementar` | ✅ | `DS_DETALHE_SITUACAO_CAND` (DEFERIDO/INDEFERIDO/RENÚNCIA), situação de julgamento, cassação e diploma. |
| `bem_candidato` | ✅ | Liga por `SQ_CANDIDATO`. `VR_BEM_CANDIDATO` com vírgula decimal. |
| `motivo_cassacao` | não baixado | Existe para 2018, 2022 e 2026. |
| `certidao_criminal` (2026) | ⛔ não usar | Certidões incluem **processos em andamento**: usar viola o princípio 2. |

**Cruzamento:** o hash do CPF de `/deputados/{id}` bateu com o de `consulta_cand_2022` para o
deputado de referência. Cruzar só por nome **não funciona**: "José Airton Félix Cirilo" na Câmara
vs "JOSE AIRTON FELIX CIRILO DA SILVA" no TSE, e há outros "Airton" candidatos no CE. O Senado não
expõe CPF; para senadores, o caminho é nome civil + UF + cargo, com conferência manual dos casos
ambíguos.

**Inelegibilidade:** nenhum campo diz "inelegível" de forma direta. `INDEFERIDO` cobre motivos
diversos (até documentação faltando), então **não pode ser lido como inelegibilidade**. Pelo
princípio 2, inelegibilidade e condenações seguem por curadoria manual com link para a decisão.

## Etapa 1: conferência com o site oficial

Carta do deputado de referência (`141464`, legislatura 57), gerada por `pnpm collect && pnpm build`
e comparada em 2026-11-02 com `https://www.camara.leg.br/deputados/141464?ano={ano}`.

| Número | Ano | ETL | Site oficial | |
| --- | --- | --- | --- | --- |
| Discursos em plenário | 2023 / 2024 / 2025 / 2026 | 12 / 8 / 17 / 9 | 12 / 8 / 17 / 9 | ✅ |
| Dias com sessão deliberativa (com e sem lista de presença)¹ | 2023 / 2024 / 2025 / 2026 | 115 / 87 / 121 / 74 | 115 / 87 / 121 / 74 | ✅ |
| Proposições de autoria (com coautoria) | 2025 / 2026 | 163 / 34 | 163 / 34 | ✅ |
| Cota parlamentar | 2023 | R$ 499.581,11 | R$ 499.581,11 | ✅ |
| Cota parlamentar, por mês | jan, fev, mar, mai, dez/2025 | 37.048,18 · 95.826,56 · 41.979,45 · 44.180,39 · 34.605,00 | idem | ✅ |
| Proposições de autoria (com coautoria) | 2023 / 2024 | 110 / 46 | 120 / 50 | ⚠️ |
| Cota parlamentar | 2024 / 2025 / 2026 | 572.314 / 531.264 / 280.431 | 565.854 / 565.743 / 367.951 | ⚠️ |
| Dias presente em plenário | 2023 / 2024 / 2025 / 2026 | 106 / 83 / 112 / 69 | 108 / 84 / 117 / 70 | ⚠️ |
| Votações nominais em plenário | 2023 / 2024 / 2025 / 2026 | 288 / 267 / 406 / 126² | 290 / 268 / 410 / 128 | ⚠️ |

¹ Presentes + ausências justificadas + não justificadas, no site. ² Votações nominais em sessões
em que o deputado estava presente, que é o que o site conta. A carta usa outra métrica (abaixo).

O que as divergências mostraram, e as regras adotadas:

- **Cota: somar `vlrDocumento - vlrGlosa` por `numAno`/`numMes`, nunca `vlrLiquido`.** As linhas
  de "complementação do auxílio-moradia" têm `vlrLiquido` negativo (−R$ 4.047/mês para o deputado
  de referência), e a página oficial não as desconta. Com essa regra, 2023 e cinco meses de 2025
  batem ao centavo. Filtrar também `codLegislatura`, porque o arquivo de 2023 traz janeiro da
  legislatura 56. A diferença que sobra (ago–nov/2025, 2024 e 2026) **não tem explicação ainda**:
  a página mostra valores maiores do que o arquivo baixado depois dela.
- **Presença: sessão sem lista de presença fica fora da conta.** Algumas sessões deliberativas
  não têm lista publicada, nem no lote nem em `/eventos/{id}/deputados` (7 em 2025). Contá-las como
  falta seria tratar ausência de dado como zero. O site usa o registro de frequência da Casa, que
  não está nos dados abertos e inclui ausências justificadas; por isso fica 1 a 5 dias acima.
- **Proposições: a API e o lote concordam entre si** (110 e 46, conferido trimestre a trimestre em
  `/proposicoes`, que também tem limite de 3 meses por consulta). O site conta outra coisa em
  2023/2024; seguimos os dados abertos.
- **Votações: a carta mede voto registrado, não presença na sessão.** "Não votou" foi conferido por
  amostra em `/votacoes/{id}/votos` (5 de 5 corretos). O deputado votou em 765 das 1.128 votações
  nominais em que estava em exercício; o site mostra quantas aconteceram nas sessões em que ele
  estava presente.
- **Votação secreta** (ex.: escolha de ministro do TCU): todos os votantes aparecem com voto vazio,
  na API e no lote. Conta como voto registrado, com valor "Não divulgado". Na Etapa 1 isso era
  contado como "não votou" (763), o que estava errado.

## Etapa 2: Câmara inteira

- **648 deputados** tomaram posse na legislatura 57 (512 em exercício na coleta, 100 suplentes que
  já saíram, 24 vagas, 8 licenças, 4 convocados). Todos ganham carta; quem ficou poucos dias (ex.:
  ministros que saíram logo após a posse) terá "dados insuficientes" na Etapa 5.
- **Tipos de proposição:** só as propostas de norma (PEC, PLP, PL, PDL, PRC) vão item a item para
  o detalhe. Os outros 200+ tipos (requerimentos, emendas, pareceres, expediente) viram contagem
  por tipo. Um membro da Mesa chegou a 13.094 pareceres (PRL) como "autor principal", o que
  inflaria a produção e deixaria o detalhe com 4,7 MB.
- **`/deputados/{id}/discursos` fora do ar em 2026-11-02:** HTTP 504 em 100% das consultas,
  inclusive por mês e com `itens=20`, enquanto o resto da API respondia em menos de 1 s. A carta
  marca discursos como não coletados (`null`, nunca 0) e um novo `pnpm collect` completa só o que
  falta.

Na Etapa 2 a carta também foi separada em resumo e detalhe (ver `packages/etl/src/etl/models.py`): a
lista de votos de 630 KB virou pares `[id_votacao, voto]` e as votações ficam num arquivo
compartilhado por todos os deputados.

## Etapa 3: Senado

- **106 senadores** tiveram exercício na legislatura 57 (81 em exercício na coleta). A lista
  `/senador/lista/legislatura/57` traz 245 nomes, porque inclui suplentes que nunca assumiram; os
  períodos de exercício vêm de `/senador/{codigo}/mandatos` → `Exercicios`, que vira objeto quando
  é único (XML convertido). Um senador pode ter dois mandatos cobrindo a mesma legislatura.
- **`/votacao` e `/senador/{codigo}/discursos` aceitam no máximo 1 ano por consulta** (HTTP 400
  com `Limite o período a 1 ano`). A coleta usa uma janela por ano civil, até 31/12 mesmo no ano
  corrente, para a URL (e o cache) ser estável.
- **Votação secreta é maioria em 2025** (72 de 128, quase todas indicações de autoridades): o voto
  vem como `Votou`. Contam como voto registrado: `Sim`, `Não`, `Abstenção`, `Votou` e
  `Presidente (art. 51 RISF)`. `P-NRV` (presente, não registrou voto) conta como presença. `AP`,
  `MIS`, `LS`, `LP`, `NCom` são ausências, com o motivo guardado no detalhe.
- **Presença:** o Senado não publica lista de presença por sessão (nada na OpenAPI). A carta usa as
  sessões com votação nominal e marca `base: "votacoes_nominais"`; na Câmara é `lista_presenca`.
  A fonte de cada ano é a consulta `/votacao?dataInicio=…&dataFim=…` daquele ano.
- **Fotos:** `UrlFotoParlamentar` vem em `http://www.senado.leg.br/...`. O mesmo endereço em
  `https` redireciona (301) para `legis.senado.leg.br/senadores/fotos-oficiais/{codigo}`; a carta
  grava em `https` para não virar conteúdo misto num site servido em `https`.
- **Autor principal:** primeiro nome do campo `autoria` da lista `/processo`, comparado sem acento
  com o `NomeParlamentar`. Evita uma consulta a `/processo/{id}` por proposição.
- **Tema das proposições** só existe em `/processo/{id}`; fica para a Etapa 5.
- **Conferência:** CEAPS do senador de referência bate ao centavo com o Portal da Transparência
  do Senado (`www6g.senado.leg.br/transparencia/sen/825/?ano=`): R$ 387.045,71 (2024) e
  R$ 432.274,08 (2025).

## Etapa 4: TSE

- **Eleições cruzadas:** as que deram mandato na legislatura. Na 57, deputados em 2022 e
  senadores em 2018 e 2022 (mandato de 8 anos). Cargos: `DEPUTADO FEDERAL`, `SENADOR`,
  `1º SUPLENTE` e `2º SUPLENTE`. O ZIP de 2018 também traz eleições suplementares de senador
  (`CD_ELEICAO` 431 e 438), que entram no cruzamento.
- **CPF dos deputados:** o arquivo em lote `deputados.csv` tem a coluna `cpf`, mas **vazia para
  todos**. O CPF só vem em `/deputados/{id}` (648 consultas a mais na coleta). O CPF de 2018
  também vem em claro no TSE.
- **Hash:** HMAC com chave aleatória por execução (ou `CPF_HASH_KEY`, se definida). CPF e hash
  só existem na memória do build; as cartas não levam nenhum dos dois.
- **Senadores:** a UF de quem já saiu do cargo **não vem** em `IdentificacaoParlamentar`; vem em
  `Mandatos.Mandato.UfParlamentar`. O cruzamento usa data de nascimento (`DadosBasicosParlamentar`)
  + UF + nome civil compatível (mesmo primeiro nome e mesmo último sobrenome, sem acento). Mais de
  uma pessoa possível = sem cruzamento.
- **Resultado:** 648 de 648 deputados pelo CPF e 106 de 106 senadores por nome e nascimento. Cada
  deputado tem uma candidatura; 7 senadores têm duas (ex.: não eleito em 2018 e eleito em 2022,
  ou derrotado na ordinária e eleito na suplementar). Nenhuma UF divergente.
- **`ST_DECLARAR_BENS`** (complementar): `N` = o candidato declarou não ter bens. Das 30
  candidaturas sem linha em `bem_candidato`, 19 têm `N`; as outras 11 declararam ter bens e
  ficam como "sem dado".
- **`DS_SIT_TOT_TURNO`** reflete a totalização registrada no arquivo: 3 deputados da legislatura
  aparecem como `NÃO ELEITO` (duas suplentes que assumiram e um titular cujo resultado mudou depois
  da totalização). A carta mostra o dado como vem.
- **Conferência:** o DivulgaCandContas (site e API `divulga/rest/v1`) bloqueia acesso automatizado
  (HTTP 403 da Akamai). A conferência dos bens contra o site fica manual.

## Impacto no modelo de dados

- **`votes.voto = ausente`:** no Senado vem explícito, com motivo. Na Câmara precisa ser
  derivado: deputados em exercício na data da votação menos os que constam em `/votos`. Isso
  depende do histórico de exercício (`/deputados/{id}/historico`), por causa de suplentes e
  licenças. Proposta: guardar o motivo (`AP`, `LS`...) num campo `motivo_ausencia` em vez de
  colapsar tudo em "ausente".
- **`proposition_authors.proponente_principal`:** vem de `ordemAssinatura == 1` (Câmara) ou
  `autoriaIniciativa.ordem == 1` (Senado), nunca de `proponente`.
- **`proposition_themes`:** são duas taxonomias diferentes (32 temas da Câmara × classificações
  hierárquicas do Senado). O `theme_map.yaml` precisa mapear as duas para as 8 áreas. Proposições
  sem tema ainda são comuns e devem contar como "sem classificação", não como área nenhuma.
- **`votings.relevante`:** a Câmara mistura plenário e comissões em `/votacoes`. Votações
  simbólicas não têm voto individual e ficam fora de "participação".
- **`source_url` de despesa:** a Câmara tem PDF por nota; o Senado só a URL do conjunto anual.

## Pontos em aberto

- ~~**Transição de legislatura.**~~ Decidido em 2026-11-01: cobrir **as duas**. A 57 como retrato
  fechado e a 58 à medida que os dados chegarem. As cartas são geradas por legislatura
  (`data/cards/{legislatura}/`), porque a normalização por percentil é por casa e legislatura.
- ~~**Senadores x TSE sem CPF.**~~ Resolvido na Etapa 4: nascimento + UF + nome civil compatível,
  sem cruzamento quando há mais de uma pessoa possível (nenhum caso na legislatura 57).
- **Volume de discursos para o LLM:** Senado ~135/ano por senador ativo, Câmara ~17/ano no
  deputado de referência. Estimar custo antes da Etapa 5.
