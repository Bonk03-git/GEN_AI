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
    -- SET NULL: kasowanie przeszłych fixtures (import_data.py) nie usuwa historii zapowiedzi
    fixture_id       INT REFERENCES fixtures(id) ON DELETE SET NULL,
    match_date       DATE,
    home_team        TEXT,
    away_team        TEXT,
    preview          TEXT NOT NULL,
    predicted_result CHAR(1) CHECK (predicted_result IN ('H','D','A')),
    confidence       TEXT,
    attempts         SMALLINT NOT NULL DEFAULT 1,   -- ile prób AI było potrzebnych
    model            TEXT,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Migracja istniejących baz (idempotentna): dane meczu w previews + FK ON DELETE SET NULL
ALTER TABLE previews ADD COLUMN IF NOT EXISTS match_date DATE;
ALTER TABLE previews ADD COLUMN IF NOT EXISTS home_team  TEXT;
ALTER TABLE previews ADD COLUMN IF NOT EXISTS away_team  TEXT;

DO $$
DECLARE c record;
BEGIN
    -- usuń stare FK previews -> fixtures z inną regułą niż SET NULL (np. CASCADE)
    FOR c IN SELECT conname FROM pg_constraint
             WHERE conrelid = 'previews'::regclass AND contype = 'f'
               AND confrelid = 'fixtures'::regclass AND confdeltype <> 'n'
    LOOP
        EXECUTE format('ALTER TABLE previews DROP CONSTRAINT %I', c.conname);
    END LOOP;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint
                   WHERE conrelid = 'previews'::regclass AND contype = 'f'
                     AND confrelid = 'fixtures'::regclass) THEN
        ALTER TABLE previews ADD CONSTRAINT previews_fixture_id_fkey
            FOREIGN KEY (fixture_id) REFERENCES fixtures(id) ON DELETE SET NULL;
    END IF;
END $$;

-- uzupełnij dane meczu dla istniejących zapowiedzi
UPDATE previews p
SET match_date = f.match_date, home_team = f.home_team, away_team = f.away_team
FROM fixtures f
WHERE p.fixture_id = f.id
  AND (p.match_date IS NULL OR p.home_team IS NULL OR p.away_team IS NULL);
