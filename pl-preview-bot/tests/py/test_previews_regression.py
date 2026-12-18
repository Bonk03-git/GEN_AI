"""Regresja punktu 4: usunięcie fixture nie może kasować zapowiedzi (previews).

Działa wyłącznie na bazie pl_preview_test (fixture `db` z conftest.py).
"""
from datetime import date

from conftest import TEST_DB, apply_schema

OLD_SCHEMA = """
CREATE TABLE fixtures (
    id SERIAL PRIMARY KEY, match_date DATE NOT NULL, kickoff TEXT,
    home_team TEXT NOT NULL, away_team TEXT NOT NULL,
    UNIQUE (match_date, home_team, away_team));
CREATE TABLE previews (
    id SERIAL PRIMARY KEY,
    fixture_id INT REFERENCES fixtures(id) ON DELETE CASCADE,
    preview TEXT NOT NULL,
    predicted_result CHAR(1) CHECK (predicted_result IN ('H','D','A')),
    confidence TEXT, attempts SMALLINT NOT NULL DEFAULT 1, model TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now());
"""


def _assert_test_db(cur):
    cur.execute("SELECT current_database()")
    assert cur.fetchone()[0] == TEST_DB


def _fk_deltypes(cur):
    cur.execute("SELECT confdeltype FROM pg_constraint "
                "WHERE conrelid = 'previews'::regclass AND contype = 'f'")
    return [r[0] for r in cur.fetchall()]


def test_deleting_fixture_keeps_preview(db):
    with db.cursor() as cur:
        _assert_test_db(cur)
        cur.execute("TRUNCATE previews, fixtures, matches RESTART IDENTITY CASCADE")
        cur.execute("INSERT INTO fixtures (match_date, kickoff, home_team, away_team) "
                    "VALUES (CURRENT_DATE - 2, '15:00 UTC', 'Arsenal', 'Chelsea') RETURNING id, match_date")
        fixture_id, match_date = cur.fetchone()
        # tak jak zapisuje węzeł n8n "Zapisz zapowiedź w bazie"
        cur.execute("INSERT INTO previews (fixture_id, preview, predicted_result, confidence, attempts, model, "
                    "match_date, home_team, away_team) VALUES (%s, 'tekst', 'H', 'medium', 1, 'm', %s, %s, %s)",
                    (fixture_id, match_date.isoformat(), "Arsenal", "Chelsea"))
        # tak jak import_data.py
        cur.execute("DELETE FROM fixtures WHERE match_date < CURRENT_DATE")
        assert cur.rowcount == 1
        cur.execute("SELECT fixture_id, match_date, home_team, away_team, preview FROM previews")
        rows = cur.fetchall()
    db.commit()
    assert rows == [(None, match_date, "Arsenal", "Chelsea", "tekst")]


def test_migration_from_old_schema(db):
    with db.cursor() as cur:
        _assert_test_db(cur)
        cur.execute("DROP TABLE IF EXISTS previews, fixtures, matches CASCADE")
        cur.execute(OLD_SCHEMA)
        cur.execute("INSERT INTO fixtures (match_date, kickoff, home_team, away_team) "
                    "VALUES ('2026-12-20', '17:30 UTC', 'Liverpool', 'Everton') RETURNING id")
        fixture_id = cur.fetchone()[0]
        cur.execute("INSERT INTO previews (fixture_id, preview) VALUES (%s, 'stara zapowiedź')", (fixture_id,))
        assert _fk_deltypes(cur) == ["c"]  # stary schemat: CASCADE
    db.commit()

    apply_schema(db)  # migracja
    apply_schema(db)  # drugi raz - idempotentność

    with db.cursor() as cur:
        assert _fk_deltypes(cur) == ["n"]  # jeden FK, ON DELETE SET NULL
        cur.execute("SELECT column_name FROM information_schema.columns "
                    "WHERE table_name = 'previews' AND column_name IN ('match_date', 'home_team', 'away_team')")
        assert {r[0] for r in cur.fetchall()} == {"match_date", "home_team", "away_team"}
        cur.execute("SELECT fixture_id, match_date, home_team, away_team FROM previews")
        assert cur.fetchall() == [(fixture_id, date(2026, 12, 20), "Liverpool", "Everton")]
        # po migracji usunięcie fixture zostawia zapowiedź
        cur.execute("DELETE FROM fixtures WHERE id = %s", (fixture_id,))
        cur.execute("SELECT fixture_id, home_team FROM previews")
        assert cur.fetchall() == [(None, "Liverpool")]
    db.rollback()
