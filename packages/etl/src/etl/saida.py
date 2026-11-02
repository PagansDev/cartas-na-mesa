"""Gravação de `data/cards/`: JSON compacto, UTF-8, determinístico."""

import json
from pathlib import Path

from pydantic import BaseModel


def gravar_json(path: Path, modelo: BaseModel | list[BaseModel]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = (
        [m.model_dump(mode="json") for m in modelo]
        if isinstance(modelo, list)
        else modelo.model_dump(mode="json")
    )
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", "utf-8")
