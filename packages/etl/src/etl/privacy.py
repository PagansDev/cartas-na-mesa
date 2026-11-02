"""Dados pessoais (LGPD): o CPF nunca sai daqui em claro.

Um SHA-256 puro de CPF é reversível por força bruta (só ~10^9 CPFs válidos), então o hash é um
HMAC com chave secreta. A chave vem de `CPF_HASH_KEY`, fica fora do repositório e precisa ser a
mesma em todas as execuções, senão o cruzamento Câmara/Senado × TSE quebra.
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
