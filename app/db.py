import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

SCHEMA_FILE = Path(__file__).with_name("schema.sql")


def get_db_path() -> Path:
    """Return the SQLite file path. Tests can override it with DATABASE_PATH."""
    return Path(os.environ.get("DATABASE_PATH", "data/tasks.db"))


def init_db() -> None:
    """Create the database directory and the tasks table if needed."""
    db_path = get_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    schema = SCHEMA_FILE.read_text(encoding="utf-8")

    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(schema)
    finally:
        conn.close()


@contextmanager
def connection() -> Iterator[sqlite3.Connection]:
    """Open a connection; commit on success, roll back on failure, always close."""
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
