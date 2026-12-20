"""Shared SQLite database connection and initialization helpers.

All backend modules MUST use `get_connection()` from this file.
Do not use SQLAlchemy, SQLModel, or any ORM.
"""

from contextlib import contextmanager
from pathlib import Path
import os
import sqlite3
from typing import Iterator

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = BASE_DIR / "data" / "database.db"
SCHEMA_PATH = BASE_DIR / "schema.sql"


def get_database_path() -> Path:
    """Return the active SQLite database path.

    Can be overridden via the `DATABASE_PATH` environment variable
    (used by pytest fixtures for temporary test databases).
    """
    env_path = os.getenv("DATABASE_PATH")
    return Path(env_path) if env_path else DEFAULT_DB_PATH


def get_connection(db_path: str | Path | None = None) -> sqlite3.Connection:
    """Open and return a configured SQLite connection.

    - Uses `sqlite3.Row` so rows support dict-like column access.
    - Enables `PRAGMA foreign_keys = ON`.
    - Sets a 5s busy timeout to reduce lock errors under concurrent requests.
    """
    target_path = Path(db_path) if db_path is not None else get_database_path()
    target_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(target_path), timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def db_session(db_path: str | Path | None = None) -> Iterator[sqlite3.Connection]:
    """Context manager yielding a connection with automatic commit/rollback/close."""
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: str | Path | None = None) -> None:
    """Initialize database tables and indexes from `schema.sql`."""
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with get_connection(db_path) as conn:
        conn.executescript(schema_sql)
        conn.commit()
