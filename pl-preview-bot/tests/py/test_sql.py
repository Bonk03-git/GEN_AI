"""Testy zapytań SQL węzłów n8n na prawdziwym Postgresie (baza pl_preview_test).

Fixture `db` (conftest.py) tworzy bazę pl_preview_test i czysty schemat.
Dane syntetyczne:
- Alpha: 12 meczów H2H z Beta (2020) + 5 meczów w 2021 (forma liczona z tych 5),
- Beta: tylko mecze z Alpha -> forma z ostatnich 5 H2H,
- Omega: 2 mecze (< 5),
- Alpha vs Omega: brak H2H,
- fixtures w oknie i poza oknem dziś..+6 dni (7 dni), jeden z wpisem w previews.
"""
from datetime import date
from pathlib import Path

import pytest

from conftest import TEST_DB, apply_schema

NODES = Path(__file__).resolve().parents[2] / "n8n" / "nodes"

# H2H Alpha-Beta: miesiąc i (2020), gospodarz: Alpha dla nieparzystych, Beta dla parzystych.
H2H_GOALS = {1: (3, 0), 2: (0, 3), 3: (1, 0), 4: (2, 1), 5: (1, 1), 6: (0, 2),
             7: (0, 1), 8: (2, 2), 9: (2, 0), 10: (1, 0), 11: (3, 1), 12: (0, 0)}
OTHER = [  # (data, gospodarz, gość, gole gosp., gole gości)
    (date(2021, 1, 10), "Alpha", "O1", 2, 0),   # Alpha W
    (date(2021, 2, 10), "O2", "Alpha", 1, 1),   # Alpha D
    (date(2021, 3, 10), "Alpha", "O3", 0, 1),   # Alpha L
    (date(2021, 4, 10), "O4", "Alpha", 0, 3),   # Alpha W
    (date(2021, 5, 10), "Alpha", "O5", 2, 2),   # Alpha D
    (date(2021, 6, 10), "Omega", "O1", 1, 0),   # Omega W
    (date(2021, 7, 10), "O2", "Omega", 3, 1),   # Omega L
]


def _ftr(h, a):
    return "H" if h > a else "A" if h < a else "D"


def _matches():
    rows = []
    for i, (h, a) in H2H_GOALS.items():
        home, away = ("Alpha", "Beta") if i % 2 else ("Beta", "Alpha")
        rows.append((date(2020, i, 15), home, away, h, a))
    return rows + OTHER


