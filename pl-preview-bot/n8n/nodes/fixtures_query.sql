SELECT f.id, f.match_date::text AS match_date, f.kickoff, f.home_team, f.away_team
FROM fixtures f
WHERE f.match_date BETWEEN CURRENT_DATE AND CURRENT_DATE + 3
  AND NOT EXISTS (SELECT 1 FROM previews p WHERE p.fixture_id = f.id)
ORDER BY f.match_date, f.kickoff;
