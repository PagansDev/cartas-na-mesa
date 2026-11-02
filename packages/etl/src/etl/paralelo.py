"""Coleta em paralelo e tolerante a falhas, usada pelas duas casas."""

import threading
from concurrent.futures import ThreadPoolExecutor


def em_paralelo(nome: str, fn, ids: list[int], log, workers: int, desistir_apos: int) -> list[int]:
    """Roda `fn` para cada deputado; falha em um não derruba os outros.

    Se `desistir_apos` falhas seguidas acontecerem, o endpoint provavelmente está fora do ar:
    o resto é pulado em vez de gastar minutos de retries por deputado. Devolve quem faltou.
    """
    falhas: list[int] = []
    seguidas = 0
    lock = threading.Lock()

    def um(dep: int) -> None:
        nonlocal seguidas
        if seguidas >= desistir_apos:
            with lock:
                falhas.append(dep)
            return
        try:
            fn(dep)
        except Exception as e:  # noqa: BLE001 - qualquer falha vira pendência, não aborto
            with lock:
                falhas.append(dep)
                seguidas += 1
            log(f"{nome} {dep}: {e}")
        else:
            with lock:
                seguidas = 0

    with ThreadPoolExecutor(workers) as pool:
        for i, _ in enumerate(pool.map(um, ids), 1):
            if i % 100 == 0 or i == len(ids):
                log(f"{nome}: {i}/{len(ids)} ({len(falhas)} pendentes)")
    return sorted(falhas)
