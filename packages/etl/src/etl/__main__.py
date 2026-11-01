"""Ponto de entrada do ETL: `python -m etl <comando>`."""

import argparse

COMMANDS = ("fetch", "build")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="etl")
    parser.add_argument("command", choices=COMMANDS)
    args = parser.parse_args(argv)
    # Placeholder: os comandos ainda não fazem nada.
    print(f"etl {args.command}: not implemented yet")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
