"""SQLite connection helpers and path resolution."""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path

# Repo root is two levels up from this file: backend/app/db.py -> repo root.
REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = REPO_ROOT / "data" / "cards.db"
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def db_path() -> Path:
    """Location of the SQLite database (override with MTGDECKS_DB)."""
    return Path(os.environ.get("MTGDECKS_DB", DEFAULT_DB))


def connect(path: Path | None = None) -> sqlite3.Connection:
    """Open a connection with sane pragmas and Row access."""
    p = path or db_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(p)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def apply_schema(conn: sqlite3.Connection) -> None:
    """Create/refresh tables from schema.sql, then apply column migrations."""
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    migrate(conn)


def migrate(conn: sqlite3.Connection) -> None:
    """Idempotent column migrations for the decks table (it is created with
    `IF NOT EXISTS`, so new columns won't appear on already-existing DBs)."""
    cols = {r[1] for r in conn.execute("PRAGMA table_info(decks)")}
    if not cols:
        return  # decks table doesn't exist yet — schema.sql will create it
    if "has_sideboard" not in cols:
        conn.execute("ALTER TABLE decks ADD COLUMN has_sideboard INTEGER NOT NULL DEFAULT 1")
        conn.commit()
