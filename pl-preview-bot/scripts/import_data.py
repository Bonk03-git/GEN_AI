#!/usr/bin/env python3
"""Import danych Premier League z API football-data.org (v4) do PostgreSQL / Supabase.

Darmowy token: https://www.football-data.org/client/register (plan Free: Premier League, 10 zapytań/min).

Użycie:
    export FOOTBALL_DATA_TOKEN="twoj_token"
    export DATABASE_URL="postgresql://user:pass@host:5432/postgres"
    python scripts/import_data.py                  # bieżący sezon + 4 poprzednie
    python scripts/import_data.py --seasons 6      # bieżący + 5 poprzednich

Sezony niedostępne w Twoim planie (HTTP 403) są pomijane z komunikatem.
Wymaga: pip install psycopg2-binary requests
"""
import argparse
import os
import sys
import time
from datetime import date, datetime, timedelta

import psycopg2
import requests
from psycopg2.extras import execute_values

API = "https://api.football-data.org/v4/competitions/PL/matches"
PAUSE = 7  # limit planu Free: 10 zapytań/min


def api_get(params: dict, token: str):
    """GET z obsługą limitu (429) i brakiem dostępu (403). Zwraca JSON albo None."""
    for attempt in range(4):
        r = requests.get(API, params=params, headers={"X-Auth-Token": token}, timeout=30)
        if r.status_code == 200:
            return r.json()
        if r.status_code == 429:  # za dużo zapytań
            wait = int(r.headers.get("X-RequestCounter-Reset", 60)) + 1
            print(f"  limit zapytań, czekam {wait}s...")
            time.sleep(wait)
            continue
        if r.status_code in (400, 403, 404):
            print(f"  brak dostępu do {params} (HTTP {r.status_code}): {r.text[:120]}")
            return None
        r.raise_for_status()
    return None


def team(t: dict) -> str:
    return t.get("shortName") or t["name"]


RESULT = {"HOME_TEAM": "H", "AWAY_TEAM": "A", "DRAW": "D"}


def finished_rows(data: dict, season_label: str):
    rows = []
    for m in data.get("matches", []):
        sc = m.get("score", {})
        ft = sc.get("fullTime", {})
        if m.get("status") != "FINISHED" or ft.get("home") is None or sc.get("winner") not in RESULT:
            continue
        rows.append((season_label, m["utcDate"][:10], team(m["homeTeam"]), team(m["awayTeam"]),
                     ft["home"], ft["away"], RESULT[sc["winner"]]))
    return rows


def fixture_rows(data: dict):
    rows = []
    for m in data.get("matches", []):
        if m.get("status") not in ("SCHEDULED", "TIMED"):
            continue
        rows.append((m["utcDate"][:10], m["utcDate"][11:16] + " UTC", team(m["homeTeam"]), team(m["awayTeam"])))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seasons", type=int, default=5, help="ile sezonów wstecz (razem z bieżącym)")
    ap.add_argument("--fixtures-days", type=int, default=14, help="na ile dni do przodu pobrać terminarz")
    args = ap.parse_args()

    token, url = os.environ.get("FOOTBALL_DATA_TOKEN"), os.environ.get("DATABASE_URL")
    if not token or not url:
        sys.exit("Ustaw zmienne FOOTBALL_DATA_TOKEN i DATABASE_URL")

    today = date.today()
    current = today.year if today.month >= 8 else today.year - 1

    with psycopg2.connect(url) as conn, conn.cursor() as cur:
        total = 0
        print("Import wyników historycznych...")
        for y in range(current - args.seasons + 1, current + 1):
            data = api_get({"season": y, "status": "FINISHED"}, token)
            time.sleep(PAUSE)
            if not data:
                continue
            rows = finished_rows(data, f"{y}/{str(y + 1)[2:]}")
            if rows:
                execute_values(cur, """
                    INSERT INTO matches (season, match_date, home_team, away_team, fthg, ftag, ftr)
                    VALUES %s ON CONFLICT (match_date, home_team, away_team) DO NOTHING""", rows)
            print(f"  sezon {y}/{y + 1}: {len(rows)} meczów")
            total += len(rows)

        print("Import terminarza...")
        data = api_get({"dateFrom": today.isoformat(),
                        "dateTo": (today + timedelta(days=args.fixtures_days)).isoformat()}, token)
        cur.execute("DELETE FROM fixtures WHERE match_date < CURRENT_DATE")
        fx = fixture_rows(data) if data else []
        if fx:
            execute_values(cur, """
                INSERT INTO fixtures (match_date, kickoff, home_team, away_team)
                VALUES %s ON CONFLICT (match_date, home_team, away_team) DO NOTHING""", fx)
        print(f"  terminarz: {len(fx)} nadchodzących meczów")

        cur.execute("SELECT COUNT(*) FROM matches")
        print(f"Gotowe. Przetworzono {total} meczów, w tabeli matches jest ich {cur.fetchone()[0]}.")


if __name__ == "__main__":
    main()
