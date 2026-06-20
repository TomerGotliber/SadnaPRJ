"""Oracle connection pool and small query helpers (python-oracledb, thin mode)."""

from contextlib import contextmanager
from typing import Any, Iterator

import oracledb

from . import config

# Return CLOB/BLOB columns as plain str/bytes instead of LOB locator objects.
oracledb.defaults.fetch_lobs = False

_pool: "oracledb.ConnectionPool | None" = None


def init_pool() -> None:
    """Create the global connection pool. Call once at application startup."""
    global _pool
    if _pool is not None:
        return
    _pool = oracledb.create_pool(
        user=config.ORACLE_USER,
        password=config.ORACLE_PASSWORD,
        dsn=config.ORACLE_DSN,
        min=config.POOL_MIN,
        max=config.POOL_MAX,
        increment=1,
    )


def close_pool() -> None:
    global _pool
    if _pool is not None:
        _pool.close(force=True)
        _pool = None


@contextmanager
def get_conn() -> Iterator["oracledb.Connection"]:
    """Acquire a pooled connection for the duration of the context."""
    if _pool is None:
        raise RuntimeError("Connection pool is not initialised")
    conn = _pool.acquire()
    try:
        yield conn
    finally:
        _pool.release(conn)


def db_conn() -> Iterator["oracledb.Connection"]:
    """FastAPI dependency that yields a pooled connection."""
    with get_conn() as conn:
        yield conn


def rows_as_dicts(cursor: "oracledb.Cursor") -> list[dict[str, Any]]:
    """Materialise a cursor's rows as a list of lower-cased-key dicts."""
    cols = [d[0].lower() for d in cursor.description]
    return [dict(zip(cols, row)) for row in cursor.fetchall()]


def fetch_all(conn: "oracledb.Connection", sql: str, params: Any = None) -> list[dict[str, Any]]:
    with conn.cursor() as cur:
        cur.execute(sql, params or {})
        return rows_as_dicts(cur)


def fetch_one(conn: "oracledb.Connection", sql: str, params: Any = None) -> dict[str, Any] | None:
    rows = fetch_all(conn, sql, params)
    return rows[0] if rows else None


def fetch_scalar(conn: "oracledb.Connection", sql: str, params: Any = None) -> Any:
    with conn.cursor() as cur:
        cur.execute(sql, params or {})
        row = cur.fetchone()
        return row[0] if row else None
