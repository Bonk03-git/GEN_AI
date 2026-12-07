-- Schemat bazy dla Premier League Match Preview Bot (PostgreSQL / Supabase)

CREATE TABLE IF NOT EXISTS matches (
    id          SERIAL PRIMARY KEY,
    season      TEXT        NOT NULL,          -- np. '2024/25'
    match_date  DATE        NOT NULL,
    home_team   TEXT        NOT NULL,
    away_team   TEXT        NOT NULL,
    fthg        SMALLINT    NOT NULL,          -- gole gospodarzy (full time)
    ftag        SMALLINT    NOT NULL,          -- gole gości (full time)
    ftr         CHAR(1)     NOT NULL CHECK (ftr IN ('H','D','A')),
    UNIQUE (match_date, home_team, away_team)
);
CREATE INDEX IF NOT EXISTS idx_matches_home ON matches (home_team, match_date DESC);
CREATE INDEX IF NOT EXISTS idx_matches_away ON matches (away_team, match_date DESC);

-- najbliższe (jeszcze nierozegrane) mecze
CREATE TABLE IF NOT EXISTS fixtures (
    id          SERIAL PRIMARY KEY,
    match_date  DATE NOT NULL,
    kickoff     TEXT,
    home_team   TEXT NOT NULL,
    away_team   TEXT NOT NULL,
    UNIQUE (match_date, home_team, away_team)
);

-- wygenerowane zapowiedzi (wynik działania systemu)
CREATE TABLE IF NOT EXISTS previews (
    id               SERIAL PRIMARY KEY,
    fixture_id       INT REFERENCES fixtures(id) ON DELETE CASCADE,
    preview          TEXT NOT NULL,
    predicted_result CHAR(1) CHECK (predicted_result IN ('H','D','A')),
    confidence       TEXT,
    attempts         SMALLINT NOT NULL DEFAULT 1,   -- ile prób AI było potrzebnych
    model            TEXT,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);
