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
