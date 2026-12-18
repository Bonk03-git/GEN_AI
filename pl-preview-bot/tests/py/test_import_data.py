"""Testy jednostkowe scripts/import_data.py - bez sieci i bez bazy."""
import socket
import sys
from pathlib import Path
from unittest import mock

import pytest

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import import_data  # noqa: E402  (import modułu nie łączy się z siecią ani bazą)

MAX_ATTEMPTS = 4  # range(4) w import_data.api_get


def _no_network(*args, **kwargs):
    raise RuntimeError("Połączenia sieciowe są zablokowane w testach")


@pytest.fixture(autouse=True)
def isolation(monkeypatch):
    """Blokuje sieć i bazę; po teście sprawdza, że psycopg2.connect nie był wywołany."""
    monkeypatch.setattr(socket.socket, "connect", _no_network)
    monkeypatch.setattr(socket, "create_connection", _no_network)
    pg_connect = mock.Mock(side_effect=RuntimeError("psycopg2.connect zablokowane w testach"))
    monkeypatch.setattr(import_data.psycopg2, "connect", pg_connect)
    yield
    pg_connect.assert_not_called()


@pytest.fixture
def sleep(monkeypatch):
    s = mock.Mock()
    monkeypatch.setattr(import_data.time, "sleep", s)
    return s


def _resp(status, json_data=None, headers=None, text=""):
    r = mock.Mock()
    r.status_code = status
    r.json.return_value = json_data
    r.headers = headers or {}
    r.text = text
    return r


def _match(status="FINISHED", home=2, away=1, winner="HOME_TEAM",
           utc="2024-08-17T14:00:00Z", home_team=None, away_team=None):
    return {
        "status": status,
        "utcDate": utc,
        "homeTeam": home_team or {"name": "Arsenal FC", "shortName": "Arsenal"},
        "awayTeam": away_team or {"name": "Chelsea FC", "shortName": "Chelsea"},
        "score": {"winner": winner, "fullTime": {"home": home, "away": away}},
    }


# --- team -----------------------------------------------------------------

def test_team_uses_short_name():
    assert import_data.team({"name": "Arsenal FC", "shortName": "Arsenal"}) == "Arsenal"


def test_team_falls_back_to_name_when_short_name_missing_or_empty():
    assert import_data.team({"name": "Arsenal FC"}) == "Arsenal FC"
    assert import_data.team({"name": "Arsenal FC", "shortName": None}) == "Arsenal FC"
    assert import_data.team({"name": "Arsenal FC", "shortName": ""}) == "Arsenal FC"


# --- finished_rows --------------------------------------------------------

def test_finished_rows_finished_match_mapped_to_row():
    rows = import_data.finished_rows({"matches": [_match()]}, "2024/25")
    assert rows == [("2024/25", "2024-08-17", "Arsenal", "Chelsea", 2, 1, "H")]


def test_finished_rows_maps_winner_to_ftr():
    data = {"matches": [_match(winner="AWAY_TEAM", home=0, away=1),
                        _match(winner="DRAW", home=1, away=1)]}
    assert [r[6] for r in import_data.finished_rows(data, "2024/25")] == ["A", "D"]


@pytest.mark.parametrize("status", ["SCHEDULED", "TIMED", "IN_PLAY", "PAUSED", "POSTPONED"])
def test_finished_rows_skips_not_finished_match(status):
    assert import_data.finished_rows({"matches": [_match(status=status)]}, "2024/25") == []


def test_finished_rows_skips_match_without_result():
    no_score = _match(home=None, away=None, winner=None)
    no_winner = _match(winner=None)
    no_home_goals = _match(home=None, winner="HOME_TEAM")  # winner ustawiony, brak fullTime.home
    assert import_data.finished_rows({"matches": [no_score, no_winner, no_home_goals]}, "2024/25") == []


def test_finished_rows_empty_or_missing_matches():
    assert import_data.finished_rows({}, "2024/25") == []
    assert import_data.finished_rows({"matches": []}, "2024/25") == []


# --- fixture_rows ---------------------------------------------------------

@pytest.mark.parametrize("status", ["SCHEDULED", "TIMED"])
def test_fixture_rows_accepts_scheduled_and_timed(status):
    m = _match(status=status, utc="2026-12-20T17:30:00Z")
    assert import_data.fixture_rows({"matches": [m]}) == [("2026-12-20", "17:30 UTC", "Arsenal", "Chelsea")]


@pytest.mark.parametrize("status", ["FINISHED", "IN_PLAY", "POSTPONED", "CANCELLED"])
def test_fixture_rows_skips_status_other_than_scheduled_timed(status):
    assert import_data.fixture_rows({"matches": [_match(status=status)]}) == []


def test_fixture_rows_kickoff_format_and_team_fallback():
    m = _match(status="TIMED", utc="2026-01-01T09:05:00Z",
               home_team={"name": "Brighton & Hove Albion FC"})
    assert import_data.fixture_rows({"matches": [m]}) == [
        ("2026-01-01", "09:05 UTC", "Brighton & Hove Albion FC", "Chelsea")]


# --- api_get --------------------------------------------------------------

def test_api_get_200_returns_json(sleep):
    payload = {"matches": [1]}
    with mock.patch.object(import_data.requests, "get", return_value=_resp(200, payload)) as get:
        assert import_data.api_get({"season": 2024}, "TOKEN") == payload
    assert get.call_count == 1
    _, kwargs = get.call_args
    assert kwargs["headers"] == {"X-Auth-Token": "TOKEN"}
    assert kwargs["params"] == {"season": 2024}
    sleep.assert_not_called()


def test_api_get_429_sleeps_then_retries(sleep):
    payload = {"matches": []}
    responses = [_resp(429, headers={"X-RequestCounter-Reset": "5"}), _resp(200, payload)]
    calls = []  # (próba, ile razy sleep był wywołany przed nią)

    def fake_get(*args, **kwargs):
        calls.append(("get", sleep.call_count))
        return responses.pop(0)

    with mock.patch.object(import_data.requests, "get", side_effect=fake_get) as get:
        assert import_data.api_get({}, "T") == payload
    assert get.call_count == 2
    sleep.assert_called_once_with(6)  # X-RequestCounter-Reset + 1
    # druga próba nastąpiła dopiero po wywołaniu sleep
    assert calls == [("get", 0), ("get", 1)]


def test_api_get_429_without_reset_header_waits_default(sleep):
    with mock.patch.object(import_data.requests, "get",
                           side_effect=[_resp(429), _resp(200, {"ok": 1})]):
        assert import_data.api_get({}, "T") == {"ok": 1}
    sleep.assert_called_once_with(61)  # domyślnie 60 + 1


def test_api_get_403_returns_none_single_call(sleep):
    with mock.patch.object(import_data.requests, "get", return_value=_resp(403, text="forbidden")) as get:
        assert import_data.api_get({"season": 2015}, "T") is None
    assert get.call_count == 1
    sleep.assert_not_called()


def test_api_get_429_exhausts_attempts_returns_none(sleep):
    with mock.patch.object(import_data.requests, "get",
                           return_value=_resp(429, headers={"X-RequestCounter-Reset": "0"})) as get:
        assert import_data.api_get({}, "T") is None
    assert get.call_count == MAX_ATTEMPTS
    assert sleep.call_count == MAX_ATTEMPTS


def test_network_is_blocked():
    with pytest.raises(RuntimeError):
        socket.create_connection(("example.com", 80))
