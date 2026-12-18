# Konfiguracja pytest dla testów Python.
# Fixtures bazodanowe dla testów SQL (tests/py/test_sql.py) - TYLKO baza testowa.
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]  # katalog pl-preview-bot
ENV_FILE = ROOT / ".env"
SCHEMA_SQL = ROOT / "sql" / "schema.sql"
TEST_DB = "pl_preview_test"
MAINTENANCE_DB = "postgres"

# Git Bash na Windows: Python pisze do potoku w cp1250, co psuje polskie znaki
# w komunikatach (np. "baza testowa niedostępna"). Wymuszamy UTF-8.
for _stream in (sys.__stdout__, sys.__stderr__):
    if (getattr(_stream, "encoding", "") or "").lower().replace("-", "") != "utf8":
        try:
            _stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass

# Zabezpieczenie: testy nigdy nie mogą działać na bazie produkcyjnej.
assert TEST_DB.endswith("_test"), "baza testowa musi mieć sufiks _test"


def _load_env():
    """Wczytuje .env do os.environ (bez nadpisywania i bez wypisywania wartości).
    PGDATABASE i DATABASE_URL są pomijane - nazwa bazy jest zawsze TEST_DB."""
    if not ENV_FILE.exists():
        return
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if key in ("PGDATABASE", "DATABASE_URL"):
            continue
        os.environ.setdefault(key, value.strip().strip('"').strip("'"))


def _conn_params(dbname):
    assert dbname in (TEST_DB, MAINTENANCE_DB), "niedozwolona baza w testach"
    return {
        "host": os.environ.get("PL_TEST_PGHOST") or os.environ.get("PGHOST", "localhost"),
        "port": os.environ.get("PL_TEST_PGPORT") or os.environ.get("PGPORT", "5432"),
        "user": os.environ.get("PGUSER"),
        "password": os.environ.get("PGPASSWORD"),
        "dbname": dbname,
        "connect_timeout": 5,
    }


def _connect(psycopg2, dbname):
    try:
        return psycopg2.connect(**_conn_params(dbname))
    except psycopg2.OperationalError as e:
        # Celowo bez szczegółów połączenia (mogłyby zawierać dane z .env).
        pytest.fail(
            f"baza testowa niedostępna ({dbname}, {type(e).__name__}). "
            "Sprawdź, czy PostgreSQL działa i dane w .env / PL_TEST_PGPORT są poprawne.",
            pytrace=False,
        )


def apply_schema(conn):
    with conn.cursor() as cur:
        cur.execute(SCHEMA_SQL.read_text(encoding="utf-8"))
    conn.commit()


@pytest.fixture(scope="session")
def db():
    """Połączenie z bazą pl_preview_test z czystym schematem z sql/schema.sql."""
    import psycopg2
    from psycopg2 import errors

    _load_env()

    admin = _connect(psycopg2, MAINTENANCE_DB)
    admin.autocommit = True
    try:
        with admin.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (TEST_DB,))
            if cur.fetchone() is None:
                try:
                    cur.execute(f'CREATE DATABASE "{TEST_DB}"')
                except errors.InsufficientPrivilege:
                    pytest.fail(f"brak uprawnień do CREATE DATABASE {TEST_DB} "
                                "- utwórz bazę ręcznie (baza testowa niedostępna)", pytrace=False)
    finally:
        admin.close()

    conn = _connect(psycopg2, TEST_DB)
    with conn.cursor() as cur:
        cur.execute("SELECT current_database()")
        current = cur.fetchone()[0]
        assert current.endswith("_test"), "odmowa: połączono z bazą bez sufiksu _test"
        cur.execute("DROP TABLE IF EXISTS previews, fixtures, matches CASCADE")
    conn.commit()
    apply_schema(conn)
    yield conn
    conn.close()
