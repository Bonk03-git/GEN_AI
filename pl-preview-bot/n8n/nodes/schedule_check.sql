-- Zawsze zwraca 1 wiersz. To samo okno 7 dni co w fixtures_query.sql.
WITH w AS (
  SELECT f.id, f.match_date, f.kickoff, f.home_team, f.away_team,
         EXISTS (SELECT 1 FROM previews p WHERE p.fixture_id = f.id) AS has_preview
  FROM fixtures f
  WHERE f.match_date BETWEEN CURRENT_DATE AND CURRENT_DATE + 6
), last_season AS (
  SELECT home_team, away_team FROM matches WHERE season = (SELECT MAX(season) FROM matches)
), teams AS (
  SELECT home_team AS team FROM last_season UNION SELECT away_team FROM last_season
)
SELECT CURRENT_DATE::text AS date_from,
       (CURRENT_DATE + 6)::text AS date_to,
       (SELECT COUNT(*) FROM w)::int AS total,
       (SELECT COALESCE(json_agg(home_team || ' - ' || away_team || ' (' || match_date || ')'
                                 ORDER BY match_date, kickoff, id), '[]'::json)
        FROM w WHERE has_preview) AS skipped,
       (SELECT COALESCE(json_agg(team ORDER BY team), '[]'::json)
        FROM teams WHERE NOT EXISTS (SELECT 1 FROM w WHERE team IN (w.home_team, w.away_team))) AS teams_without_match;
