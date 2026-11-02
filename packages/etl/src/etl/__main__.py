"""Ponto de entrada do ETL: `python -m etl <comando>`.

- `fetch`: baixa para `data/raw/` (rede).
- `build`: lê só `data/raw/` (nunca a rede) e grava `data/cards/{legislatura}/`.

Câmara, Senado e TSE, para todos os parlamentares da legislatura escolhida.
"""

import argparse

from etl.config import LEGISLATURAS, RAW_DIR


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="etl")
    parser.add_argument("command", choices=("fetch", "build"))
    parser.add_argument("--legislatura", type=int, default=57, choices=sorted(LEGISLATURAS))
    parser.add_argument(
        "--estrito",
        action="store_true",
        help="build falha se faltar algum dado coletado (para a publicação automática)",
    )
    args = parser.parse_args(argv)

    from etl.http import Fetcher

    if args.command == "fetch":
        from etl.camara import coleta as camara
        from etl.senado import coleta as senado
        from etl.tse import coleta as tse

        with Fetcher() as fetcher:
            camara.coletar_lote(fetcher, args.legislatura)
            deputados = camara.coletar_deputados(fetcher, args.legislatura)
            senadores = senado.coletar(fetcher, args.legislatura)
            tse.coletar(fetcher, args.legislatura)
        if deputados or senadores:
            print(
                f"etl fetch: {len(deputados)} deputados e {len(senadores)} senadores com "
                "pendência; rode de novo para completar"
            )
            return 1
        return 0

    from etl import build

    if not any(RAW_DIR.glob("*/*")):
        # Clone novo ou CI sem coleta: não há o que construir, e o site segue com os mocks.
        print("etl build: data/raw/ vazio, nada a construir (rode `pnpm collect` antes)")
        return 0
    with Fetcher(offline=True) as fetcher:
        path, pendencias = build.construir(fetcher, args.legislatura)
    print(f"etl build: {path}")
    if pendencias:
        print(f"etl build: AVISO, {pendencias} pendências de coleta; rode `pnpm collect` e de novo")
        return 1 if args.estrito else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
