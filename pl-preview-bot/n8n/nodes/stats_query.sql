WITH t AS (
  SELECT $1::text AS team UNION ALL SELECT $2::text
), g AS (
  SELECT t.team, m.home_team, m.away_team, m.fthg, m.ftag, m.ftr,
         ROW_NUMBER() OVER (PARTITION BY t.team ORDER BY m.match_date DESC) AS rn
  FROM t JOIN matches m ON m.home_team = t.team OR m.away_team = t.team
), form AS (
  SELECT team,
    COUNT(*)::int AS played,
    SUM(CASE WHEN (home_team = team AND ftr = 'H') OR (away_team = team AND ftr = 'A') THEN 1 ELSE 0 END)::int AS wins,
    SUM(CASE WHEN ftr = 'D' THEN 1 ELSE 0 END)::int AS draws,
    SUM(CASE WHEN (home_team = team AND ftr = 'A') OR (away_team = team AND ftr = 'H') THEN 1 ELSE 0 END)::int AS losses,
    SUM(CASE WHEN home_team = team THEN fthg ELSE ftag END)::int AS goals_for,
    SUM(CASE WHEN home_team = team THEN ftag ELSE fthg END)::int AS goals_against
  FROM g WHERE rn <= 5 GROUP BY team
), h2h AS (
  SELECT COUNT(*)::int AS n,
    COALESCE(SUM(CASE WHEN (home_team = $1::text AND ftr = 'H') OR (away_team = $1::text AND ftr = 'A') THEN 1 ELSE 0 END), 0)::int AS home_team_wins,
    COALESCE(SUM(CASE WHEN ftr = 'D' THEN 1 ELSE 0 END), 0)::int AS draws,
    COALESCE(SUM(CASE WHEN (home_team = $2::text AND ftr = 'H') OR (away_team = $2::text AND ftr = 'A') THEN 1 ELSE 0 END), 0)::int AS away_team_wins
  FROM (
    SELECT * FROM matches
    WHERE (home_team = $1::text AND away_team = $2::text) OR (home_team = $2::text AND away_team = $1::text)
    ORDER BY match_date DESC LIMIT 10
  ) x
)
SELECT (SELECT json_agg(form) FROM form) AS form,
       (SELECT row_to_json(h2h) FROM h2h) AS h2h;
