from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from .config import DATABASE_URL

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def _has_column(conn, table: str, column: str) -> bool:
    rows = conn.exec_driver_sql(f"PRAGMA table_info({table})").fetchall()
    for r in rows:
        # SQLite PRAGMA table_info columns: cid, name, type, notnull, dflt_value, pk
        name = r[1] if len(r) > 1 else None
        if name == column:
            return True
    return False

def _add_missing_column(conn, table: str, column: str, ddl: str):
    if not _has_column(conn, table, column):
        conn.exec_driver_sql(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")

def init_db():
    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        conn.exec_driver_sql("PRAGMA foreign_keys=ON")
        try:
            _add_missing_column(conn, "apis", "project_id", "INTEGER")
        except Exception:
            pass
        try:
            _add_missing_column(conn, "apis", "module", "TEXT")
        except Exception:
            pass
        try:
            _add_missing_column(conn, "apis", "path", "TEXT")
        except Exception:
            pass
        try:
            _add_missing_column(conn, "apis", "method", "TEXT")
        except Exception:
            pass
        try:
            _add_missing_column(conn, "apis", "summary", "TEXT")
        except Exception:
            pass
        try:
            _add_missing_column(conn, "graphs", "field_id", "INTEGER")
        except Exception:
            pass
        try:
            _add_missing_column(conn, "jobs", "stage", "TEXT")
        except Exception:
            pass