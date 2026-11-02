"""Ponto de entrada do ETL: `python -m etl <comando>`.

- `fetch`: baixa para `data/raw/` (rede).
- `build`: lê só `data/raw/` (nunca a rede) e grava `data/cards/{legislatura}/`.

Na Etapa 1 os dois comandos cobrem um deputado (o de referência, por padrão).
"""

import argparse

from etl.config import DEPUTADO_REFERENCIA, LEGISLATURAS, RAW_DIR


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="etl")
    parser.add_argument("command", choices=("fetch", "build"))
    parser.add_argument("--legislatura", type=int, default=57, choices=sorted(LEGISLATURAS))
    parser.add_argument("--deputado", type=int, default=DEPUTADO_REFERENCIA)
    args = parser.parse_args(argv)

    from etl.http import Fetcher

    if args.command == "fetch":
        from etl.camara import coleta

        with Fetcher() as fetcher:
            coleta.coletar_lote(fetcher, args.legislatura)
            coleta.coletar_deputado(fetcher, args.deputado, args.legislatura)
        return 0

    from etl.camara import cartas

    if not any(RAW_DIR.glob("*/*")):
        # Clone novo ou CI sem coleta: não há o que construir, e o site segue com os mocks.
        print("etl build: data/raw/ vazio, nada a construir (rode `pnpm fetch` antes)")
        return 0
    with Fetcher(offline=True) as fetcher:
        path = cartas.gravar(fetcher, args.deputado, args.legislatura)
    print(f"etl build: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
