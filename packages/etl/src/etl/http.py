"""Cliente HTTP do ETL: retries com backoff, ritmo mínimo entre requisições e cache bruto.

Toda resposta é gravada em `data/raw/` antes de qualquer transformação, junto com a URL e o
`fetched_at`. Reprocessar nunca exige baixar de novo: com o cache presente, nada sai para a rede.
"""

import hashlib
import json
import random
import threading
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlencode, urlsplit

import httpx

from etl.config import RAW_DIR, USER_AGENT

RETRY_STATUS = {429, 500, 502, 503, 504}


class SemCache(RuntimeError):
    """Modo offline (build) e a resposta não está em `data/raw/`: a coleta não chegou lá."""


@dataclass(frozen=True)
class Cached:
    """Corpo de uma resposta e de onde/quando veio."""

    url: str
    fetched_at: str
    body: Any


def now_iso() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def full_url(url: str, params: dict[str, Any] | None = None) -> str:
    if not params:
        return url
    return f"{url}?{urlencode(sorted(params.items()), doseq=True)}"


def cache_path(url: str, raw_dir: Path = RAW_DIR, suffix: str = ".json") -> Path:
    """`data/raw/{host}/{caminho}/{hash da query}.json`, legível e estável."""
    parts = urlsplit(url)
    base = raw_dir / parts.netloc / parts.path.strip("/")
    key = hashlib.sha1(parts.query.encode()).hexdigest()[:16] if parts.query else "index"
    return base / f"{key}{suffix}"


class Fetcher:
    def __init__(
        self,
        raw_dir: Path = RAW_DIR,
        *,
        min_interval: float = 0.25,
        max_attempts: int = 6,
        timeout: float = 60.0,
        offline: bool = False,
        client: httpx.Client | None = None,
    ) -> None:
        self.raw_dir = raw_dir
        self.min_interval = min_interval
        self.max_attempts = max_attempts
        self.offline = offline
        self._last_request = 0.0
        self._lock = threading.Lock()  # o ritmo mínimo vale para todas as threads juntas
        self._client = client or httpx.Client(
            timeout=timeout,
            follow_redirects=True,
            headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "Fetcher":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    # -- rede ---------------------------------------------------------------------------------

    def _pace(self) -> None:
        with self._lock:
            wait = self.min_interval - (time.monotonic() - self._last_request)
            if wait > 0:
                time.sleep(wait)
            self._last_request = time.monotonic()

    def _backoff(self, attempt: int, response: httpx.Response | None) -> float:
        # `retry-after` só vale para 429/503: a Câmara manda `retry-after: 30` em toda resposta.
        if response is not None and response.status_code in {429, 503}:
            retry_after = response.headers.get("retry-after", "")
            if retry_after.isdigit():
                return min(float(retry_after), 120.0)
        return min(2.0**attempt, 60.0) + random.uniform(0, 1)

    def _send(self, url: str, *, stream_to: Path | None = None) -> httpx.Response | None:
        if self.offline:
            raise SemCache(f"modo offline e sem cache para {url}")
        last_error: Exception | None = None
        for attempt in range(1, self.max_attempts + 1):
            self._pace()
            response = None
            try:
                if stream_to is None:
                    response = self._client.get(url)
                else:
                    with self._client.stream("GET", url) as response:
                        if response.status_code == 200:
                            tmp = stream_to.with_suffix(stream_to.suffix + ".part")
                            tmp.parent.mkdir(parents=True, exist_ok=True)
                            with tmp.open("wb") as f:
                                for chunk in response.iter_bytes(1 << 20):
                                    f.write(chunk)
                            tmp.replace(stream_to)
                            return response
                if response.status_code not in RETRY_STATUS:
                    response.raise_for_status()
                    return response
                last_error = httpx.HTTPStatusError(
                    f"HTTP {response.status_code}", request=response.request, response=response
                )
            except (httpx.TransportError, httpx.TimeoutException) as e:
                last_error = e
            if attempt < self.max_attempts:
                time.sleep(self._backoff(attempt, response))
        raise RuntimeError(f"falhou após {self.max_attempts} tentativas: {url}") from last_error

    # -- API pública --------------------------------------------------------------------------

    def get_json(
        self, url: str, params: dict[str, Any] | None = None, *, refresh: bool = False
    ) -> Cached:
        """GET com cache. Erros 4xx não são gravados no cache e sobem como exceção."""
        url = full_url(url, params)
        path = cache_path(url, self.raw_dir)
        if path.exists() and not refresh:
            stored = json.loads(path.read_text(encoding="utf-8"))
            return Cached(stored["url"], stored["fetched_at"], stored["body"])

        response = self._send(url)
        assert response is not None
        response.raise_for_status()
        cached = Cached(url, now_iso(), response.json())
        path.parent.mkdir(parents=True, exist_ok=True)
        envelope = {"url": cached.url, "fetched_at": cached.fetched_at, "body": cached.body}
        # Escrita atômica: uma coleta interrompida nunca deixa JSON pela metade no cache.
        tmp = path.with_name(f"{path.name}.{threading.get_ident()}.part")
        tmp.write_text(json.dumps(envelope, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)
        return cached

    def download(self, url: str, *, refresh: bool = False) -> tuple[Path, str]:
        """Baixa um arquivo (em lote) para `data/raw/`. Devolve o caminho e o `fetched_at`."""
        parts = urlsplit(url)
        path = self.raw_dir / parts.netloc / parts.path.strip("/")
        meta = path.with_name(path.name + ".meta.json")
        if path.exists() and meta.exists() and not refresh:
            return path, json.loads(meta.read_text(encoding="utf-8"))["fetched_at"]

        response = self._send(url, stream_to=path)
        fetched_at = now_iso()
        # Arquivos regerados pela fonte (ex.: ZIPs do TSE) mudam sem mudar de URL: o
        # Last-Modified diz qual versão foi usada.
        last_modified = response.headers.get("last-modified") if response else None
        meta.write_text(
            json.dumps({"url": url, "fetched_at": fetched_at, "last_modified": last_modified}),
            encoding="utf-8",
        )
        return path, fetched_at
