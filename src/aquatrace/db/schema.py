"""Schema initialization utilities for PostgreSQL + PostGIS (SRS Section 17)."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import Connection, Engine, text


def apply_schema(
    engine: Engine,
    schema_path: Path = Path("sql/schema.sql"),
) -> None:
    """Execute ``sql/schema.sql`` inside a transaction to ensure all 13 tables exist.

    Args:
        engine: SQLAlchemy ``Engine`` connected to PostgreSQL + PostGIS.
        schema_path: Path to DDL SQL file.
    """
    if not schema_path.exists():
        raise FileNotFoundError(f"Schema SQL file not found: {schema_path}")
    ddl = schema_path.read_text(encoding="utf-8")
    with engine.begin() as conn:
        _exec_raw_ddl(conn, ddl)


def _exec_raw_ddl(conn: Connection, ddl: str) -> None:
    """Execute multi-statement DDL using the underlying DBAPI connection."""
    raw_conn = conn.connection
    with raw_conn.cursor() as cur:
        cur.execute(ddl)


def verify_schema_tables(engine: Engine) -> list[str]:
    """Return sorted list of base tables present in the ``public`` schema."""
    query = text(
        """
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'public'
          AND table_type = 'BASE TABLE'
        ORDER BY table_name
        """
    )
    with engine.connect() as conn:
        return [row[0] for row in conn.execute(query)]
