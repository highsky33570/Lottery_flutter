from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import settings

engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False} if settings.database_url.startswith("sqlite") else {},
)


@event.listens_for(engine, "connect")
def _sqlite_pragma(dbapi_conn, _):
    if settings.database_url.startswith("sqlite"):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    from . import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _migrate_sqlite_columns()


def _migrate_sqlite_columns() -> None:
    """Add columns introduced after first deploy (SQLite has no ALTER IF NOT EXISTS)."""
    if not settings.database_url.startswith("sqlite"):
        return
    alters = [
        ("scrape_settings", "sync_scope", "VARCHAR(32) DEFAULT 'all'"),
        ("scrape_settings", "sync_codes", "VARCHAR(512)"),
        ("scrape_settings", "interval_seconds", "INTEGER DEFAULT 15"),
    ]
    with engine.begin() as conn:
        for table, column, ddl in alters:
            rows = conn.exec_driver_sql(f"PRAGMA table_info({table})").fetchall()
            existing = {r[1] for r in rows}
            if column not in existing:
                conn.exec_driver_sql(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")
                if column == "interval_seconds":
                    # Old defaults (10 min / 15s) are too slow — force ~1s near-real-time.
                    conn.exec_driver_sql(
                        "UPDATE scrape_settings SET interval_seconds = 1 "
                        "WHERE interval_seconds IS NULL OR interval_seconds <= 0 "
                        "OR interval_seconds >= 15 OR interval_minutes >= 10"
                    )
