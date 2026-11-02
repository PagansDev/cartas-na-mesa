"""Caminhos e constantes compartilhadas pelo ETL."""

from dataclasses import dataclass
from datetime import date
from pathlib import Path

# packages/etl/src/etl/config.py -> raiz do monorepo
REPO_ROOT = Path(__file__).resolve().parents[4]
DATA_DIR = REPO_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
CARDS_DIR = DATA_DIR / "cards"

USER_AGENT = "cartas-na-mesa-etl/0.1 (+https://github.com/PagansDev/cartas-na-mesa)"


@dataclass(frozen=True)
class Legislatura:
    numero: int
    inicio: date
    fim: date

    def anos(self, hoje: date | None = None) -> list[int]:
        """Anos civis cobertos pela legislatura que já começaram."""
        ultimo = min(self.fim.year, (hoje or date.today()).year)
        return list(range(self.inicio.year, ultimo + 1))


# Câmara e Senado usam a mesma numeração e as mesmas datas.
LEGISLATURAS = {
    57: Legislatura(57, date(2023, 2, 1), date(2027, 1, 31)),
    58: Legislatura(58, date(2027, 2, 1), date(2031, 1, 31)),
}

# Parlamentares de referência da Etapa 0 (ver SOURCES.md).
DEPUTADO_REFERENCIA = 141464
