"""Database configuration helpers reading credentials strictly from environment / .env."""

from __future__ import annotations

import os
from pathlib import Path

from sqlalchemy import Engine, create_engine


def load_dotenv_if_present(env_path: Path = Path(".env")) -> None:
    """Populate missing ``os.environ`` keys from a local ``.env`` file.

    Existing process environment variables take precedence. Secrets are never
    logged or printed.
    """
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def get_database_url(env_path: Path = Path(".env")) -> str:
    """Build SQLAlchemy PostgreSQL+psycopg URL from environment variables.

    Args:
        env_path: Optional path to ``.env`` file.

    Returns:
        Database connection URL string.
    """
    load_dotenv_if_present(env_path)
    explicit = os.environ.get("DATABASE_URL", "").strip()
    if explicit:
        return explicit

    user = os.environ.get("POSTGRES_USER", "aquatrace")
    password = os.environ.get("POSTGRES_PASSWORD", "")
    host = os.environ.get("POSTGRES_HOST", "localhost")
    port = os.environ.get("POSTGRES_PORT", "5432")
    db_name = os.environ.get("POSTGRES_DB", "aquatrace")
    return f"postgresql+psycopg://{user}:{password}@{host}:{port}/{db_name}"


def create_db_engine(database_url: str | None = None) -> Engine:
    """Create a SQLAlchemy ``Engine`` with ``pool_pre_ping=True``.

    Args:
        database_url: Optional explicit URL; defaults to ``get_database_url()``.

    Returns:
        Configured SQLAlchemy ``Engine``.
    """
    url = database_url or get_database_url()
    return create_engine(url, pool_pre_ping=True, future=True)
