# Cartas na Mesa

Site estático que mostra cada parlamentar federal (deputados e senadores) como uma carta de super trunfo, com notas por área de atuação calculadas só a partir de dados oficiais (Câmara, Senado e TSE), e cada número com link para a fonte. O foco é a coerência entre discurso e prática, sem medir ideologia. O contexto completo está em [`HANDSOFF.md`](./HANDSOFF.md).

## Estrutura

```
apps/web/        Frontend (React + Vite), lê os JSONs de data/cards
packages/etl/    Pipeline em Python (uv): coleta, normalização e scores
data/raw/        Respostas brutas das APIs (cache local, fora do git)
data/cards/      JSON por parlamentar gerado pelo ETL
```

## Pré-requisitos

- Node.js >= 22.22
- pnpm 12
- Python 3.12 (o uv instala se não houver)
- [uv](https://docs.astral.sh/uv/)

## Instalação

```sh
pnpm install
(cd packages/etl && uv sync)
```

## Comandos

| Comando | O que faz |
| --- | --- |
| `pnpm collect` | Baixa os dados das APIs oficiais para `data/raw` (nunca usa cache do Turbo) |
| `pnpm build` | Roda o ETL (`data/raw` → `data/cards`) e depois o build do site |
| `pnpm test` | Roda os testes de todos os pacotes |
| `pnpm lint` | Lint e checagem de formatação (Ruff no ETL) |
| `pnpm dev` | Servidor de desenvolvimento do site |

Para rodar só um pacote: `pnpm turbo run test --filter=etl`.
