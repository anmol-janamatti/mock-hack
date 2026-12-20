"""Shared pytest fixtures using an isolated temporary SQLite database.

All agent test suites automatically inherit `temp_db` and `client`.
"""

from pathlib import Path
import sys
import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from database import get_connection, init_db
from main import app


@pytest.fixture()
def temp_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Create a fresh temporary SQLite database for each test."""
    db_file = tmp_path / "test_scheduler.db"
    monkeypatch.setenv("DATABASE_PATH", str(db_file))
    init_db(db_file)
    return db_file


@pytest.fixture()
def db_conn(temp_db: Path):
    """Provide an open sqlite3.Connection pointing to the temporary test DB."""
    conn = get_connection(temp_db)
    try:
        yield conn
    finally:
        conn.close()


@pytest.fixture()
def client(temp_db: Path):
    """Provide a FastAPI TestClient wired to the temporary test DB."""
    with TestClient(app) as test_client:
        yield test_client
