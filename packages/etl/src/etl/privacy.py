"""Dados pessoais (LGPD): o CPF nunca sai daqui em claro.

Um SHA-256 puro de CPF é reversível por força bruta (só ~10^9 CPFs válidos), então o hash é um
HMAC com chave secreta. Quem chama passa a chave; sem ela, vale `CPF_HASH_KEY`.

O cruzamento com o TSE (`etl.tse.cruzamento`) usa uma chave aleatória por execução: nem o CPF nem
o hash saem do processo do build, então não há chave para guardar nem para vazar. Uma chave fixa
em `CPF_HASH_KEY` só é necessária se algum dia o hash precisar ser comparado entre execuções.
"""

import hashlib
import hmac
import os
import re


def cpf_hash(cpf: str | None, key: str | None = None) -> str | None:
    digits = re.sub(r"\D", "", cpf or "")
    if len(digits) != 11 or digits == "0" * 11:
        return None
    key = key or os.environ.get("CPF_HASH_KEY")
    if not key:
        raise RuntimeError("defina CPF_HASH_KEY (chave secreta do hash de CPF, fora do git)")
    return hmac.new(key.encode(), digits.encode(), hashlib.sha256).hexdigest()