@pytest.fixture
def data(db):
    with db.cursor() as cur:
        cur.execute("SELECT current_database()")
        assert cur.fetchone()[0] == TEST_DB
        cur.execute("TRUNCATE previews, fixtures, matches RESTART IDENTITY CASCADE")
        for d, home, away, h, a in _matches():
            cur.execute(
                "INSERT INTO matches (season, match_date, home_team, away_team, fthg, ftag, ftr) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (f"{d.year}/{str(d.year + 1)[2:]}", d, home, away, h, a, _ftr(h, a)))
        fixtures = {}
        for key, offset, kickoff in [("yesterday", -1, "12:00 UTC"), ("today", 0, "20:00 UTC"),
                                     ("tomorrow_with_preview", 1, "15:00 UTC"),
                                     ("plus6", 6, "17:30 UTC"), ("plus7", 7, "14:00 UTC")]:
            cur.execute(
                "INSERT INTO fixtures (match_date, kickoff, home_team, away_team) "
                "VALUES (CURRENT_DATE + %s, %s, %s, %s) RETURNING id",
                (offset, kickoff, f"Home_{key}", f"Away_{key}"))
            fixtures[key] = cur.fetchone()[0]
        cur.execute("INSERT INTO previews (fixture_id, preview, predicted_result) VALUES (%s, %s, 'H')",
                    (fixtures["tomorrow_with_preview"], "gotowa zapowiedź"))
    db.commit()
    return fixtures


def _stats(db, home, away):
    sql = (NODES / "stats_query.sql").read_text(encoding="utf-8")
    sql = sql.replace("$1", "%(home)s").replace("$2", "%(away)s")
    with db.cursor() as cur:
        cur.execute(sql, {"home": home, "away": away})
        form, h2h = cur.fetchone()
    db.rollback()
    return {f["team"]: f for f in (form or [])}, h2h


def _fixtures(db):
    with db.cursor() as cur:
        cur.execute((NODES / "fixtures_query.sql").read_text(encoding="utf-8"))
        cols = [c.name for c in cur.description]
        rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    db.rollback()
    return rows


def test_stats_form_last_5_matches(db, data):
    form, _ = _stats(db, "Alpha", "Beta")
    assert form["Alpha"] == {"team": "Alpha", "played": 5, "wins": 2, "draws": 2, "losses": 1,
                             "goals_for": 8, "goals_against": 4}
    # Beta: ostatnie 5 to mecze H2H z miesięcy 8-12 (D, L, W, L, D)
    assert form["Beta"] == {"team": "Beta", "played": 5, "wins": 1, "draws": 2, "losses": 2,
                            "goals_for": 4, "goals_against": 7}


def test_stats_h2h_last_10_matches(db, data):
    _, h2h = _stats(db, "Alpha", "Beta")
    # z 12 meczów liczy się 10 ostatnich (miesiące 3-12); z 12 Alpha miałaby 6 wygranych
    assert h2h == {"n": 10, "home_team_wins": 4, "draws": 3, "away_team_wins": 3}
    _, h2h_rev = _stats(db, "Beta", "Alpha")
    assert h2h_rev == {"n": 10, "home_team_wins": 3, "draws": 3, "away_team_wins": 4}


def test_stats_team_with_fewer_than_5_matches(db, data):
    form, _ = _stats(db, "Omega", "Alpha")
    # zapytanie zwraca formę z tylu meczów, ile jest (played < 5), bez dopełniania
    assert form["Omega"] == {"team": "Omega", "played": 2, "wins": 1, "draws": 0, "losses": 1,
                             "goals_for": 2, "goals_against": 3}


def test_stats_team_without_matches_missing_from_form(db, data):
    form, _ = _stats(db, "Nobody", "Alpha")
    # drużyna bez meczów w ogóle nie występuje w "form" (build_prompt rzuca wtedy "Brak danych")
    assert "Nobody" not in form and "Alpha" in form


def test_stats_no_h2h_returns_zeros(db, data):
    _, h2h = _stats(db, "Alpha", "Omega")
    assert h2h == {"n": 0, "home_team_wins": 0, "draws": 0, "away_team_wins": 0}


def test_fixtures_returns_window_today_to_plus_6(db, data):
    ids = [r["id"] for r in _fixtures(db)]
    assert ids == [data["today"], data["plus6"]]  # posortowane po dacie


def test_fixtures_skips_fixture_with_preview(db, data):
    ids = [r["id"] for r in _fixtures(db)]
    assert data["tomorrow_with_preview"] not in ids


def test_fixtures_excludes_outside_window(db, data):
    ids = [r["id"] for r in _fixtures(db)]
    assert data["yesterday"] not in ids and data["plus7"] not in ids


def test_fixtures_row_format(db, data):
    row = _fixtures(db)[0]
    assert set(row) == {"id", "match_date", "kickoff", "home_team", "away_team"}
    with db.cursor() as cur:
        cur.execute("SELECT CURRENT_DATE::text")
        assert row["match_date"] == cur.fetchone()[0]  # match_date jako tekst
    db.rollback()
    assert row["kickoff"] == "20:00 UTC"


def _schedule_check(db):
    with db.cursor() as cur:
        cur.execute((NODES / "schedule_check.sql").read_text(encoding="utf-8"))
        cols = [c.name for c in cur.description]
        rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    db.rollback()
    assert len(rows) == 1  # zawsze jeden wiersz, inaczej workflow by się zatrzymał
    return rows[0]


def test_schedule_check_reports_skipped_fixture(db, data):
    r = _schedule_check(db)
    assert r["total"] == 3 and len(_fixtures(db)) == 2  # to samo okno w obu zapytaniach
    assert len(r["skipped"]) == 1
    assert r["skipped"][0].startswith("Home_tomorrow_with_preview - Away_tomorrow_with_preview (")


def test_schedule_check_teams_without_match(db, data):
    with db.cursor() as cur:
        cur.execute("INSERT INTO fixtures (match_date, home_team, away_team) VALUES (CURRENT_DATE, 'Alpha', 'O1')")
    db.commit()
    r = _schedule_check(db)
    # tylko drużyny z ostatniego sezonu (Beta grała wyłącznie w 2020)
    assert r["teams_without_match"] == ["O2", "O3", "O4", "O5", "Omega"]


def test_schedule_check_empty_schedule(db, data):
    with db.cursor() as cur:
        cur.execute("TRUNCATE previews, fixtures CASCADE")
    db.commit()
    r = _schedule_check(db)
    assert r["total"] == 0 and r["skipped"] == []


def test_schema_idempotent(db):
    apply_schema(db)
    apply_schema(db)
    with db.cursor() as cur:
        cur.execute("SELECT table_name FROM information_schema.tables "
                    "WHERE table_schema = 'public' ORDER BY table_name")
        assert [r[0] for r in cur.fetchall()] == ["fixtures", "matches", "previews"]
    db.rollback()
