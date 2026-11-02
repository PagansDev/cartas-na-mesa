# Fixtures

Respostas reais das APIs, coletadas em 2026-11-01 durante a Etapa 0 (ver `SOURCES.md` na raiz).
Os parlamentares de referência são o deputado `141464` e o senador `825`.

Diferenças em relação à resposta original:

- **Listas cortadas** para poucos itens (2 a 5). A estrutura e os campos são os originais.
  `x-total-count` e links de paginação mantêm os valores reais, então não batem com o tamanho
  da lista.
- **Dados pessoais mascarados:** CPF vira `00000000000`, título de eleitor vira zeros e e-mail de
  candidato vira `#NULO`. CPF de fornecedor pessoa física também é mascarado; CNPJ fica.
- **TSE:** só as linhas do deputado de referência, mantendo encoding latin-1, separador `;`,
  aspas e CRLF do arquivo original.
- `senado/processo.json`: listas internas (`ordensDoDia`, `autuacoes[].informesLegislativos`...)
  cortadas para 3 itens.
- `camara/error_400_votacoes.json`: corpo do HTTP 400 ao pedir mais de 3 meses em `/votacoes`.

Para atualizar, colete de novo e aplique o mesmo mascaramento. Nunca grave CPF real aqui.

Arquivos em lote da Câmara (Etapas 1 e 2), recortados do CSV original de 2025:

- `camara/cota_2025_jan.csv`: linhas de janeiro de dois deputados (141464 e 204495). CPF do
  deputado, CPF de fornecedor pessoa física e nome de passageiro mascarados.
- `camara/eventos_2025.csv`: três sessões deliberativas (75480 sem lista de presença publicada,
  76033 com lista e sem o deputado 141464, 80835 com ele presente).
- `camara/presenca_2025.csv`: presenças dessas sessões, só do deputado 141464, do 204495 e de
  uma amostra dos demais (ID múltiplo de 50).
- `camara/votacoes_2025.csv` e `camara/votos_2025.csv`: três votações do plenário (uma em que o
  deputado 141464 votou, uma em que não votou, uma simbólica) e os votos só dele, do 204495 e de
  uma amostra dos demais (ID múltiplo de 60).
