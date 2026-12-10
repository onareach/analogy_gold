"""PostgreSQL connections via psycopg3. Localhost only by project policy."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator
from urllib.parse import urlparse

import psycopg
from psycopg.rows import dict_row

from analogy_gold.settings import get_settings


def _assert_local(url: str) -> None:
    host = urlparse(url).hostname or ""
    if host not in {"127.0.0.1", "localhost", "::1"}:
        raise RuntimeError(
            f"Refusing non-local database host {host!r}. "
            "analogy_gold may only connect to PostgreSQL on this Mac."
        )


def connection_from_url(url: str) -> psycopg.Connection:
    _assert_local(url)
    return psycopg.connect(url, row_factory=dict_row)


@contextmanager
def connect(url: str | None = None) -> Iterator[psycopg.Connection]:
    settings = get_settings()
    conn = connection_from_url(url or settings.database_url)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
